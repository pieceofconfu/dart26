import cv2
from PySide6.QtCore import QThread, Signal, Qt
from PySide6.QtGui import QImage
import numpy as np

class VideoThread(QThread):
    # Arayüze "Resim Hazır" sinyali (İçinde QImage taşır)
    goruntu_sinyali = Signal(QImage)
    veri_sinyali = Signal(int, int) # X ve Y koordinatlarını taşıyan sinyal

    def __init__(self, vision_module, cam_id=0):
        super().__init__()
        self.vision = vision_module # Vision modülünü içeri alıyoruz
        self.cam_id = cam_id
        self._aktif = True

    def run(self):
        # Kamerayı başlat
        cap = cv2.VideoCapture(self.cam_id)
        # 16:9 Çözünürlük Ayarı (1280x720)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        # Kamera genişlik/yükseklik bilgisini al (Vision için lazım olabilir)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        while self._aktif:
            ret, frame = cap.read()
            if ret:
                # 1. Aynalama (Selfie modu gibi ters olmaması için)
                frame = cv2.flip(frame, 1)
                
                # 2. Görüntü İşleme / Hedef Tespiti (Ağır işlem burada yapılır)
                # frame, x, y döner. Arayüz x ve y'yi vision nesnesinden okuyabilir.
                frame, out_x, out_y = self.vision.hedef_tespit(frame, w, h)
                self.veri_sinyali.emit(out_x, out_y)

                # 3. OpenCV (BGR) -> Qt (RGB) Renk Dönüşümü
                rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_image.shape
                bytes_per_line = ch * w
                
                qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
                
                # 4. Sinyali Arayüze Fırlat
                self.goruntu_sinyali.emit(qt_image)
        
        cap.release()

    def stop(self):
        self._aktif = False
        self.wait()