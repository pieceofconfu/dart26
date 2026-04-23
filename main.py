import sys
import rclpy
from PySide6.QtWidgets import QApplication
from ui.ui import AnaPencere
import threading
import os


if __name__ == "__main__":
    # 1. ROS 2 Başlat
    rclpy.init()
    
    app = QApplication(sys.argv)
    pencere = AnaPencere()
    
    # ROS 2'yi arka planda döndürmek için bir thread
    def ros_spin():
        rclpy.spin(pencere.donanim) # AnaPencere içindeki donanımı çevir
        
    ros_thread = threading.Thread(target=ros_spin, daemon=True)
    ros_thread.start()

    pencere.show()
    
    exit_code = app.exec()
    
    # Kapatırken temizlik
    rclpy.shutdown()
    sys.exit(exit_code) 