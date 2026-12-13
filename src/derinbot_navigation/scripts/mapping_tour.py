#!/usr/bin/env python3
"""
DerinBot otonom haritalama turu.

mapping.launch.py çalışırken robotu yeraltı şehrinin bütün odalarından geçiren bir yol noktası turu.
Robotun konumu SLAM'den okunur (TF: map -> base_footprint); robot her yol noktasına yerinde döner,
sonra yön düzeltmesiyle ilerler. 'spin' noktalarında 360° dönerek çevreyi tarar. Tur iki döngüyü
kapatır (loop closure için) ve başlangıç noktasına döner.

    ros2 launch derinbot_navigation mapping.launch.py           # 1. terminal
    ros2 run derinbot_navigation mapping_tour                   # 2. terminal
    ros2 run derinbot_navigation mapping_tour --ros-args -p save_map:=$HOME/underground_city

Parametreler:
    spawn_x, spawn_y   robotun dünyadaki başlangıç noktası (map frame bu noktada başlar), varsayılan -6.5, 0
    speed, turn        en yüksek doğrusal (m/s) ve açısal (rad/s) hız, varsayılan 0.25, 0.6
    max_waypoints      test için turu kısaltır (0 = hepsi)
    save_map           boş değilse tur bitince haritayı bu yola kaydeder (map_saver_cli, .pgm + .yaml)

Yol noktaları dünya koordinatlarındadır ve robotun 0.30 m yarıçapı kadar pay bırakılarak dünya
dosyasının çarpışma geometrisine karşı kontrol edilmiştir.
"""

import math
import subprocess
import time

from geometry_msgs.msg import TwistStamped
import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener

# (tür, x, y) dünya koordinatları; 'spin' = o noktada 360° dönüş
ROUTE = [
    ('spin', -6.5, 0.0),                                                                   # giriş galerisi
    ('go', -3.3, 0.0), ('go', -3.3, 1.5), ('go', -3.3, 2.6), ('spin', -3.3, 2.6),            # ahır
    ('go', -4.4, 2.7), ('go', -4.4, 4.3), ('go', -2.2, 4.3), ('go', -2.2, 2.7), ('go', -3.3, 2.6),
    ('go', -3.3, 1.5), ('go', -3.3, 0.0),
    ('go', 3.0, 0.0), ('go', 3.0, 1.6), ('go', 3.0, 2.85), ('spin', 3.0, 2.85),              # şapel
    ('go', 1.6, 2.9), ('go', 1.6, 4.8), ('go', 3.75, 4.8), ('go', 6.0, 4.8), ('go', 6.0, 2.9),
    ('go', 3.75, 2.9), ('go', 3.0, 2.85), ('go', 3.0, 1.6), ('go', 3.0, 0.0),
    ('go', 5.2, 0.0), ('go', 5.9, 0.9), ('spin', 5.9, 0.9), ('go', 5.9, -0.9),               # havalandırma
    ('go', 6.8, -1.1), ('go', 6.8, -2.6), ('spin', 6.8, -2.6),                               # depo
    ('go', 6.0, -3.2), ('go', 6.0, -4.2), ('go', 3.6, -4.2), ('go', 3.6, -3.3), ('spin', 3.6, -3.3),
    ('go', 2.4, -3.3), ('go', 0.8, -3.3), ('spin', 0.8, -3.3),                               # üzüm işliği
    ('go', -0.5, -3.3), ('go', -0.5, -4.1), ('go', -1.8, -4.1), ('go', -3.0, -4.2), ('spin', -3.0, -4.2),  # mutfak
    ('go', -5.75, -4.1), ('go', -5.75, -2.6), ('go', -5.75, -1.0), ('go', -6.5, 0.0), ('spin', -6.5, 0.0),  # büyük döngü kapandı
    ('go', -3.3, 0.0), ('go', 0.4, 0.0), ('go', 0.4, -1.6), ('go', 0.4, -2.8), ('spin', 0.4, -2.8),       # küçük döngü
    ('go', 0.4, -0.3), ('go', -6.5, 0.0),
]

ARRIVE_TOL = 0.12        # m
HEADING_TOL = 0.25       # rad; daha büyük yön hatasında önce yerinde dön
FRONT_STOP = 0.30        # m; ön sektörde (±25°) bundan yakın engel varsa ilerleme
BLOCKED_SKIP = 8.0       # s; bu kadar süre önü kapalı kalırsa yol noktasını atla


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


