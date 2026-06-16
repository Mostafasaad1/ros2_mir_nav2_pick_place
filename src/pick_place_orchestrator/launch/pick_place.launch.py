from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='pick_place_orchestrator',
            executable='orchestrator_node',
            name='pick_place_orchestrator',
            output='screen'
        ),
        Node(
            package='pick_place_orchestrator',
            executable='object_manager_node',
            name='object_manager_node',
            output='screen'
        )
    ])
