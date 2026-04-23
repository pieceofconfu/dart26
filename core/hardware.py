import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32
from sensor_msgs.msg import Range
import serial
import threading
import re
import config

class DonanimYoneticisi(Node): # Artik bir ROS 2 Node sınıfı
    def __init__(self):
        # ROS 2 Node Başlatma
        super().__init__(config.ROS_NODE_NAME)
        
        self.son_lidar_mesafesi = 0.0
        self.joy_x = 0
        self.joy_y = 0
        
        # Publisher tanımlamaları (QoS profili eklendi)
        self.x_pub = self.create_publisher(Int32, 'x_pos_topic', 10)
        self.y_pub = self.create_publisher(Int32, 'y_pos_topic', 10)
        self.shot_pub = self.create_publisher(Int32, '/shot_topic', 10)
        
        # Subscriber tanımlaması
        self.create_subscription(Range, '/tfmini_ros_node/TFmini', self._lidar_callback, 10)

        # Seri Port İşlemleri (Aynı kalabilir ama thread yönetimi önemli)
        self.seri_thread_calisiyor = True
        self.thread = threading.Thread(target=self._seri_port_oku)
        self.thread.daemon = True
        self.thread.start()

    def _lidar_callback(self, data):
        self.son_lidar_mesafesi = data.range

    def lidar_distance(self):
        return self.son_lidar_mesafesi

    def _seri_port_oku(self):
        try:
            ser = serial.Serial(config.SERI_PORT, config.BAUD_RATE, timeout=0.01)
            MERKEZ = 50
            
            while self.seri_thread_calisiyor:
                if ser.in_waiting > 0:
                    raw = ser.readline().decode('utf-8', errors='ignore').strip()
                    if not raw: continue

                    sayilar = re.findall(r'\d+', raw)
                    if len(sayilar) >= 2:
                        # Joystick hesaplamaların burada devam ediyor...
                        pass

                    if "Z:" in raw:
                        z_kısmi = raw.split("Z:")[-1].strip().lower()
                        shot_val = 1 if z_kısmi == "false" else 0
                        
                        msg = Int32()
                        msg.data = shot_val
                        self.shot_pub.publish(msg)
                        
        except Exception as e:
            self.get_logger().error(f"Seri Port Hatası: {e}")

    def veri_gonder(self, x, y):
        msg_x = Int32()
        msg_x.data = int(x)
        msg_y = Int32()
        msg_y.data = int(y)
        self.x_pub.publish(msg_x)
        self.y_pub.publish(msg_y)

    def kapat(self):
        self.seri_thread_calisiyor = False