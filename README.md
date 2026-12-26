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
| `derinbot_navigation` | Our own package: `mapping.launch.py`, parameter files (`config/`), saved map (`maps/`), RViz configs (`rviz/`), autonomous mapping tour (`mapping_tour`), saved-map localization (`localization.launch.py`), Nav2 navigation (`navigation.launch.py`) and named-room tour (`navigation_tour`) |

## Installation

### 1. Dependencies
ROS 2 Lyrical and Gazebo Jetty must be installed. Additional packages:
```bash
sudo apt install ros-lyrical-ros-gz ros-lyrical-xacro ros-lyrical-robot-state-publisher \
  ros-lyrical-joint-state-publisher-gui ros-lyrical-teleop-twist-keyboard \
  ros-lyrical-slam-toolbox ros-lyrical-nav2-map-server ros-lyrical-tf2-tools ros-lyrical-rqt-tf-tree \
  ros-lyrical-navigation2 ros-lyrical-nav2-bringup ros-lyrical-nav2-simple-commander \
  ros-lyrical-nav2-rotation-shim-controller ros-lyrical-nav2-collision-monitor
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
> Run `colcon build` again after adding new files. Scripts (`derinbot_teleop`, `mapping_tour`, `navigation_tour`) are installed as copies, so rebuild after editing them too.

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

### Localization mode (saved map + AMCL; no SLAM)

```bash
ros2 launch derinbot_navigation localization.launch.py
```

RViz displays the saved map, robot, laser scan, TF and AMCL particle cloud.
Use **2D Pose Estimate** to deliberately set an incorrect pose. Drive slowly with
`ros2 run derinbot_gazebo derinbot_teleop` in a second terminal and observe
the estimate as the robot moves. Global reinitialization can be requested with
`ros2 service call /reinitialize_global_localization std_srvs/srv/Empty "{}"`.
If it does not converge, report that limitation and use a known approximate pose
to recover; the severe wrong-pose trials did not converge automatically
with either stationary or moving global relocalization. A new controlled moderate-offset trial demonstrated autonomous recovery during motion: the measured position error fell from 1.179 m to 0.036 m without another initial-pose message. See the [convergence test and evidence](docs/evidence/final_demo/amcl_convergence/README.md).

### Navigation mode (saved map + AMCL + Nav2 + RViz; no SLAM)

```bash
ros2 launch derinbot_navigation navigation.launch.py
```

Wait for localization and navigation lifecycle nodes to become active. In a
second terminal, from the same workspace and with the same ROS_DOMAIN_ID:

```bash
source /opt/ros/lyrical/setup.bash
source install/setup.bash
ros2 run derinbot_navigation navigation_tour ahir sapel mutfak giris --timeout 900
```

The source script can also be run directly:
`python3 src/derinbot_navigation/scripts/navigation_tour.py ahir sapel mutfak giris --timeout 900`.
The names mean barn, chapel, kitchen and entrance. Goals use the map frame.
The timeout is wall-clock seconds per goal; slow software rendering can affect
the duration of a test.

The global planner is NavFn in A* mode; the local controller is Rotation Shim
with DWB. Both costmaps receive live LiDAR observations. Collision Monitor
filters navigation velocity commands before publishing to /cmd_vel. RViz is
configured for the particle cloud, global and local plans and both costmaps.

### Unmapped obstacle test

Start a **fresh** navigation run and send a goal to the chapel:

```bash
ros2 run derinbot_navigation navigation_tour sapel --timeout 900
```

Once navigation starts, while the robot is still clear of the location, spawn
a rock that is absent from the saved map in another terminal (workspace root):

```bash
ros2 run ros_gz_sim create -world underground_city -name dusen_kaya -x 0.0 -y 0.55 -z 0.3 -file src/derinbot_navigation/config/fallen_rock.sdf
```

Observe the obstacle and paths in RViz and the robot's detour in Gazebo.
Global replanning and local control can both contribute; the saved map is
not modified. Test results and known limitations are in
[Samet's navigation test notes](docs/samet_navigation_tests.md).

For a live transform tree in either mode, run `ros2 run rqt_tf_tree rqt_tf_tree`
in a separate sourced terminal.

## Final report and backup demo

[Final report handoff: measured results, real RViz/Gazebo screenshots, TF tree, plots, and backup demo](docs/evidence/final_demo/REPORT_HANDOFF.md).
The [short H.264 backup demo](docs/evidence/final_demo/derinbot_backup_demo.mp4) uses actual accelerated screen recordings. Raw recordings are linked in the handoff.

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
| `/map` | `nav_msgs/msg/OccupancyGrid` | slam_toolbox / map_server | mapping / saved-map localization and navigation |

TF tree (mapping and localization/navigation modes): `map → odom → base_footprint → base_link → lidar_link / imu_link / camera_link → camera_optical_link` (plus visual-only frames). See `docs/images/tf_tree_mapping.png`.

## Troubleshooting
- **No sensor data:** the world file must contain the `gz-sim-sensors-system` (ogre2) and `gz-sim-imu-system` plugins.
- **Old world opens / Gazebo is slow:** a previous Gazebo server may still be running: `pgrep -af gz`, then `pkill -f gz-sim-main`.
- **`No such file or directory: ... .xacro` or missing textures:** run `colcon build` after pulling new files.
- **Robot does not move with teleop:** `/cmd_vel` is `TwistStamped`; use `derinbot_teleop` or `teleop_twist_keyboard --ros-args -p stamped:=true`, and make sure only one node publishes `/cmd_vel`.
