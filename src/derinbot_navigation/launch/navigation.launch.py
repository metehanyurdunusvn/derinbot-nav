"""Navigation mode: saved-map localization and the required Nav2 servers."""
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
    params = os.path.join(nav, 'config', 'navigation_params.yaml')
    rviz = LaunchConfiguration('rviz')
    # Reuse our localization launch. No mapping or SLAM in navigation mode.
    localization = GroupAction(actions=[IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(nav, 'launch', 'localization.launch.py')),
        launch_arguments={'rviz': 'false'}.items(),
    )])

    # Nav2 navigation and independent scan-based safety filtering.
    servers = [
        ('nav2_collision_monitor', 'collision_monitor'),
        ('nav2_controller', 'controller_server'),
        ('nav2_planner', 'planner_server'),
        ('nav2_behaviors', 'behavior_server'),
        ('nav2_bt_navigator', 'bt_navigator'),
        ('nav2_waypoint_follower', 'waypoint_follower'),
    ]
    nodes = [Node(package=pkg, executable=name, name=name,
                  parameters=[params], output='screen',
                  remappings=[('cmd_vel', 'cmd_vel_nav')]
                  if name in ('controller_server', 'behavior_server') else [])
             for pkg, name in servers]
    manager = Node(
        package='nav2_lifecycle_manager', executable='lifecycle_manager',
        name='lifecycle_manager_navigation',
        parameters=[{'use_sim_time': True, 'autostart': True,
                     'node_names': [name for _, name in servers]}],
        output='screen',
    )
    viewer = Node(
        package='rviz2', executable='rviz2',
        arguments=['-d', os.path.join(nav, 'rviz', 'navigation.rviz')],
        parameters=[{'use_sim_time': True}],
        additional_env={'QT_QPA_PLATFORM': 'xcb'},
        condition=IfCondition(rviz), output='screen',
    )
    return LaunchDescription([
        DeclareLaunchArgument('rviz', default_value='true'),
        localization, *nodes, manager, viewer,
    ])
