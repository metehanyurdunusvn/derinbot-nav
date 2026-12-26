# Samet: navigation and localization test notes

Date: 2026-12-14. Baseline: Metehan commit 1ccda72. ROS 2 Lyrical, Nav2 1.5.3, Gazebo Jetty 10.5.0, Ubuntu 26.04.1 WSL2.

## Run

From the repository root in Ubuntu:
```bash
source /opt/ros/lyrical/setup.bash
colcon build --symlink-install
source install/setup.bash
ros2 launch derinbot_navigation navigation.launch.py
```

In another terminal, source ROS and install/setup.bash in the same workspace and use the same ROS_DOMAIN_ID as the launch:
```bash
python3 src/derinbot_navigation/scripts/navigation_tour.py ahir sapel mutfak
```

## Unmapped obstacle scenario

Use a fresh navigation run (saved map; no SLAM). After Nav2 is active, send the robot from the entrance to the chapel. While it is still well clear of the obstacle location, spawn the rock in a separate terminal:

```bash
ros2 run ros_gz_sim create -world underground_city -name dusen_kaya -x 0.0 -y 0.55 -z 0.3 -file src/derinbot_navigation/config/fallen_rock.sdf
```

The rock follows the geometry specified in Metehan's handoff. World (0, 0.55) = map (6.5, 0.55); radius 0.30 m. Keep the saved map unchanged. Check the scan, local and global costmaps, global and local plans, robot clearance and final action result. Both global replanning and DWB can respond to the live obstacle; do not claim DWB alone caused a detour without evidence. See the successful v3 result below.

## Evidence so far

- Existing three packages built successfully. Existing source files unchanged.
- Saved map loaded: 302 x 222, 0.05 m per cell. AMCL and map_server activated, no SLAM node.
- All five navigation servers activated; 0.65 m smoke-test action returned SUCCEEDED with error code 0, goal tolerance 0.20 m.
- Correct localization at rest: estimated (0.466, -0.004), odom (0.466, -0.003).
- Deliberately wrong initial pose at (3.2, 2.7): estimate (3.167, 2.707).
- Global reinitialization: 3000 particles; eight stationary updates did not converge to the true location. Do not claim automatic recovery succeeded.
- Operator-assisted reinitialization near entrance: estimate (0.526, -0.006); Gazebo truth approximately (0.467, 0.003) in map coordinates, about 0.06 m error. Covariance x decreased from 0.0428 to 0.0303 m^2 across three updates. This is assisted recovery, not autonomous kidnapped-robot recovery.
- Room tour: barn, chapel and kitchen all returned SUCCEEDED, TOUR COMPLETE, process exit 0. Wall time 631.59 s. Final Gazebo position in map coordinates (1.998, -4.131), approximately 0.069 m from the kitchen target (2.0, -4.2). No manual driving during the tour.
- WSL GUI: RViz opens with QT_QPA_PLATFORM=xcb; shader and particle-cloud QoS warnings remain; visual evidence must be verified on the presentation laptop. Sim time much slower than wall time on this PC.

## Explanation for the presentation

AMCL estimates the map-to-odom transform using the saved map, odometry and laser scan. NavFn with A* searches the global costmap. DWB samples feasible differential-drive velocities and scores local trajectories against obstacle and path critics. Local costmap uses LiDAR in odom; global costmap combines the saved map with live obstacles in map frame. All simulation nodes use Gazebo clock and the robot accepts TwistStamped commands. The launch files connect existing components; the tour only sends named goals through Nav2 Simple Commander.

## Return regression and safety tuning

After the successful three-room tour, returning from the kitchen failed with NavFn error 208 (no path). At rest after recovery, Gazebo truth was (2.013,-3.673), AMCL estimate (1.884,-3.411), about 0.292 m error; AMCL was in a non-traversable map cell. Nearest scan return was 0.172 m. User observed apparent wall contact; no contact sensor recording is available. Root cause may include localization drift and narrow clearance. Do not infer confirmed contact from range alone.

Changed only Samet's own files: more frequent AMCL updates, higher minimum particle count, lower initial motion noise hypotheses and sigma_hit, reduced controller speed, greater costmap padding and inflation, stronger obstacle critic, independent Nav2 Collision Monitor approach filter. These are candidate improvements requiring repeat tests, not proof of collision-free operation. All Nav2 motion commands are routed through the monitor.

Rotation Shim regression: the first safety-tuned run reached the kitchen but stalled during the return; measured alternating angular commands +/-0.0263 rad/s, zero linear velocity, and nearest scan 0.63-0.64 m. Monitor passed the commands unchanged. Added Nav2 Rotation Shim around DWB and odd angular sample count. Both kitchen and entrance returned SUCCEEDED, TOUR COMPLETE, exit 0 in 367.06 s wall time. Final Gazebo map coordinates (0.0018,-0.0636), 0.064 m from entrance goal. Collision-free operation is not proven by action success alone. Rock trial results follow.

