import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    mir_navigation_dir = get_package_share_directory('mir_navigation')
    
    # Path to SLAM config file
    config_file = LaunchConfiguration(
        'params_file',
        default=os.path.join(mir_navigation_dir, 'config', 'mapper_params_async.yaml')
    )
    
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    # Start SLAM Toolbox
    slam_toolbox_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[
            config_file,
            {'use_sim_time': use_sim_time}
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'params_file',
            default_value=os.path.join(mir_navigation_dir, 'config', 'mapper_params_async.yaml'),
            description='Full path to the ROS2 parameters file to use for the slam_toolbox node'
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation/Gazebo clock'
        ),
        slam_toolbox_node
    ])
