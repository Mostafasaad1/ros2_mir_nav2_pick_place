import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
import launch.conditions
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    mir_nav_dir    = get_package_share_directory('mir_navigation')
    mir_gazebo_dir = get_package_share_directory('mir_gazebo')

    # ── Launch arguments ────────────────────────────────────────────────────
    headless     = LaunchConfiguration('headless',     default='false')
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    use_rviz     = LaunchConfiguration('use_rviz',     default='true')

    # ── 1. Gazebo simulation (robot + maze) ─────────────────────────────────
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(mir_gazebo_dir, 'launch', 'spawn_maze.launch.py')
        ),
        launch_arguments={
            'headless':     headless,
            'use_sim_time': use_sim_time,
        }.items()
    )

    # ── 2. Nav2 navigation stack ─────────────────────────────────────────────
    # Delayed 8.0 s to give Gazebo time to load fully and publish /clock and /tf
    navigation_launch = TimerAction(
        period=8.0,
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(mir_nav_dir, 'launch', 'navigation.launch.py')
                ),
                launch_arguments={
                    'use_sim_time': use_sim_time,
                    'use_rviz':     'False',
                }.items()
            )
        ]
    )

    # ── 3. RViz2  ───────────────────────────────────────────────────────────
    # Delayed 10.0 s so Nav2 topics and AMCL are fully active before RViz loads.
    rviz_config = os.path.join(mir_nav_dir, 'rviz', 'navigation_pick_place.rviz')
    rviz_node = TimerAction(
        period=10.0,
        actions=[
            Node(
                package='rviz2',
                executable='rviz2',
                name='rviz2',
                output='screen',
                arguments=['-d', rviz_config],
                parameters=[{'use_sim_time': use_sim_time}],
            )
        ],
        condition=launch.conditions.IfCondition(use_rviz)
    )

    # ── 4. Depth-image coloriser (float32 → mono8 for RViz Image display) ─────
    depth_coloriser = Node(
        package='mir_navigation',
        executable='depth_colorizer.py',
        name='depth_colorizer',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # ── 5. Pick-and-Place Orchestrator Nodes ──────────────────────────────
    # Delayed 12.0 s to ensure AMCL localization has fully converged and the map is ready.
    orchestrator_nodes = TimerAction(
        period=12.0,
        actions=[
            Node(
                package='pick_place_orchestrator',
                executable='orchestrator_node',
                name='pick_place_orchestrator',
                output='screen',
                parameters=[{'use_sim_time': use_sim_time}]
            ),
            Node(
                package='pick_place_orchestrator',
                executable='object_manager_node',
                name='object_manager_node',
                output='screen',
                parameters=[{'use_sim_time': use_sim_time}]
            )
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'headless',
            default_value='false',
            description='Run Gazebo in headless mode (server only) if true, else show GUI'
        ),
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation clock (from Gazebo /clock)'
        ),
        DeclareLaunchArgument(
            'use_rviz',
            default_value='true',
            description='Launch RViz'
        ),

        gazebo_launch,
        navigation_launch,
        rviz_node,
        depth_coloriser,
        orchestrator_nodes,
    ])
