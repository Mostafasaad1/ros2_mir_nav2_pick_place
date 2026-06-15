#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

class DepthColorizer(Node):
    def __init__(self):
        super().__init__('depth_colorizer')
        
        self.bridge = CvBridge()
        
        # Subscribe to raw float32 depth
        self.sub = self.create_subscription(
            Image,
            '/camera/depth_image',
            self.depth_cb,
            rclpy.qos.qos_profile_sensor_data
        )
        
        # Publish colorized mono8 depth
        self.pub = self.create_publisher(
            Image,
            '/camera/depth_visual',
            10
        )
        
        self.get_logger().info("Depth colorizer node started.")
        
    def depth_cb(self, msg):
        try:
            # Convert ROS Image to OpenCV matrix (float32)
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")
            
            # Replace NaNs and Infs with max distance (e.g., 10 meters)
            cv_image = np.nan_to_num(cv_image, nan=10.0, posinf=10.0, neginf=0.0)
            
            # Clip to valid range [0.1, 10.0]
            cv_image = np.clip(cv_image, 0.1, 10.0)
            
            # Map [0.1, 10.0] to [255, 0] (closer is brighter, farther is darker)
            normalized = 255.0 - ((cv_image - 0.1) * (255.0 / 9.9))
            normalized = normalized.astype(np.uint8)
            
            # Convert mono to RGB to avoid RViz mono8 rendering bugs on some GPUs
            rgb_image = cv2.cvtColor(normalized, cv2.COLOR_GRAY2RGB)
            
            # Convert back to ROS Image (rgb8)
            out_msg = self.bridge.cv2_to_imgmsg(rgb_image, encoding="rgb8")
            out_msg.header = msg.header
            
            self.pub.publish(out_msg)
            
        except Exception as e:
            self.get_logger().error(f"Error processing depth image: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = DepthColorizer()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
