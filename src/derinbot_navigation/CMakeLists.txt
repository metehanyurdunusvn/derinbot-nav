cmake_minimum_required(VERSION 3.10)
project(derinbot_navigation)

find_package(ament_cmake REQUIRED)

# launch: mapping.launch.py, navigation.launch.py
# config: parametre (.yaml) dosyaları (SLAM, lokalizasyon, navigasyon)
# maps:   kayıtlı harita (.pgm + .yaml)
# rviz:   RViz ayarları
install(DIRECTORY launch config maps rviz
  DESTINATION share/${PROJECT_NAME})

# Otonom haritalama turu: ros2 run derinbot_navigation mapping_tour
install(PROGRAMS scripts/mapping_tour.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME mapping_tour)

install(PROGRAMS scripts/navigation_tour.py
  DESTINATION lib/${PROJECT_NAME}
  RENAME navigation_tour)

ament_package()
