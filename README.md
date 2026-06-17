# Mobile Robot Simulation and Navigation

A comprehensive ROS 2 workspace for simulating, controlling, and navigating a mobile robot (MiR-inspired) in Gazebo Harmonic. This repository includes complete packages for differential drive control, SLAM, Nav2 integration, and a custom orchestrator for pick-and-place missions.

## System Requirements

* OS: Ubuntu 24.04 (Noble)
* ROS 2 Version: Jazzy Jalisco
* Simulation: Gazebo Harmonic

### Key Dependencies

Install the required ROS 2 packages before building the workspace:

```bash
sudo apt update
sudo apt install -y ros-jazzy-ros2-control ros-jazzy-ros2-controllers \
                    ros-jazzy-gz-ros2-control ros-jazzy-ros-gz-sim \
                    ros-jazzy-ros-gz-bridge ros-jazzy-ros-gz-interfaces \
                    ros-jazzy-navigation2 ros-jazzy-nav2-bringup \
                    ros-jazzy-slam-toolbox ros-jazzy-robot-state-publisher \
                    ros-jazzy-xacro ros-jazzy-rviz2
```

## Repository Structure

The workspace is divided into modular packages:

* `mir_description`: Xacro/URDF robot modeling, including definitions for differential drive chassis, Sick LiDAR, Realsense D435 RGB-D camera, and IMU.
* `mir_control`: Controllers configuration and launch files for `ros2_control` and diff-drive kinematics.
* `mir_gazebo`: Simulation environments, including a custom maze world designed for Gazebo Harmonic.
* `mir_navigation`: Navigation stack configurations, including Nav2 parameter files, SLAM Toolbox launch files, behavior trees, custom map files, and RViz2 profiles.
* `pick_place_interfaces`: Custom ROS 2 action (`PickPlaceMission`) and service (`SpawnObject`, `ExecuteMission`) definitions used by the orchestrator.
* `pick_place_orchestrator`: Python-based nodes including an Object Manager for Gazebo entity manipulation and an Orchestrator state machine that interfaces with Nav2 for autonomous task sequencing.

## Building the Workspace

Clone the repository into your workspace's `src` directory, then build using `colcon`:

```bash
# Navigate to the root of your workspace
cd ~/projects/Mobile_Robot

# Build the packages
colcon build --symlink-install

# Source the overlay
source install/setup.bash
```

## Running the Simulation

The project provides several launch files depending on the functionality you wish to test.

### 1. Full Pick-and-Place Mission Simulation

This launch file brings up Gazebo, the robot, Nav2, RViz, and the orchestrator nodes to execute end-to-end missions:

```bash
ros2 launch pick_place_orchestrator pick_place_sim.launch.py
```

You can interact with the mission using the custom RViz panel provided in the `mir_navigation` package.

### 2. Autonomous Navigation Only

To launch the robot with a pre-built static map and Nav2 (AMCL localization):

```bash
ros2 launch mir_navigation navigation_sim.launch.py
```

### 3. SLAM and Mapping

To launch the robot in the Gazebo maze with SLAM Toolbox running to generate a new map:

```bash
ros2 launch mir_navigation slam.launch.py
```

You can save the generated map using the SLAM Toolbox RViz plugin or via the command line once you have sufficiently explored the environment.

## License

This project is licensed under the MIT License.
