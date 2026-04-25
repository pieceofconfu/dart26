# import cv2
# import numpy as np
# from ultralytics import YOLO
# import math

# # --- AYARLAR ---
# PIXEL_1M = 145  # 1 metrede ölçülen piksel boyutu (Kalibre etmeyi unutma)
# FRAME_WIDTH = 1280
# FRAME_HEIGHT = 720
# CENTER_X = FRAME_WIDTH // 2

# model = YOLO(r'C:\Users\erimo\OneDrive\Desktop\best.pt')
# cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)
# cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
# cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

# while True:
#     ret, frame = cap.read()
#     if not ret: break

#     results = model(frame, conf=0.5, verbose=False)
    
#     for r in results:
#         for box in r.boxes:
#             if model.names[int(box.cls[0])] == 'Dusman':
#                 x1, y1, x2, y2 = map(int, box.xyxy[0])
                
#                 # 1. Temel Mesafe Hesabı (Piksel Boyutuna Göre)
#                 w, h = (x2 - x1), (y2 - y1)
#                 current_size_pixel = (w + h) / 2
                
#                 # Düz mesafe (Sanki balon hep merkezdeymiş gibi)
#                 d_flat = PIXEL_1M / current_size_pixel 

#                 # 2. FOV ve Kenar Düzeltmesi (Matematiksel Ek)
#                 # Balonun merkezinin ekranın merkezinden kaç piksel saptığını bul
#                 obj_center_x = (x1 + x2) / 2
#                 offset_x = abs(obj_center_x - CENTER_X)

#                 # "Focal Length" (Odak Uzaklığı) tahmini 
#                 # 720p ve standart 60-70 derece FOV için yaklaşık sabit
#                 focal_length_px = 900 

#                 # Hipotenüs etkisini hesapla (Açısal düzeltme çarpanı)
#                 # Nesne kenara gittikçe bu çarpan 1.0'dan 1.15'e doğru artar
#                 correction_factor = math.sqrt(1 + (offset_x / focal_length_px)**2)
                
#                 # Gerçek Mesafe = Görünen Mesafe * Düzeltme Çarpanı
#                 real_distance = d_flat * correction_factor

#                 # --- GÖRSELLEŞTİRME ---
#                 cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                
#                 # Bilgileri Yazdır
#                 text = f"Mesafe: {real_distance:.2f}m"
#                 offset_text = f"Sapma: {int(offset_x)}px"
                
#                 cv2.putText(frame, text, (x1, y1 - 10), 1, 1.2, (255, 255, 255), 2)
#                 cv2.putText(frame, offset_text, (x1, y2 + 20), 1, 1.0, (200, 200, 200), 1)

#     cv2.imshow("DART 2026 - FOV Düzeltmeli Takip", frame)
#     if cv2.waitKey(1) & 0xFF == ord('q'): break

# cap.release()
# cv2.destroyAllWindows()


import cv2
import torch
import math
from ultralytics import YOLO

# --- KONFİGÜRASYON ---
MODEL_PATH = "best.pt"
CAM_ID = 0  # İstediğin ID
FOV = 72    # Kameranın FOV değeri
REAL_WIDTH_CM = 22.0  # Balonun uzun çapı
WIDTH, HEIGHT = 640, 480 # FPS için 640p ideal

class DistanceEstimator:
    def __init__(self, fov_deg, image_width, real_width_cm):
        self.real_width_cm = real_width_cm
        fov_rad = math.radians(fov_deg)
        # Odak uzaklığı (pixel cinsinden)
        self.f_pixel = (image_width / 2) / math.tan(fov_rad / 2)
        
    def calculate(self, w_px, h_px):
        if w_px > 0:
            distance = (self.real_width_cm * self.f_pixel) / w_px
            return distance
        return 0

def run_vision():
    # 1. Model Yükleme (CUDA 13.0 ve RTX 5050 gücüyle)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = YOLO(MODEL_PATH).to(device)
    estimator = DistanceEstimator(FOV, WIDTH, REAL_WIDTH_CM)

    # 2. Kamera Ayarları (Darboğazı engellemek için MJPG)
    cap = cv2.VideoCapture(CAM_ID)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

    if not cap.isOpened():
        print(f"HATA: Kamera (ID:{CAM_ID}) açılamadı! ID'yi kontrol et.")
        return

    print(f"Sistem Hazır! Cihaz: {device} | Kamera: {CAM_ID} | FPS Optimizasyonu: Aktif")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # 3. YOLO Tahmini (half=True ile Blackwell çekirdeklerini kullanıyoruz)
        results = model.predict(frame, conf=0.5, verbose=False, device=device, half=True)

        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Koordinatlar
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                w_px = x2 - x1
                h_px = y2 - y1

                # Mesafe Hesabı
                dist = estimator.calculate(w_px, h_px)

                # Loglama (Geri bildirim için)
                print(f"LOG -> Genislik: {int(w_px)}px | Yukseklik: {int(h_px)}px | Mesafe: {dist:.2f} cm")

                # Görselleştirme
                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (255, 0, 0), 2)
                cv2.putText(frame, f"{dist:.1f} cm", (int(x1), int(y1) - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.imshow("RTX 5050 - Balon Mesafe Takibi", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_vision()