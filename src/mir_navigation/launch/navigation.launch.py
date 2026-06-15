import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    mir_nav_dir = get_package_share_directory('mir_navigation')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')

    # Default paths
    default_map_path = os.path.join(mir_nav_dir, 'maps', 'my_maze_map.yaml')
    default_params_path = os.path.join(mir_nav_dir, 'config', 'nav2_params.yaml')

    # Launch Configurations
    map_yaml_file = LaunchConfiguration('map', default=default_map_path)
    params_file = LaunchConfiguration('params_file', default=default_params_path)
    use_sim_time = LaunchConfiguration('use_sim_time', default='True')
    autostart = LaunchConfiguration('autostart', default='True')
    use_composition = LaunchConfiguration('use_composition', default='False')

    # EKF Node
    ekf_config_path = os.path.join(mir_nav_dir, 'config', 'ekf.yaml')
    ekf_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        output='screen',
        parameters=[ekf_config_path, {'use_sim_time': use_sim_time}]
    )

    # Depth Image to Laser Scan Node
    depthimage_to_laserscan_node = Node(
        package='depthimage_to_laserscan',
        executable='depthimage_to_laserscan_node',
        name='depthimage_to_laserscan',
        output='screen',
        parameters=[{
            'scan_height': 10,
            'scan_time': 0.033,
            'range_min': 0.1,
            'range_max': 10.0,
            'output_frame': 'camera_link',
            'use_sim_time': use_sim_time
        }],
        remappings=[
            ('depth', '/camera/depth_image'),
            ('depth_camera_info', '/camera/camera_info'),
            ('scan', '/depth_scan')
        ]
    )

    # RViz2 Node
    use_rviz = LaunchConfiguration('use_rviz', default='False')
    rviz_config_file = os.path.join(mir_nav_dir, 'rviz', 'navigation.rviz')
    
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz)
    )

    # Include default bringup launch
    bringup_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'bringup_launch.py')
        ),
        launch_arguments={
            'map': map_yaml_file,
            'params_file': params_file,
            'use_sim_time': use_sim_time,
            'autostart': autostart,
            'use_composition': use_composition,
        }.items()
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'map',
            default_value=default_map_path,
            description='Full path to map yaml file to load'
        ),
        DeclareLaunchArgument(
            'params_file',
            default_value=default_params_path,
            description='Full path to the ROS2 parameters file to use for all launched nodes'
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='True',
            description='Use simulation (Gazebo) clock if true'
        ),
        DeclareLaunchArgument(
            'autostart',
            default_value='True',
            description='Automatically startup the nav2 stack'
        ),
        DeclareLaunchArgument(
            'use_composition',
            default_value='False',
            description='Use composed bringup if true'
        ),
        DeclareLaunchArgument(
            'use_rviz',
            default_value='False',
            description='Launch RViz2 display'
        ),
        ekf_node,
        depthimage_to_laserscan_node,
        rviz_node,
        bringup_launch
    ])
