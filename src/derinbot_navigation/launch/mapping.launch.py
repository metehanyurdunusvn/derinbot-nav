"""
DerinBot haritalama modu: dünya + robot + SLAM + RViz.

    ros2 launch derinbot_navigation mapping.launch.py

Başlatılanlar:
  1) derinbot_gazebo/sim.launch.py: Gazebo + yeraltı şehri, robot_state_publisher, spawn, ros_gz_bridge
     (kendi RViz'i kapalı; haritalama için aşağıdaki RViz açılır)
  2) slam_toolbox (online async): config/mapper_params.yaml ile, use_sim_time: true
  3) RViz: rviz/mapping.rviz (harita, LaserScan, robot, TF, kamera)

Robotu sürmek için ayrı terminalde:  ros2 run derinbot_gazebo derinbot_teleop
Haritayı kaydetmek için:            ros2 run nav2_map_server map_saver_cli -f <yol>/underground_city
"""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_nav = get_package_share_directory('derinbot_navigation')
    pkg_gazebo = get_package_share_directory('derinbot_gazebo')
    pkg_slam = get_package_share_directory('slam_toolbox')

    slam_params = os.path.join(pkg_nav, 'config', 'mapper_params.yaml')
    rviz_config = os.path.join(pkg_nav, 'rviz', 'mapping.rviz')

    world = LaunchConfiguration('world')
    x = LaunchConfiguration('x')
    y = LaunchConfiguration('y')
    yaw = LaunchConfiguration('yaw')
    rviz = LaunchConfiguration('rviz')

    declare_args = [
        DeclareLaunchArgument(
            'world', default_value=os.path.join(pkg_gazebo, 'worlds', 'underground_city.sdf'),
            description='Gazebo world dosyası'),
        DeclareLaunchArgument('x', default_value='-6.5', description='Başlangıç x (m)'),
        DeclareLaunchArgument('y', default_value='0.0', description='Başlangıç y (m)'),
        DeclareLaunchArgument('yaw', default_value='0.0', description='Başlangıç yönü (rad)'),
        DeclareLaunchArgument('rviz', default_value='true', description='RViz açılsın mı'),
    ]

    # 1) Dünya + robot + bridge (simülasyonun kendi RViz'i kapalı).
    #    GroupAction kapsamı: include'a verilen rviz:=false bu dosyanın 'rviz' argümanına sızmasın
    #    (ROS 2 launch'ta include argümanları kapsam yoksa üst dosyaya da geçer).
    simulation = GroupAction(actions=[
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(pkg_gazebo, 'launch', 'sim.launch.py')),
            launch_arguments={'world': world, 'x': x, 'y': y, 'yaw': yaw, 'rviz': 'false'}.items(),
        ),
    ])

    # 2) slam_toolbox (lifecycle düğümü; kendi launch dosyası configure/activate geçişlerini yapar).
    #    Robot dünyaya yerleşip /scan ve odom TF'i akmaya başlasın diye birkaç saniye sonra başlatılır.
    slam = TimerAction(period=5.0, actions=[
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(pkg_slam, 'launch', 'online_async_launch.py')),
            launch_arguments={'slam_params_file': slam_params, 'use_sim_time': 'true'}.items(),
        ),
    ])

    # 3) Haritalama RViz'i
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': True}],
        condition=IfCondition(rviz),
        output='screen',
    )

    return LaunchDescription(declare_args + [simulation, slam, rviz_node])
