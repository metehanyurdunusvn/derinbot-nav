# DerinBot final report handoff - 26 December 2026

This folder contains real Gazebo/RViz screenshots, screen recordings and fresh measured test results for Samet's localization/navigation contribution. Images were captured from an isolated Xvfb display after the earlier WSLg blank-capture problem. No navigation parameter values or saved map were changed for these tests.

## Localization: wrong initial pose while moving

Fresh localization launch, saved map loaded, SLAM off. The initial pose was deliberately set to (3.2, 2.7) m in the map frame. The robot was driven using slow stamped velocity commands in localization mode; forward motion was guarded using the front LiDAR range. It moved and rotated before the first measurement, then underwent global relocalization and moved/rotated again. AMCL did not automatically recover from this severe wrong pose. The final result followed explicit operator-assisted reinitialization near the known real pose, not autonomous recovery.

Gazebo model position was converted to map coordinates by adding 6.5 m to world x; y was unchanged. The table reports sampled ground truth and AMCL position at the marked phases. Measurements were sampled at stopped phases; small sampling delay is possible. Particle covariance can decrease while the estimate stays wrong, indicating false confidence in a local hypothesis.

| Phase | Gazebo truth (m) | AMCL (m) | Euclidean error (m) | Particles |
|---|---|---|---:|---:|
| loc_01_correct_start | (-0.000, 0.000) | (0.069, 0.000) | 0.069 | 2576 |
| loc_02_wrong_initial | (-0.000, 0.000) | (3.091, 2.756) | 4.141 | 3000 |
| loc_03_after_motion | (0.847, -0.098) | (3.313, 3.533) | 4.389 | 1001 |
| loc_04_global_reset | (0.847, -0.098) | (7.737, -0.540) | 6.905 | 3000 |
| loc_05_global_after_motion | (0.932, -0.237) | (3.301, 2.922) | 3.949 | 1001 |
| loc_06_operator_assisted | (0.893, -0.267) | (0.941, -0.245) | 0.053 | 1001 |

Evidence: [CSV](localization_motion.csv), [error plot](localization_error_plot.png), [wrong pose](loc_02_wrong_initial.png), [after motion](loc_03_after_motion.png), [global reset](loc_04_global_reset.png), [after global + motion](loc_05_global_after_motion.png), [assisted recovery](loc_06_operator_assisted.png), [actual localization recording](localization_live.mp4).

## Three sequential navigation goals and obstacle avoidance

Using the same uninterrupted navigation launch with the saved map and AMCL, the named-room tour executable was invoked successively for the barn, chapel and kitchen. No manual driving or localization reset was used during this navigation trial. A rock absent from the saved map was spawned while the robot was navigating toward the chapel; its world center was (0, 0.55), map center (6.5, 0.55), radius 0.30 m. Once the chapel action finished, the test rock was removed before the kitchen action. Both global replanning and DWB local control contributed to navigation; the detour should not be attributed to DWB alone.

| Goal | Action result | Gazebo truth (m) | True target error (m) | Min sampled rock-center distance (m) |
|---|---|---|---:|---:|
| ahir | SUCCEEDED | (3.081, 2.588) | 0.163 | - |
| sapel | SUCCEEDED | (9.977, 2.931) | 0.275 | 0.909 |
| mutfak | SUCCEEDED | (2.008, -4.182) | 0.019 | - |

Action success is judged by Nav2 relative to the estimated pose, not absolute Gazebo pose; a true error above the configured 0.20 m estimated-pose tolerance is therefore possible. Sampled center distance is not continuous collision/contact instrumentation. The saved map remained unchanged.

Evidence: [navigation results CSV](navigation_results.csv), [ground truth trace](navigation_ground_truth.csv), [trajectory plot](navigation_ground_truth_plot.png).

| Report requirement | Actual evidence |
|---|---|
| Global/local plan and costmaps | [RViz - barn](ahir_plans_costmaps.png), [RViz - chapel](sapel_plans_costmaps.png), [local costmap / plan detail](local_costmap_and_plan_detail.png) |
| Three goal poses | [barn](ahir_goal_result.png), [chapel](sapel_goal_result.png), [kitchen](mutfak_goal_result.png) |
| New rock | [spawn](rock_01_spawned.png), [live plans](rock_02_live_plans.png), [Gazebo passing](rock_gazebo_passing.png), [RViz/Gazebo detour](rock_04_detour.png) |
| Navigation TF tree | [rqt_tf_tree screenshot](navigation_tf_tree.png) |
| Full system diagram | [system overview diagram](../../images/system_overview.png) |
| Complete backup demo | [accelerated, labelled actual footage](derinbot_backup_demo.mp4) |
| Raw recordings | [mapping excerpt](mapping_live.mp4), [localization](localization_live.mp4), [navigation](navigation_live.mp4) |

Mapping footage shows a short actual SLAM building excerpt, not a recreation of the prior complete 57-waypoint map-building run. During this short live excerpt, the SLAM occupancy grid grew from 195 x 141 (1,488 known cells) to 233 x 171 (7,671 known cells). The existing full mapping evidence and final saved map remain in the repository. The 3 min 32 sec H.264 backup video is composed only from real screen recordings with explicitly labeled playback acceleration. No simulated trajectory animation is presented as live recording.

## Reproduction and changes

The updated root README includes install, localization, navigation and obstacle test commands. The navigation package manifest lists the actual Nav2 runtime dependencies and the named-room tour is installed as a ROS 2 executable. All reported test results run against the existing merged navigation parameters; code changes were limited to packaging and documentation.

Three-goal repeat outcome: **3/3 actions succeeded**.
