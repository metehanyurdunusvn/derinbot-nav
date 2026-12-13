# DerinBot

Underground city explorer robot: maps the tunnels and rooms of a Cappadocia-style underground city, localizes itself in the saved map and navigates autonomously to selected rooms.
BIMU4101 – Introduction to Mobile Robotics, Final Project.

DerinBot is our midterm robot (SeraBot, https://github.com/metehanyurdunusvn/serabot) adapted for mapping and navigation.

| Underground city (dim, oil-lamp lighting) | Saved SLAM map |
|---|---|
| ![world](docs/images/newmap.png) | ![map](docs/images/saved_map.png) |

## Environment
- Ubuntu 26.04 LTS
- ROS 2 Lyrical
- Gazebo Jetty (gz-sim 10)

## Packages
| Package | Content |
|---|---|
| `derinbot_description` | URDF/Xacro robot model (`derinbot.urdf.xacro`, Gazebo plugins, sensors, visual-only appearance) |
| `derinbot_gazebo` | Underground city world and textures, robot + world launch (`sim.launch.py`), `ros_gz_bridge` config, arrow-key teleop (`derinbot_teleop`) |
| `derinbot_navigation` | Our own package: `mapping.launch.py`, parameter files (`config/`), saved map (`maps/`), RViz configs (`rviz/`), autonomous mapping tour (`mapping_tour`) |

## Installation

### 1. Dependencies
ROS 2 Lyrical and Gazebo Jetty must be installed. Additional packages:
```bash
sudo apt install ros-lyrical-ros-gz ros-lyrical-xacro ros-lyrical-robot-state-publisher \
  ros-lyrical-joint-state-publisher-gui ros-lyrical-teleop-twist-keyboard \
  ros-lyrical-slam-toolbox ros-lyrical-nav2-map-server ros-lyrical-tf2-tools ros-lyrical-rqt-tf-tree
```

### 2. Clone and build
The repository root is the colcon workspace.
```bash
git clone https://github.com/metehanyurdunusvn/derinbot-nav.git ~/derinbot-nav
cd ~/derinbot-nav
source /opt/ros/lyrical/setup.bash
colcon build --symlink-install
source install/setup.bash
```
> Run `colcon build` again after adding new files. Scripts (`derinbot_teleop`, `mapping_tour`) are installed as copies, so rebuild after editing them too.

## Running

### Simulation only (world + robot + RViz)
```bash
ros2 launch derinbot_gazebo sim.launch.py
```
Arguments: `world`, `x`, `y`, `yaw` (default start: entrance gallery, `-6.5 0.0 0.0`), `rviz`.

### Mapping mode (world + robot + SLAM + RViz)
```bash
ros2 launch derinbot_navigation mapping.launch.py
```
Starts Gazebo with the underground city, the robot and the bridge, `slam_toolbox` (online async, `config/mapper_params.yaml`) and RViz (`rviz/mapping.rviz`). The map grows in RViz while the robot moves.

Drive the robot in a second terminal, either manually or autonomously:
```bash
# Manual: arrow keys / numpad (8 forward, 2 back, 4/6 turn, 7/9/1/3 arcs, space or 5 stop, +/- speed, q quit)
ros2 run derinbot_gazebo derinbot_teleop

# Autonomous: 57-waypoint tour through every room, closing both loops (~10 min)
ros2 run derinbot_navigation mapping_tour
```

Save the map (`.pgm` + `.yaml`):
```bash
ros2 run nav2_map_server map_saver_cli -f ~/derinbot-nav/src/derinbot_navigation/maps/underground_city
```
or let the tour save it at the end: `ros2 run derinbot_navigation mapping_tour --ros-args -p save_map:=<path>`.

The saved map is `src/derinbot_navigation/maps/underground_city.{pgm,yaml}` (0.05 m/cell, 302 x 222 cells). Its `map` frame starts at the robot's start pose, i.e. map coordinates = world coordinates + (6.5, 0).

### Navigation mode
_To be added: `navigation.launch.py` (saved map + localization + navigation)._

## Robot interface

| Topic | Message type | Direction | Notes |
|---|---|---|---|
| `/scan` | `sensor_msgs/msg/LaserScan` | Gazebo → ROS | 10 Hz, 351 beams (±175°, 1°), 0.12–10 m, frame `lidar_link` |
| `/odom` | `nav_msgs/msg/Odometry` | Gazebo → ROS | 50 Hz, `odom` → `base_footprint` |
| `/cmd_vel` | `geometry_msgs/msg/TwistStamped` | ROS → Gazebo | velocity commands (stamped) |
| `/tf`, `/tf_static` | `tf2_msgs/msg/TFMessage` | – | `odom` → `base_footprint` from Gazebo DiffDrive; robot links from `robot_state_publisher` |
| `/imu` | `sensor_msgs/msg/Imu` | Gazebo → ROS | 100 Hz, frame `imu_link` |
| `/camera/image_raw`, `/camera/camera_info` | `sensor_msgs/msg/Image`, `CameraInfo` | Gazebo → ROS | 30 Hz, 640 x 480, frame `camera_optical_link` |
| `/joint_states` | `sensor_msgs/msg/JointState` | Gazebo → ROS | wheel joints |
| `/clock` | `rosgraph_msgs/msg/Clock` | Gazebo → ROS | simulation time (`use_sim_time: true` everywhere) |
| `/map` | `nav_msgs/msg/OccupancyGrid` | slam_toolbox | mapping mode |

TF tree in mapping mode: `map → odom → base_footprint → base_link → lidar_link / imu_link / camera_link → camera_optical_link` (plus visual-only frames). See `docs/images/tf_tree_mapping.png`.

## Troubleshooting
- **No sensor data:** the world file must contain the `gz-sim-sensors-system` (ogre2) and `gz-sim-imu-system` plugins.
- **Old world opens / Gazebo is slow:** a previous Gazebo server may still be running: `pgrep -af gz`, then `pkill -f gz-sim-main`.
- **`No such file or directory: ... .xacro` or missing textures:** run `colcon build` after pulling new files.
- **Robot does not move with teleop:** `/cmd_vel` is `TwistStamped`; use `derinbot_teleop` or `teleop_twist_keyboard --ros-args -p stamped:=true`, and make sure only one node publishes `/cmd_vel`.
