"""Saved-map localization: Gazebo + map_server + AMCL + RViz, without SLAM."""
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, GroupAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    nav = get_package_share_directory('derinbot_navigation')
    gazebo = get_package_share_directory('derinbot_gazebo')
    bringup = get_package_share_directory('nav2_bringup')
    params = os.path.join(nav, 'config', 'localization_params.yaml')
    saved_map = LaunchConfiguration('map')
    rviz = LaunchConfiguration('rviz')

    # Reuse Metehan's simulation unchanged; scope its RViz argument.
    simulation = GroupAction(actions=[IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(gazebo, 'launch', 'sim.launch.py')),
        launch_arguments={'rviz': 'false'}.items(),
    )])

    # Nav2 starts map_server and AMCL; our lifecycle manager activates them.
    localization = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(bringup, 'launch', 'localization_launch.py')),
        launch_arguments={
            'map': saved_map, 'params_file': params,
            'use_sim_time': 'true', 'use_composition': 'False',
        }.items(),
    )

    manager = Node(
        package='nav2_lifecycle_manager', executable='lifecycle_manager',
        name='lifecycle_manager_localization', output='screen',
        parameters=[{'use_sim_time': True, 'autostart': True,
                     'node_names': ['map_server', 'amcl']}],
    )

    viewer = Node(
        package='rviz2', executable='rviz2',
        arguments=['-d', os.path.join(nav, 'rviz', 'localization.rviz')],
        parameters=[{'use_sim_time': True}],
        additional_env={'QT_QPA_PLATFORM': 'xcb'},
        condition=IfCondition(rviz), output='screen',
    )
    return LaunchDescription([
        DeclareLaunchArgument('map', default_value=os.path.join(nav, 'maps', 'underground_city.yaml')),
        DeclareLaunchArgument('rviz', default_value='true'),
        simulation, localization, manager, viewer,
    ])
