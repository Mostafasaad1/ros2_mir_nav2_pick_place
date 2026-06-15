cmake_minimum_required(VERSION 3.8)
project(mir_navigation)

# Find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(nav2_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)

# Build C++ executable
add_executable(nav_goal_client src/nav_goal_client.cpp)
ament_target_dependencies(nav_goal_client
  rclcpp
  rclcpp_action
  nav2_msgs
  geometry_msgs
)

# Install directories
install(DIRECTORY
  config
  launch
  rviz
  behavior_trees
  maps
  DESTINATION share/${PROJECT_NAME}
)

# Install executable target
install(TARGETS
  nav_goal_client
  DESTINATION lib/${PROJECT_NAME}
)

# Install python scripts
install(PROGRAMS
  scripts/depth_colorizer.py
  DESTINATION lib/${PROJECT_NAME}
)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  set(ament_cmake_copyright_FOUND TRUE)
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
