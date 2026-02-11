# core/hardware.py
import rospy
from std_msgs.msg import Int32
import serial
import threading
import re
import config
import rospy
from sensor_msgs.msg import Range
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
            self.x_pub.publish(x)
            self.y_pub.publish(y)

    def _seri_port_oku(self):
        """Arka planda sürekli Arduino dinler"""
        try:
            ser = serial.Serial(config.SERI_PORT, config.BAUD_RATE, timeout=1)
            print(f"Seri Port Bağlandı: {config.SERI_PORT}")
            while self.seri_thread_calisiyor:
                if ser.in_waiting > 0:
                    raw = ser.readline().decode('utf-8', errors='ignore').strip()
                    if raw:
                        sayilar = re.findall(r'\d+', raw)
                        if len(sayilar) >= 1:
                            ham_x = int(sayilar[0])
                            ham_y = int(sayilar[1]) if len(sayilar) > 1 else 50
                            # Joystick mapping
                            self.joy_x = int((ham_x - 50) / 10)
                            self.joy_y = int((ham_y - 50) / 10)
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