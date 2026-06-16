#!/usr/bin/env python3
import time
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient, ActionServer
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor

from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped, Pose
from nav2_msgs.action import NavigateToPose

from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener

from pick_place_interfaces.srv import ExecuteMission, SpawnObject
from pick_place_interfaces.action import PickPlaceMission


class PickPlaceOrchestrator(Node):

    def __init__(self):
        super().__init__('pick_place_orchestrator')
        self.get_logger().info("Initializing Pick and Place Orchestrator Node...")

        # State machine state
        self.state = 'IDLE'

        # Use ReentrantCallbackGroup to allow concurrent callbacks in multi-threaded execution
        self.cb_group = ReentrantCallbackGroup()

        # Nav2 NavigateToPose Action Client
        self.nav2_client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose',
            callback_group=self.cb_group
        )

        # Object Manager SpawnObject Service Client
        self.spawn_client = self.create_client(
            SpawnObject,
            'spawn_object',
            callback_group=self.cb_group
        )

        # ExecuteMission Service Server
        self.srv_server = self.create_service(
            ExecuteMission,
            'pick_place_mission',
            self.execute_mission_srv_callback,
            callback_group=self.cb_group
        )

        # PickPlaceMission Action Server
        self.action_server = ActionServer(
            self,
            PickPlaceMission,
            'pick_place_mission_action',
            execute_callback=self.execute_mission_action_callback,
            callback_group=self.cb_group
        )

        # TF Listener
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.get_logger().info("Orchestrator Node Ready.")

    def wait_for_future(self, future, timeout_sec=None):
        """Helper to wait for a future to complete in a thread-safe way under MultiThreadedExecutor."""
        start_time = time.time()
        while not future.done():
            if timeout_sec and (time.time() - start_time) > timeout_sec:
                return None
            time.sleep(0.05)
        return future.result()

    def get_robot_pose(self):
        """Query TF to find the exact current pose of the robot in the map frame."""
        try:
            # Look up the transform from map to base_footprint
            trans = self.tf_buffer.lookup_transform(
                'map',
                'base_footprint',
                rclpy.time.Time(),
                timeout=rclpy.duration.Duration(seconds=1.0)
            )
            pose = Pose()
            pose.position.x = trans.transform.translation.x
            pose.position.y = trans.transform.translation.y
            pose.position.z = trans.transform.translation.z
            pose.orientation = trans.transform.rotation
            self.get_logger().info(
                f"Retrieved actual robot pose via TF: x={pose.position.x:.2f}, y={pose.position.y:.2f}"
            )
            return pose
        except TransformException as ex:
            self.get_logger().error(f"Could not transform map to base_footprint: {ex}")
            return None

    def navigate_to(self, pose_stamped):
        """Send navigation goal to Nav2 and wait for the result."""
        self.get_logger().info("Waiting for Nav2 action server...")
        if not self.nav2_client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error("Nav2 navigate_to_pose action server not available!")
            return False

        goal_msg = NavigateToPose.Goal()
        goal_msg.pose = pose_stamped

        self.get_logger().info(
            f"Sending Nav2 goal: x={pose_stamped.pose.position.x}, y={pose_stamped.pose.position.y}"
        )
        send_goal_future = self.nav2_client.send_goal_async(goal_msg)

        goal_handle = self.wait_for_future(send_goal_future, timeout_sec=10.0)
        if goal_handle is None or not goal_handle.accepted:
            self.get_logger().error("Nav2 goal rejected or timed out")
            return False

        self.get_logger().info("Nav2 goal accepted, waiting for result...")
        get_result_future = goal_handle.get_result_async()

        result = self.wait_for_future(get_result_future)
        if result is None:
            self.get_logger().error("Failed to get Nav2 result (timed out or error)")
            return False

        if result.status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info("Nav2 goal reached successfully.")
            return True
        else:
            self.get_logger().error(f"Nav2 goal failed with status code: {result.status}")
            return False

    def call_spawn_object(self, payload_name, pose, spawn):
        """Call Object Manager service to spawn or remove the payload."""
        self.get_logger().info("Waiting for Object Manager SpawnObject service...")
        if not self.spawn_client.wait_for_service(timeout_sec=5.0):
            self.get_logger().error("Object Manager spawn_object service not available!")
            return False, "Object Manager service not available"

        req = SpawnObject.Request()
        req.model_name = payload_name
        req.pose = pose
        req.spawn = spawn

        self.get_logger().info(f"Calling spawn_object (spawn={spawn}) for {payload_name}...")
        future = self.spawn_client.call_async(req)
        res = self.wait_for_future(future, timeout_sec=10.0)
        if res is None:
            self.get_logger().error("Object Manager spawn_object service call timed out")
            return False, "Service call timed out"

        return res.success, res.message

    def execute_mission_sequence(self, pick_pose, place_pose, payload_name, feedback_callback=None):
        """Sequence the pick and place tasks."""
        self.get_logger().info(f"Starting mission sequence for payload: {payload_name}")

        # Step 1: Navigate to pick pose
        self.get_logger().info("State -> MOVING_TO_PICK")
        self.state = 'MOVING_TO_PICK'
        if feedback_callback:
            feedback_callback(self.state, 0.1)

        success = self.navigate_to(pick_pose)
        if not success:
            self.get_logger().error("Navigation to pick pose failed.")
            self.state = 'FAILED'
            if feedback_callback:
                feedback_callback(self.state, 0.0)
            return False, "Failed to navigate to pick pose"

        # Step 2: Spawn payload
        self.get_logger().info("State -> SPAWNING_PAYLOAD")
        self.state = 'SPAWNING_PAYLOAD'
        if feedback_callback:
            feedback_callback(self.state, 0.3)

        # Retrieve the actual robot pose to spawn the box exactly in the center of the deck
        current_pose = self.get_robot_pose()
        if current_pose is None:
            self.get_logger().warn("Could not retrieve current robot pose via TF. Falling back to goal pick pose.")
            current_pose = pick_pose.pose

        spawn_pose = Pose()
        spawn_pose.position.x = current_pose.position.x
        spawn_pose.position.y = current_pose.position.y
        spawn_pose.position.z = 0.57
        spawn_pose.orientation = current_pose.orientation

        success, msg = self.call_spawn_object(payload_name, spawn_pose, spawn=True)
        if not success:
            self.get_logger().error(f"Spawning payload failed: {msg}")
            self.state = 'FAILED'
            if feedback_callback:
                feedback_callback(self.state, 0.0)
            return False, f"Failed to spawn payload: {msg}"

        # Step 3: Navigate to place pose
        self.get_logger().info("State -> MOVING_TO_PLACE")
        self.state = 'MOVING_TO_PLACE'
        if feedback_callback:
            feedback_callback(self.state, 0.5)

        success = self.navigate_to(place_pose)
        if not success:
            self.get_logger().error("Navigation to place pose failed.")
            self.state = 'FAILED'
            if feedback_callback:
                feedback_callback(self.state, 0.0)
            return False, "Failed to navigate to place pose"

        # Step 4: Remove payload
        self.get_logger().info("State -> REMOVING_PAYLOAD")
        self.state = 'REMOVING_PAYLOAD'
        if feedback_callback:
            feedback_callback(self.state, 0.8)

        # Remove the payload from its location
        success, msg = self.call_spawn_object(payload_name, place_pose.pose, spawn=False)
        if not success:
            self.get_logger().error(f"Removing payload failed: {msg}")
            self.state = 'FAILED'
            if feedback_callback:
                feedback_callback(self.state, 0.0)
            return False, f"Failed to remove payload: {msg}"

        # Step 5: Completed
        self.get_logger().info("State -> COMPLETED")
        self.state = 'COMPLETED'
        if feedback_callback:
            feedback_callback(self.state, 1.0)
        return True, "Mission completed successfully"

    def execute_mission_srv_callback(self, request, response):
        self.get_logger().info("Received mission request via Service")
        if self.state in ['MOVING_TO_PICK', 'SPAWNING_PAYLOAD', 'MOVING_TO_PLACE', 'REMOVING_PAYLOAD']:
            response.success = False
            response.message = f"Orchestrator is busy in state: {self.state}"
            return response

        success, message = self.execute_mission_sequence(
            request.pick_pose,
            request.place_pose,
            request.payload_name
        )
        response.success = success
        response.message = message
        return response

    def execute_mission_action_callback(self, goal_handle):
        self.get_logger().info("Received mission request via Action")
        goal = goal_handle.request

        if self.state in ['MOVING_TO_PICK', 'SPAWNING_PAYLOAD', 'MOVING_TO_PLACE', 'REMOVING_PAYLOAD']:
            self.get_logger().warn("Rejecting action request: node is busy.")
            goal_handle.abort()
            result = PickPlaceMission.Result()
            result.success = False
            result.message = f"Orchestrator is busy in state: {self.state}"
            return result

        def feedback_cb(state, percent):
            feedback = PickPlaceMission.Feedback()
            feedback.current_state = state
            feedback.percent_complete = percent
            goal_handle.publish_feedback(feedback)

        success, message = self.execute_mission_sequence(
            goal.pick_pose,
            goal.place_pose,
            goal.payload_name,
            feedback_callback=feedback_cb
        )

        result = PickPlaceMission.Result()
        result.success = success
        result.message = message

        if success:
            goal_handle.succeed()
        else:
            goal_handle.abort()

        return result


def main(args=None):
    rclpy.init(args=args)
    node = PickPlaceOrchestrator()
    executor = MultiThreadedExecutor()
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
