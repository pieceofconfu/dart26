# config.py
import os

# Dosya Yolları
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_YOLU = '/home/erim/Desktop/dart26-dart-ads/best.pt' 
LOGO_YOLU = '/home/erim/Desktop/dart26-dart-ads/logo.png'

# Serial Port & ROS
SERI_PORT = '/dev/ttyACM1'
BAUD_RATE = 9600
ROS_NODE_NAME = 'yolov8_kivy_hybrid'

# Kamera & Matematik
KAMERA_ID = 2
ADIM_BOLU_DERECE = 1600.0 / 360.0
YATAY_FOV_DERECE = 25.0
DIKEY_FOV_DERECE = 8.0

# UI Renkleri
RENK_YESIL = (0.17, 0.8, 0.44, 1)
RENK_KIRMIZI = (0.9, 0.3, 0.2, 1)
RENK_MAVI = (0.2, 0.6, 1, 1)
RENK_TURUNCU = (1, 0.5, 0, 1)

#github_api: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