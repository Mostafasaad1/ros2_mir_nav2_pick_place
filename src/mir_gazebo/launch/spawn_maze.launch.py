import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
    SetEnvironmentVariable,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

def generate_launch_description():
    # ── Package directories ─────────────────────────────────────────────────
    mir_description_dir = get_package_share_directory('mir_description')
    mir_gazebo_dir      = get_package_share_directory('mir_gazebo')
    ros_gz_sim_dir      = get_package_share_directory('ros_gz_sim')

    # ── Launch arguments ────────────────────────────────────────────────────
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    world_file   = LaunchConfiguration(
        'world',
        default=os.path.join(mir_gazebo_dir, 'worlds', 'maze.world')
    )

    # ── GZ_SIM_RESOURCE_PATH fix ────────────────────────────────────────────
    # When the URDF is converted to SDF, Gazebo replaces "package://" with
    # "model://".  Setting GZ_SIM_RESOURCE_PATH to the parent share directory
    # of the installed workspace lets Gazebo resolve those model:// URIs.
    gz_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=os.path.join(mir_description_dir, '..') # install/mir_description/share
    )

    # ── 1. Process Xacro → robot_description ───────────────────────────────
    urdf_xacro_path = os.path.join(mir_description_dir, 'urdf', 'mir.urdf.xacro')
    robot_description_content = ParameterValue(
        Command(['xacro ', urdf_xacro_path]), value_type=str
    )

    # ── 2. Robot State Publisher ────────────────────────────────────────────
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'robot_description': robot_description_content,
        }]
    )

    # ── 3. Gazebo Harmonic ──────────────────────────────────────────────────
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_dir, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={
            'gz_args': ['-r ', world_file],
            'on_exit_shutdown': 'true',
        }.items()
    )

    # ── 4. Spawn robot from /robot_description ──────────────────────────────
    # Spawn in the clear SW quadrant — robot at (0,0) would be inside
    # wall_inner_3 (the vertical centre divider at x=0, y∈[-3,3]).
    spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        name='spawn_mir',
        output='screen',
        arguments=[
            '-name',  'mir',
            '-topic', '/robot_description',
            '-x',     '-5.0',
            '-y',     '-6.0',
            '-z',     '0.15',
        ],
    )

    # ── 5. ros_gz_bridge: Gz ↔ ROS 2 ───────────────────────────────────────
    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='ros_gz_bridge',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}],
        arguments=[
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/imu@sensor_msgs/msg/Imu[gz.msgs.IMU',
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
        ],
    )

    # ── 6. Custom differential-drive controller (delayed 3s) ────────────────
    mir_controller = TimerAction(
        period=3.0,
        actions=[
            Node(
                package='mir_control',
                executable='mir_controller',
                name='mir_controller_node',
                output='screen',
                parameters=[{'use_sim_time': use_sim_time}],
            )
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time', default_value='true',
            description='Use simulation clock'),
        DeclareLaunchArgument(
            'world',
            default_value=os.path.join(mir_gazebo_dir, 'worlds', 'maze.world'),
            description='Full path to the Gazebo world file'),

        gz_resource_path,       # must be first so Gazebo sees it
        gz_sim,
        robot_state_publisher,
        TimerAction(period=2.0, actions=[spawn_entity]),
        bridge,
        mir_controller,
    ])
