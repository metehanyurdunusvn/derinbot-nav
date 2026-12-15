#!/usr/bin/env python3
"""Visit named rooms using Nav2's existing NavigateToPose action."""
import argparse
import time

import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.parameter import Parameter

# Map coordinates from Metehan's handoff notes, not Gazebo world coordinates.
ROOMS = {
    'ahir': (3.2, 2.7),
    'sapel': (10.25, 2.9),
    'mutfak': (2.0, -4.2),
    'depo': (11.5, -3.5),
    'giris': (0.0, 0.0),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rooms', nargs='*', choices=ROOMS)
    parser.add_argument('--timeout', type=float, default=600.0,
                        help='Wall-clock timeout per room in seconds')
    args = parser.parse_args()
    rooms = args.rooms or ['ahir', 'sapel', 'mutfak']
    rclpy.init()
    navigator = BasicNavigator()
    navigator.set_parameters([Parameter('use_sim_time', value=True)])
    active = False
    try:
        if not navigator.nav_to_pose_client.wait_for_server(timeout_sec=10.0):
            raise RuntimeError('Start navigation.launch.py first')
        deadline = time.monotonic() + 10.0
        while navigator.get_clock().now().nanoseconds == 0:
            if time.monotonic() > deadline:
                raise RuntimeError('No simulation clock')
            rclpy.spin_once(navigator, timeout_sec=0.1)
        for room in rooms:
            x, y = ROOMS[room]
            goal = PoseStamped()
            goal.header.frame_id = 'map'
            goal.header.stamp = navigator.get_clock().now().to_msg()
            goal.pose.position.x = x
            goal.pose.position.y = y
            goal.pose.orientation.w = 1.0
            print(f'GOAL {room}: ({x}, {y})', flush=True)
            task = navigator.goToPose(goal)
            if task is None:
                raise RuntimeError(f'Goal rejected: {room}')
            active = True
            deadline = time.monotonic() + args.timeout
            while not navigator.isTaskComplete(task):
                if time.monotonic() > deadline:
                    raise RuntimeError(f'Timeout: {room}')
            active = False
            result = navigator.getResult()
            print(f'RESULT {room}: {result.name}', flush=True)
            if result != TaskResult.SUCCEEDED:
                raise RuntimeError(f'Navigation failed at {room}')
        print('TOUR COMPLETE', flush=True)
    finally:
        if active:
            navigator.cancelTask()
        navigator.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
