# AMCL convergence under motion - moderate initial error

**Result: autonomous convergence demonstrated.** The entrance spawn was unchanged; localization used the saved map and AMCL (no SLAM), with the committed localization parameters unchanged. The injected pose was (1.15, 0.35, 0.30 rad) instead of the true entrance pose approximately (0, 0, 0), an intentional 1.202 m positional error. Initial Gaussian standard deviations were 0.55 m in x/y and 0.40 rad in yaw. The first measured AMCL estimate was 1.179 m from independent Gazebo ground truth. The robot was commanded forward, rotated both ways, and drove forward again. No further /initialpose message, global relocalization, or manual pose correction was used after the single initial injection. After stopping, the measured error was 0.036 m (96.9% reduction); final yaw error was 0.18 degrees.

| Phase | Sim. s after wrong pose | Truth x, y (m) | AMCL x, y (m) | Position error (m) |
|---|---:|---|---|---:|
| wrong_initial | 0.00 | (-0.000, 0.000) | (1.141, 0.295) | 1.179 |
| forward_end | 7.00 | (1.036, -0.000) | (1.017, -0.008) | 0.020 |
| rotate_left_end | 11.50 | (1.138, -0.100) | (1.061, -0.033) | 0.102 |
| rotate_right_end | 16.00 | (1.039, 0.002) | (1.070, -0.055) | 0.065 |
| forward_again_end | 21.00 | (1.679, -0.030) | (1.681, -0.066) | 0.036 |
| final_stop_end | 23.00 | (1.681, -0.030) | (1.681, -0.066) | 0.036 |


The first forward phase alone reduced the measured error to 0.020 m. The motion sequence ended approximately 23.0 simulated seconds after injecting the wrong pose. Uncertainty contracted as the laser measurements and motion disambiguated the pose. This is a controlled moderate-error test, not proof that the algorithm can recover from any wrong pose. The separate severe ~4 m test in the parent folder failed to recover automatically.

## Evidence

- [Error and uncertainty plot](convergence_error.png), [ground-truth vs AMCL trace](convergence_trajectory.png)
- [Actual RViz screenshots: before](01_baseline.png), [wrong pose](02_wrong_initial.png), [after forward motion](03_after_forward.png), [after rotation](04_after_rotation.png), [after motion](05_after_motion.png), [final](06_final.png)
- [Actual continuous RViz screen recording](live.mp4) (107.3 seconds real time; not a trajectory animation)
- [Raw measurements](measurements.csv), [exact injected pose](injected_pose.txt), [measurement script used](reproduce_amcl_convergence.py)

## Measurement and reproduction notes

The measurement script independently subscribes to Gazebo /world/underground_city/dynamic_pose/info for the derinbot model, converting world x to map x by adding 6.5 m. It also subscribes to ROS /amcl_pose, /particle_cloud and /clock. Samples are taken periodically while moving; a recorded AMCL pose may lag truth slightly. The error plot takes one near-simultaneous pair per new AMCL estimate (absolute stamp difference at most 0.35 s), then marks the final stopped measurement, when the robot pose is stable. The particle count in the CSV is the latest received particle cloud, not necessarily synchronized with the initial AMCL publication. The robot was commanded by /cmd_vel with a front-LiDAR forward-motion guard, not by feeding ground truth to AMCL. Ground truth is for evaluation and deliberate initial error construction only.

Launch localization using the root README. In this test an isolated Xvfb display :96 at 1600x900, ROS_DOMAIN_ID=86 and GZ_PARTITION=derinbot_convergence were used. With ROS and the workspace sourced, run the included script with --out PATH in that same environment. To obtain a baseline AMCL update while initially stationary, request /request_nomotion_update (std_srvs/srv/Empty) before the wrong pose is injected. The measurement helper hit a Gazebo Python transport teardown segmentation fault **after** the final row, screenshots, and closed MP4 had been saved; it did not interrupt the motion experiment or AMCL. The CSV and video were verified after completion.
