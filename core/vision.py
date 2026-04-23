import cv2
from ultralytics import YOLO
import config


class GoruntuIsleyici:
    def __init__(self):
        self.model = YOLO(config.MODEL_YOLU)
        
    def hedef_tespit(self, frame, cam_w, cam_h):
        out_x, out_y = 0, 0
        results = self.model(frame, verbose=False, stream=True, half =True)
        
        tespitler = []
        cx_ekran, cy_ekran = cam_w / 2.0, cam_h / 2.0

        for r in results:
            for box in r.boxes:
                # Koordinatları al
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                bx, by = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                
                # Merkeze olan Öklid mesafesini hesapla (Sort kriteri)
                mesafe = ((bx - cx_ekran)**2 + (by - cy_ekran)**2)**0.5
                
                tespitler.append({
                    "coords": (x1, y1, x2, y2),
                    "center": (bx, by),
                    "dist": mesafe
                })

        # SORT İŞLEMİ: Mesafeye göre küçükten büyüğe sırala
        if tespitler:
            tespitler.sort(key=lambda x: x["dist"])
            hedef = tespitler[0] # En yakın olanı al
            
            x1, y1, x2, y2 = hedef["coords"]
            bx, by = hedef["center"]

            # Açısal hesaplamalar
            dx = bx - cx_ekran
            dy = cy_ekran - by
            out_x = int(round(dx * (config.YATAY_FOV_DERECE / cam_w) * config.ADIM_BOLU_DERECE))
            out_y = int(round(dy * (config.DIKEY_FOV_DERECE / cam_h) * config.ADIM_BOLU_DERECE))
            
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, "KILITLENDI", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

        # Nişangah çizimi (Aynı kalıyor)
        self._nisangah_ciz(frame, int(cx_ekran), int(cy_ekran))
        return frame, out_x, out_y

    def _nisangah_ciz(self, frame, cx, cy):
        color = (255, 0, 0)  # Beyaz (istersen değiştirebilirsin)
        thickness = 2
        gap = 4       # Merkezde boşluk
        length = 12    # Çizgi uzunluğu

        # Yatay çizgiler (merkezde boşluk var)
        cv2.line(frame, (cx - length, cy), (cx - gap, cy), color, thickness)
        cv2.line(frame, (cx + gap, cy), (cx + length, cy), color, thickness)

        # Dikey çizgiler (merkezde boşluk var)
        cv2.line(frame, (cx, cy - length), (cx, cy - gap), color, thickness)
        cv2.line(frame, (cx, cy + gap), (cx, cy + length), color, thickness)
