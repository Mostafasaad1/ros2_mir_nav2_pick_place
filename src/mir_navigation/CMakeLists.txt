cmake_minimum_required(VERSION 3.8)
project(mir_navigation)

# Find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rclcpp_action REQUIRED)
find_package(nav2_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(rviz_common REQUIRED)
find_package(pick_place_interfaces REQUIRED)
find_package(Qt5 REQUIRED COMPONENTS Widgets)

set(CMAKE_AUTOMOC ON)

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

# Build RViz Panel Plugin
add_library(pick_place_panel SHARED
  src/pick_place_panel.cpp
  src/pick_place_panel.hpp
)
target_compile_features(pick_place_panel PRIVATE cxx_std_17)

# Prevent auto-linking issues in Qt5
set_target_properties(pick_place_panel PROPERTIES AUTOMOC ON)

ament_target_dependencies(pick_place_panel
  rclcpp
  rviz_common
  pick_place_interfaces
)
target_link_libraries(pick_place_panel Qt5::Widgets)

# Export the plugin for pluginlib
pluginlib_export_plugin_description_file(rviz_common plugins.xml)

# Install RViz Panel Library
install(TARGETS
  pick_place_panel
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION bin
)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  set(ament_cmake_copyright_FOUND TRUE)
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
