import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

def generate_launch_description():
    mir_nav_dir = get_package_share_directory('mir_navigation')
    mir_gazebo_dir = get_package_share_directory('mir_gazebo')

    # Launch Configurations
    headless = LaunchConfiguration('headless', default='false')

    # Include Gazebo simulation (spawns maze and robot)
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(mir_gazebo_dir, 'launch', 'spawn_maze.launch.py')
        ),
        launch_arguments={
            'headless': headless,
        }.items()
    )

    # Include Navigation stack (Nav2)
    navigation_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(mir_nav_dir, 'launch', 'navigation.launch.py')
        )
    )

    # Include RViz2 for visualization and goal setting
    rviz_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(mir_nav_dir, 'launch', 'rviz.launch.py')
        )
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'headless',
            default_value='false',
            description='Run Gazebo in headless mode (server only) if true, otherwise start GUI'
        ),
        gazebo_launch,
        navigation_launch,
        rviz_launch
    ])
