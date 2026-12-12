cmake_minimum_required(VERSION 3.10)
project(derinbot_navigation)

find_package(ament_cmake REQUIRED)

# launch: mapping.launch.py, navigation.launch.py
# config: parametre (.yaml) dosyaları (SLAM, lokalizasyon, navigasyon)
# maps:   kayıtlı harita (.pgm + .yaml)
# rviz:   RViz ayarları
install(DIRECTORY launch config maps rviz
  DESTINATION share/${PROJECT_NAME})

ament_package()