Rock trial v2: runtime spawn succeeded; robot stopped near (5.96,0.31), sampled minimum center distance 0.592 m, action timed out. Collision Monitor reduced rotation from 0.6 to 0.05 rad/s. Global costmap sampled at the rock showed no lethal cells; both live obstacle-source configurations defaulted max_obstacle_height to 0.0 despite layer maximum 2.0. Explicitly set source height 0-2 m and inf_is_valid true in both costmaps; retain safety monitor. The repeat test is recorded below.

## Rock trial v3 (successful after costmap fix)

Dynamic spawn during navigation from entrance to chapel. Goal SUCCEEDED, TOUR COMPLETE, exit 0. Wall duration 413.75 s. Sampled minimum robot-center to rock-center distance 0.8965 m, compared with 0.592 m during failed v2. At map x=6.4894 m robot y=-0.3556 m, passing south of the rock at (6.5,0.55). Final Gazebo map pose (9.955,2.954), distance 0.300 m from target (10.25,2.9). Nav2 success is relative to estimated pose; ground truth error needs further evaluation. Sampled clearance is not continuous contact instrumentation. No manual driving, safety monitor retained. CSV trace is recorded in docs/evidence/rock_trial_v3.csv. Final four-goal regression completed successfully; see below.

Chapel AMCL stationary update check after v3: estimate moved from (10.058,2.851) to (10.050,2.859), approximately 0.134 m from Gazebo truth. Final regression with rock removed started. Live ROS graph verified publishers and RViz subscribers for /plan, /local_plan, /particle_cloud and both costmaps. QoS matched for each. A 10 s wall-time probe received 7 global plans, 6 particle clouds, 2 global costmaps, 3 local costmaps but no local plan message in that interval; actual local plan rendering still requires verification.

Live path validation during final regression: received 21 /local_plan messages (first had 8 poses in odom), 22 /transformed_global_plan messages (first 79 poses in odom), 11 /plan messages (first 231 poses in map). All five requested visualization data streams have now been observed; GUI rendering and screenshots remain to be checked.

## Static review before delivery

Claude Code reviewed the five pasted configuration/launch/tour files against pre-Lyrical behavior. The flagged primary-controller nesting and duplicate localization lifecycle manager are not defects in the installed Lyrical release: live logs show both RotationShim and nested DWB loaded, and the installed localization_launch.py contains no lifecycle manager. Installed BasicNavigator signature supports isTaskComplete(task); successful actions validate the actual API and FeasiblePathHandler. The tour should be launched after all managed nodes are active, as in the documented procedure. No runtime code changed in response to these outdated findings.

## Final four-goal regression

With the final obstacle-source settings and fresh world (no rock), all four goals ahir, sapel, mutfak, giris returned SUCCEEDED, TOUR COMPLETE, process exit 0. Wall duration 1009.87 s. Raw action log: docs/evidence/final_regression.log. This is the final runtime validation; no further configuration changes were made.

## Presentation evidence

The measured Gazebo trajectory over the saved map is plotted in docs/evidence/rock_trajectory.png. The GIF in the same directory is an accelerated replay of the recorded positions, not a Gazebo screen recording. Both are derived from rock_trial_v3.csv. Two WSL window captures were blank and are not included as evidence. Capture actual RViz/Gazebo footage on the demo computer.


## Final evidence follow-up (26 December 2026)

A fresh saved-map localization run now includes the missing **moving wrong-pose experiment**. The 4.141 m initial position error increased to 4.389 m after movement. Global relocalization plus another movement reduced the post-reset error to 3.949 m, still not correct. Assisted initialization near the measured position followed by motion gave 0.053 m error. The test therefore documents the limitation honestly, not automatic recovery.

A fresh navigation run visited barn, chapel and kitchen consecutively without manual driving or localization reset. All three actions succeeded. A runtime rock was inserted during the chapel leg, the minimum sampled robot-center to rock-center distance was 0.909 m, and it was removed after that goal. True target errors were 0.163 m, 0.275 m and 0.019 m. No navigation parameter values or saved map were changed.

Real RViz/Gazebo screenshots, the navigation-mode rqt_tf_tree image, motion logs, CSV traces, plots and actual recordings are now linked in [the final report handoff](evidence/final_demo/REPORT_HANDOFF.md). The backup video includes a short live SLAM building excerpt and the localization/navigation recordings with labeled acceleration.
