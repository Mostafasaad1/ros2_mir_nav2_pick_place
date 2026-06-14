import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    mir_navigation_dir = get_package_share_directory('mir_navigation')

    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    
    # Path to the RViz configuration file
    rviz_config_file = LaunchConfiguration(
        'rviz_config',
        default=os.path.join(mir_navigation_dir, 'rviz', 'navigation.rviz')
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config_file],
        parameters=[{'use_sim_time': use_sim_time}]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='Use simulation clock from Gazebo'),
        DeclareLaunchArgument(
            'rviz_config',
            default_value=os.path.join(mir_navigation_dir, 'rviz', 'navigation.rviz'),
            description='Full path to the RViz config file'),
        rviz_node,
    ])
