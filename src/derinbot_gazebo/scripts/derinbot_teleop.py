#!/usr/bin/env python3
"""
DerinBot klavye teleop: yön okları ve numpad ile sürüş.

/cmd_vel'e geometry_msgs/msg/TwistStamped yayınlar (bridge bu tipi bekler).
Bir yön tuşuna basınca robot o hareketi sürdürür; durdurmak için Boşluk veya numpad 5.

    ↑ / 8   ileri             7   ileri-sola       9   ileri-sağa
    ↓ / 2   geri              1   geri-sola        3   geri-sağa
    ← / 4   yerinde sola      → / 6   yerinde sağa
    Boşluk / 5   dur          + / -   hızı artır / azalt        q   çıkış

Numpad hem NumLock açıkken (rakamlar) hem kapalıyken (ok/Home/PgUp... kodları) çalışır.

Kullanım:
    ros2 run derinbot_gazebo derinbot_teleop
    ros2 run derinbot_gazebo derinbot_teleop --ros-args -p speed:=0.2 -p turn:=0.5
"""

import os
import select
import sys
import termios
import tty

from geometry_msgs.msg import TwistStamped
import rclpy
from rclpy.node import Node

# Tuş -> (doğrusal yön, açısal yön). Değerler speed / turn ile çarpılır.
MOVES = {
    'up': (1, 0), 'down': (-1, 0), 'left': (0, 1), 'right': (0, -1),
    'up_left': (1, 1), 'up_right': (1, -1), 'down_left': (-1, -1), 'down_right': (-1, 1),
    'stop': (0, 0),
}

# Terminalin gönderdiği karakter dizileri -> komut adı
KEYS = {
    '\x1b[A': 'up', '\x1b[B': 'down', '\x1b[D': 'left', '\x1b[C': 'right',          # yön okları
    '8': 'up', '2': 'down', '4': 'left', '6': 'right',                              # numpad (NumLock açık)
    '7': 'up_left', '9': 'up_right', '1': 'down_left', '3': 'down_right',
    '5': 'stop', ' ': 'stop',
    '\x1b[H': 'up_left', '\x1b[1~': 'up_left', '\x1bOH': 'up_left',                 # numpad (NumLock kapalı)
    '\x1b[5~': 'up_right', '\x1b[F': 'down_left', '\x1b[4~': 'down_left', '\x1bOF': 'down_left',
    '\x1b[6~': 'down_right', '\x1b[E': 'stop', '\x1b[G': 'stop', '\x1bOE': 'stop',
    '+': 'faster', '-': 'slower', 'q': 'quit', '\x03': 'quit',
}

HELP = __doc__.split('Kullanım:')[0].split('\n', 2)[2]


class KeyReader:
    """Terminali ham moda alır, tek tuşları ve ESC dizilerini okur."""

    def __init__(self):
        self.fd = sys.stdin.fileno()
        self.saved = termios.tcgetattr(self.fd)
        tty.setraw(self.fd)

    def read(self, timeout):
        ready, _, _ = select.select([self.fd], [], [], timeout)
        if not ready:
            return None
        key = os.read(self.fd, 1).decode(errors='ignore')
        if key == '\x1b':
            while select.select([self.fd], [], [], 0.01)[0]:   # dizinin geri kalanını topla
                key += os.read(self.fd, 1).decode(errors='ignore')
                if key[-1].isalpha() or key[-1] == '~':
                    break
        return key

    def restore(self):
        termios.tcsetattr(self.fd, termios.TCSADRAIN, self.saved)


class DerinbotTeleop(Node):
    def __init__(self):
        super().__init__('derinbot_teleop')
        self.speed = float(self.declare_parameter('speed', 0.25).value)      # m/s
        self.turn = float(self.declare_parameter('turn', 0.6).value)         # rad/s
        self.max_speed = float(self.declare_parameter('max_speed', 0.6).value)
        self.max_turn = float(self.declare_parameter('max_turn', 1.5).value)
        self.frame_id = str(self.declare_parameter('frame_id', 'base_footprint').value)
        self.rate = float(self.declare_parameter('rate', 10.0).value)        # Hz
        self.pub = self.create_publisher(TwistStamped, 'cmd_vel', 10)
        self.move = (0, 0)

    def publish(self):
        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = self.frame_id
        msg.twist.linear.x = self.move[0] * self.speed
        msg.twist.angular.z = self.move[1] * self.turn
        self.pub.publish(msg)

    def status(self):
        v = self.move[0] * self.speed
        w = self.move[1] * self.turn
        return f'\rhız {self.speed:.2f} m/s  dönüş {self.turn:.2f} rad/s  |  komut: v={v:+.2f}  w={w:+.2f}      '

    def apply_command(self, cmd):
        if cmd in MOVES:
            self.move = MOVES[cmd]
        elif cmd == 'faster':
            self.speed = min(self.max_speed, self.speed * 1.2)
            self.turn = min(self.max_turn, self.turn * 1.2)
        elif cmd == 'slower':
            self.speed = max(0.05, self.speed / 1.2)
            self.turn = max(0.1, self.turn / 1.2)


def main():
    rclpy.init()
    node = DerinbotTeleop()
    reader = KeyReader()
    try:
        sys.stdout.write(HELP.replace('\n', '\r\n') + '\r\n')
        sys.stdout.write(node.status())
        sys.stdout.flush()
        while rclpy.ok():
            key = reader.read(1.0 / node.rate)
            if key is not None:
                cmd = KEYS.get(key)
                if cmd == 'quit':
                    break
                if cmd:
                    node.apply_command(cmd)
                    sys.stdout.write(node.status())
                    sys.stdout.flush()
            node.publish()
            rclpy.spin_once(node, timeout_sec=0)
    finally:
        node.move = (0, 0)
        node.publish()               # çıkarken robotu durdur
        reader.restore()
        sys.stdout.write('\r\n')
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
