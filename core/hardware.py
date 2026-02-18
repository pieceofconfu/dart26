import rospy
from std_msgs.msg import Int32
import serial
import threading
import re
import config
from sensor_msgs.msg import Range

class DonanimYoneticisi:
    def __init__(self):
        self.son_lidar_mesafesi = 0.0
        
        # ROS Başlatma
        try:
            rospy.init_node(config.ROS_NODE_NAME, anonymous=True)
            self.x_pub = rospy.Publisher('x_pos_topic', Int32, queue_size=1)
            self.y_pub = rospy.Publisher('y_pos_topic', Int32, queue_size=1)
            
            # --- YENİ: Shot (Ateşleme) Topic ---
            self.shot_pub = rospy.Publisher('/shot_topic', Int32, queue_size=1)
            
            rospy.Subscriber('/tfmini_ros_node/TFmini', Range, self._lidar_callback)
            self.ros_aktif = True
        except Exception as e:
            print(f"ROS Hatası: {e}")
            self.ros_aktif = False

        self.joy_x = 0
        self.joy_y = 0
        self.seri_thread_calisiyor = True
        self.thread = threading.Thread(target=self._seri_port_oku)
        self.thread.daemon = True
        self.thread.start()

    def _lidar_callback(self, data):
        self.son_lidar_mesafesi = data.range

    def lidar_distance(self):
        """Arayüzün beklememesi için direkt son okunan değeri döner"""
        return self.son_lidar_mesafesi

    def _seri_port_oku(self):
        """X, Y koordinatları ve Z (True/False) Shot durumu okuma"""
        try:
            # Seri portu başlat
            ser = serial.Serial(config.SERI_PORT, config.BAUD_RATE, timeout=0.01)
            print(f"Seri Port Bağlandı: {config.SERI_PORT}")
            
            DEADZONE = 2
            MAX_HIZ_X = 15.0
            MAX_HIZ_Y = 8.0
            MERKEZ = 50
            
            while self.seri_thread_calisiyor:
                if ser.in_waiting > 0:
                    raw = ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    if not raw: continue

                    # 1. Koordinatları Çek (X ve Y sayılarını bulur)
                    sayilar = re.findall(r'\d+', raw)
                    
                    if len(sayilar) >= 2:
                        ham_x = int(sayilar[0])
                        ham_y = int(sayilar[1])

                        # Joystick Hesaplamaları
                        off_x = ham_x - MERKEZ
                        off_y = ham_y - MERKEZ

                        if abs(off_x) < DEADZONE: off_x = 0
                        if abs(off_y) < DEADZONE: off_y = 0

                        self.joy_x = (off_x / 50.0) * MAX_HIZ_X
                        self.joy_y = (off_y / 50.0) * MAX_HIZ_Y

                    # 2. Z Durumunu (True/False) Çek ve Tersine Çevir
                    # Gelen veri formatı: "X: 49 Y: 47 Z: true"
                    if "Z:" in raw:
                        z_kısmi = raw.split("Z:")[-1].strip().lower()
                        
                        # İstenen Mantık: 
                        # false -> 1 (Ateş et)
                        # true  -> 0 (Dur)
                        shot_val = 1 if z_kısmi == "false" else 0
                        
                        if self.ros_aktif:
                            self.shot_pub.publish(shot_val)
                        
        except Exception as e:
            print(f"Seri Port Bağlantı Hatası: {e}")

    def veri_gonder(self, x, y):
        if self.ros_aktif and not rospy.is_shutdown():
            self.x_pub.publish(int(x))
            self.y_pub.publish(int(y))

    def kapat(self):
        self.seri_thread_calisiyor = False