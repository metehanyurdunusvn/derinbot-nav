cmake_minimum_required(VERSION 3.10)
project(derinbot_gazebo)

find_package(ament_cmake REQUIRED)

install(DIRECTORY worlds launch config models
  DESTINATION share/${PROJECT_NAME})

# Yön okları / numpad ile klavye teleop: ros2 run derinbot_gazebo derinbot_teleop
install(PROGRAMS scripts/derinbot_teleop.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME derinbot_teleop)

ament_package()