class MappingTour(Node):
    def __init__(self):
        super().__init__('mapping_tour', parameter_overrides=[Parameter('use_sim_time', value=True)])
        self.spawn = (float(self.declare_parameter('spawn_x', -6.5).value),
                      float(self.declare_parameter('spawn_y', 0.0).value))
        self.speed = float(self.declare_parameter('speed', 0.25).value)
        self.turn = float(self.declare_parameter('turn', 0.6).value)
        n = int(self.declare_parameter('max_waypoints', 0).value)
        self.save_map = str(self.declare_parameter('save_map', '').value)
        self.route = ROUTE[:n] if n > 0 else ROUTE

        self.tf = Buffer()
        self.tf_listener = TransformListener(self.tf, self)
        self.pub = self.create_publisher(TwistStamped, 'cmd_vel', 10)
        self.create_subscription(LaserScan, 'scan', self.on_scan, qos_profile_sensor_data)
        self.front = math.inf
        self.i = 0
        self.spin_acc = None
        self.prev_yaw = None
        self.blocked_since = None
        self.skipped = 0
        self.done = False
        self.t0 = time.time()
        self.create_timer(0.05, self.step)
        self.get_logger().info(f'Haritalama turu: {len(self.route)} yol noktası')

    def on_scan(self, msg):
        front = [r for k, r in enumerate(msg.ranges)
                 if abs(msg.angle_min + k * msg.angle_increment) <= math.radians(25) and math.isfinite(r)]
        self.front = min(front) if front else math.inf

    def pose(self):
        """Robotun dünya koordinatlarındaki konumu (x, y, yaw); map frame başlangıç noktasındadır."""
        try:
            t = self.tf.lookup_transform('map', 'base_footprint', rclpy.time.Time())
        except Exception:
            return None
        q = t.transform.rotation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        return t.transform.translation.x + self.spawn[0], t.transform.translation.y + self.spawn[1], yaw

    def cmd(self, v, w):
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'base_footprint'
        msg.twist.linear.x = float(v)
        msg.twist.angular.z = float(w)
        self.pub.publish(msg)

    def step(self):
        if self.done:
            return
        p = self.pose()
        if p is None:
            return                                    # SLAM henüz map frame'ini yayınlamadı
        if self.i >= len(self.route):
            self.cmd(0, 0)
            self.done = True
            self.get_logger().info(f'Tur bitti: {time.time() - self.t0:.0f} s, atlanan nokta: {self.skipped}')
            return
        kind, wx, wy = self.route[self.i]
        x, y, yaw = p

        if kind == 'spin':                             # yerinde 360° dönüş
            if self.spin_acc is None:
                self.spin_acc, self.prev_yaw = 0.0, yaw
            self.spin_acc += abs(wrap(yaw - self.prev_yaw))
            self.prev_yaw = yaw
            if self.spin_acc >= 2 * math.pi:
                self.spin_acc = None
                self.advance(p)
            else:
                self.cmd(0, min(0.5, self.turn))
            return

        dx, dy = wx - x, wy - y
        dist = math.hypot(dx, dy)
        if dist < ARRIVE_TOL:
            self.advance(p)
            return
        err = wrap(math.atan2(dy, dx) - yaw)
        if abs(err) > HEADING_TOL:                     # önce hedefe dön
            self.cmd(0, max(-self.turn, min(self.turn, 1.5 * err)))
            self.blocked_since = None
            return
        if self.front < FRONT_STOP:                    # güvenlik: önü kapalıysa bekle, uzun sürerse atla
            if self.blocked_since is None:
                self.blocked_since = time.time()
            if time.time() - self.blocked_since > BLOCKED_SKIP:
                self.get_logger().warning(f'Yol noktası {self.i + 1} engelli, atlanıyor')
                self.skipped += 1
                self.advance(p)
            else:
                self.cmd(0, 0)
            return
        self.blocked_since = None
        v = max(0.08, min(self.speed, 0.6 * dist))
        self.cmd(v, max(-0.5, min(0.5, 1.5 * err)))

    def advance(self, p):
        kind, wx, wy = self.route[self.i]
        self.get_logger().info(f'[{self.i + 1}/{len(self.route)}] {kind} ({wx:.2f}, {wy:.2f}) '
                               f'-> konum ({p[0]:.2f}, {p[1]:.2f}), t={time.time() - self.t0:.0f} s')
        self.i += 1
        self.blocked_since = None


def main():
    rclpy.init()
    node = MappingTour()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.05)
    except KeyboardInterrupt:
        pass
    finally:
        node.cmd(0, 0)
        save_map = node.save_map
        node.destroy_node()
        rclpy.try_shutdown()
    if save_map:
        time.sleep(3.0)                                # son harita güncellemesi gelsin
        subprocess.run(['ros2', 'run', 'nav2_map_server', 'map_saver_cli', '-f', save_map,
                        '--ros-args', '-p', 'use_sim_time:=true'], check=False)


if __name__ == '__main__':
    main()
