# core/vision.py
import cv2
from ultralytics import YOLO
import config

class GoruntuIsleyici:
    def __init__(self):
        print(f"YOLO Modeli Yükleniyor: {config.MODEL_YOLU}")
        self.model = YOLO(config.MODEL_YOLU)
        
    def hedef_tespit(self, frame, cam_w, cam_h):
        """
        Frame alır, (out_x, out_y) ve çizim yapılmış frame döndürür.
        """
        out_x, out_y = 0, 0
        
        # YOLO Tahmini (Stream=True daha hızlıdır)
        results = self.model(frame, verbose=False, stream=True)
        
        for r in results:
            if r.boxes:
                # En yüksek güvenilirlikli kutuyu al
                box = r.boxes[0]
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                
                # Merkez hesapla
                bx, by = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                
                # Merkeze olan uzaklık (Piksel cinsinden)
                dx = bx - (cam_w / 2.0)
                dy = (cam_h / 2.0) - by
                
                # Açısal dönüşüm (Step motor adımı)
                out_x = int(round(dx * (config.YATAY_FOV_DERECE / cam_w) * config.ADIM_BOLU_DERECE))
                out_y = int(round(dy * (config.DIKEY_FOV_DERECE / cam_h) * config.ADIM_BOLU_DERECE))
                
                # Ekrana çiz
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # İlk bulunanı alıp döngüden çıkıyoruz (Tek hedef takibi)
                break
        
        # Sabit Nişangah (Crosshair) - Ekranın Tam Ortasına
        cx = int(cam_w / 2)
        cy = int(cam_h / 2)
        cv2.line(frame, (cx - 20, cy), (cx + 20, cy), (0, 0, 255), 2) # Yatay
        cv2.line(frame, (cx, cy - 20), (cx, cy + 20), (0, 0, 255), 2) # Dikey
        cv2.circle(frame, (cx, cy), 15, (0, 0, 255), 2) # Daire

        return frame, out_x, out_y