#!/usr/bin/env python3
import subprocess
import math
import rclpy
from rclpy.node import Node
from pick_place_interfaces.srv import SpawnObject


class ObjectManagerNode(Node):

    def __init__(self):
        super().__init__('object_manager_node')
        self.get_logger().info("Initializing Object Manager Node...")

        self.srv = self.create_service(
            SpawnObject,
            'spawn_object',
            self.spawn_object_callback
        )
        self.get_logger().info("Object Manager Service '/spawn_object' is ready.")

    def spawn_object_callback(self, request, response):
        model_name = request.model_name
        pose = request.pose
        spawn = request.spawn

        if spawn:
            self.get_logger().info(
                f"Spawning object: {model_name} at x={pose.position.x:.2f}, y={pose.position.y:.2f}, z={pose.position.z:.2f}"
            )
            success, message = self.spawn_model(model_name, pose)
        else:
            self.get_logger().info(f"Removing object: {model_name}")
            success, message = self.remove_model(model_name)

        response.success = success
        response.message = message
        return response

    def spawn_model(self, name, pose):
        # Convert quaternion to euler angles
        x = pose.orientation.x
        y = pose.orientation.y
        z = pose.orientation.z
        w = pose.orientation.w

        t0 = +2.0 * (w * x + y * z)
        t1 = +1.0 - 2.0 * (x * x + y * y)
        roll = math.atan2(t0, t1)

        t2 = +2.0 * (w * y - z * x)
        t2 = +1.0 if t2 > +1.0 else t2
        t2 = -1.0 if t2 < -1.0 else t2
        pitch = math.asin(t2)

        t3 = +2.0 * (w * z + x * y)
        t4 = +1.0 - 2.0 * (y * y + z * z)
        yaw = math.atan2(t3, t4)

        # Translate Map frame coordinates (ROS) to Gazebo world frame coordinates
        # Map origin (0,0) corresponds to (-4.8, -5.8) in Gazebo.
        gz_x = pose.position.x - 4.8
        gz_y = pose.position.y - 5.8
        gz_z = pose.position.z

        self.get_logger().info(
            f"Translated map pose ({pose.position.x:.2f}, {pose.position.y:.2f}) "
            f"to Gazebo pose ({gz_x:.2f}, {gz_y:.2f})"
        )

        sdf_content = f"""<sdf version='1.6'>
  <model name='{name}'>
    <pose>{gz_x} {gz_y} {gz_z} {roll} {pitch} {yaw}</pose>
    <link name='link'>
      <inertial>
        <mass>0.1</mass>
        <inertia>
          <ixx>0.00267</ixx>
          <ixy>0</ixy>
          <ixz>0</ixz>
          <iyy>0.00267</iyy>
          <iyz>0</iyz>
          <izz>0.00267</izz>
        </inertia>
      </inertial>
      <collision name='collision'>
        <geometry>
          <box>
            <size>0.4 0.4 0.4</size>
          </box>
        </geometry>
        <surface>
          <friction>
            <ode>
              <mu>1.0</mu>
              <mu2>1.0</mu2>
            </ode>
          </friction>
        </surface>
      </collision>
      <visual name='visual'>
        <geometry>
          <box>
            <size>0.4 0.4 0.4</size>
          </box>
        </geometry>
        <material>
          <ambient>0.8 0.1 0.1 1</ambient>
          <diffuse>0.8 0.1 0.1 1</diffuse>
        </material>
      </visual>
    </link>
  </model>
</sdf>"""

        cmd = [
            'gz', 'service',
            '-s', '/world/maze_world/create',
            '--reqtype', 'gz.msgs.EntityFactory',
            '--req', f'sdf: "{sdf_content.replace(chr(10), " ")}"',
            '--reptype', 'gz.msgs.Boolean',
            '--timeout', '2000'
        ]

        try:
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5.0)
            if result.returncode == 0 and "data: true" in result.stdout:
                return True, f"Successfully spawned model {name}"
            else:
                return False, f"Gazebo spawn command failed: {result.stderr or result.stdout}"
        except Exception as e:
            return False, f"Subprocess error: {str(e)}"

    def remove_model(self, name):
        cmd = [
            'gz', 'service',
            '-s', '/world/maze_world/remove',
            '--reqtype', 'gz.msgs.Entity',
            '--req', f'name: "{name}", type: MODEL',
            '--reptype', 'gz.msgs.Boolean',
            '--timeout', '2000'
        ]

        try:
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5.0)
            if result.returncode == 0 and "data: true" in result.stdout:
                return True, f"Successfully removed model {name}"
            else:
                return False, f"Gazebo remove command failed: {result.stderr or result.stdout}"
        except Exception as e:
            return False, f"Subprocess error: {str(e)}"


def main(args=None):
    rclpy.init(args=args)
    node = ObjectManagerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
