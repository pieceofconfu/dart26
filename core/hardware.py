# core/hardware.py
import rospy
from std_msgs.msg import Int32
import serial
import threading
import re
import config
import rospy
from sensor_msgs.msg import Range
import time
class DonanimYoneticisi:
    def __init__(self):
        # ROS Başlatma
        try:
            rospy.init_node(config.ROS_NODE_NAME, anonymous=True)
            self.x_pub = rospy.Publisher('x_pos_topic', Int32, queue_size=1)
            self.y_pub = rospy.Publisher('y_pos_topic', Int32, queue_size=1)
            # self.msg = rospy.wait_for_message('/tfmini_ros_node/TFmini', Range, timeout=1.0)
            self.ros_aktif = True
        except Exception as e:
            print(f"ROS Hatası (Sanal ortamda mısın?): {e}")
            self.ros_aktif = False

        # Joystick Verileri
        self.joy_x = 0
        self.joy_y = 0
        
        # Seri Port Thread
        self.seri_thread_calisiyor = True
        self.thread = threading.Thread(target=self._seri_port_oku)
        self.thread.daemon = True
        self.thread.start()

    def veri_gonder(self, x, y):
        """Hesaplanan veriyi ROS üzerinden basar"""
        if self.ros_aktif and not rospy.is_shutdown():
            try:
                # ROS Int32 sadece tam sayı kabul eder, float veriyi int'e çeviriyoruz
                self.x_pub.publish(int(x))
                self.y_pub.publish(int(y))
            except Exception as e:
                print(f"Veri Gönderme Hatası: {e}")

    # def _seri_port_oku(self):
    #     """Arka planda sürekli Arduino dinler"""
    #     try:
    #         ser = serial.Serial(config.SERI_PORT, config.BAUD_RATE, timeout=1)
    #         print(f"Seri Port Bağlandı: {config.SERI_PORT}")
    #         while self.seri_thread_calisiyor:
    #             if ser.in_waiting > 0:
    #                 raw = ser.readline().decode('utf-8', errors='ignore').strip()
    #                 if raw:
    #                     sayilar = re.findall(r'\d+', raw)
    #                     if len(sayilar) >= 1:
    #                         ham_x = int(sayilar[0])
    #                         ham_y = int(sayilar[1]) if len(sayilar) > 1 else 50
    #                         # Joystick mapping
    #                         self.joy_x = int((ham_x - 50) / 10)
    #                         self.joy_y = int((ham_y - 50) / 10)
    #     except Exception as e:
    #         print(f"Seri Port Bağlantı Hatası: {e}")
    
    
    def _seri_port_oku(self):
        """Hassas Lineer Takip Modu - Y Ekseni Yavaşlatılmış"""
        try:
            # En düşük gecikme için timeout 0.001
            ser = serial.Serial(config.SERI_PORT, config.BAUD_RATE, timeout=0.001)
            print(f"Seri Port Bağlandı: {config.SERI_PORT}")
            
            # --- AYARLANABİLİR PARAMETRELER ---
            DEADZONE = 2          # Titremeyi engelleyen hafif eşik
            MAX_HIZ_X = 15.0      # Yatay eksen maksimum hız
            MAX_HIZ_Y = 8.0       # Düşey eksen maksimum hız (Yavaşlatıldı)
            MERKEZ = 50           # Arduino'dan gelen orta nokta
            
            while self.seri_thread_calisiyor:
                if ser.in_waiting > 0:
                    raw = ser.readline().decode('utf-8', errors='ignore').strip()
                    sayilar = re.findall(r'\d+', raw)
                    
                    if len(sayilar) >= 2:
                        ham_x = int(sayilar[0])
                        ham_y = int(sayilar[1])

                        # 1. Ofset Hesapla
                        off_x = ham_x - MERKEZ
                        off_y = ham_y - MERKEZ

                        # 2. Deadzone Uygula (Eksiklerin içinde kalıyorsa 0 yap)
                        if abs(off_x) < DEADZONE: off_x = 0
                        if abs(off_y) < DEADZONE: off_y = 0

                        # 3. Lineer Oranlama (Normalizasyon)
                        # (Değer / 50) çarpı ilgili eksenin maksimum hızı
                        # off_x veya off_y en fazla 50 olabilir (50/50 = 1)
                        
                        self.joy_x = (off_x / 50.0) * MAX_HIZ_X
                        self.joy_y = (off_y / 50.0) * MAX_HIZ_Y
                        
        except Exception as e:
            print(f"Seri Port Bağlantı Hatası: {e}")
            
    # def lidar_distance(self):
    #     # rospy.init_node('range_listener', anonymous=True)

    #     previous_distance = None
    #     rate = rospy.Rate(1000)  # 10 Hz = 0.1 saniyede bir

    #     while not rospy.is_shutdown():
    #         try:
    #             current_distance = self.msg.range
    #             # print(current_distance)
    #             return current_distance
    #         except rospy.ROSException:
    #             rospy.logwarn("Veri alınamadı (timeout).")
                

        
        
    def kapat(self):
        self.seri_thread_calisiyor = False