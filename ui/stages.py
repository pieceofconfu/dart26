from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt
from core.camera_thread import VideoThread

class AsamaPaneli(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Layout (Düzen) Ayarları
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(5)
        self.layout.setContentsMargins(0, 0, 0, 0)

        # Başlık
        self.lbl_baslik = QLabel("GOREV ASAMALARI")
        self.lbl_baslik.setAlignment(Qt.AlignCenter)
        self.lbl_baslik.setStyleSheet("color: #B3B3B3; font-weight: bold; padding: 5px;")
        self.layout.addWidget(self.lbl_baslik)

        # Aşama Butonlarını Oluştur
        self.btn_asama1 = self._buton_olustur("ASAMA 1: BASLANGIC")
        self.btn_asama2 = self._buton_olustur("ASAMA 2: TAKIP")
        self.btn_asama3 = self._buton_olustur("ASAMA 3: IMHA")

        self.layout.addWidget(self.btn_asama1)
        self.layout.addWidget(self.btn_asama2)
        self.layout.addWidget(self.btn_asama3)
        
        self.layout.addStretch()
    
    def _buton_olustur(self, yazi):
        btn = QPushButton(text=yazi)
        # PySide6 Stil Tanımları (Kivy stiline benzer açık renk)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #E6E6E6; 
                color: #333333;
                border-radius: 5px;
                padding: 8px;
                border: none;
            }
            QPushButton:hover {
                background-color: #D0D0D0;
            }
        """)
        btn.clicked.connect(lambda: self.asama_tiklandi(yazi))
        return btn

    def asama_tiklandi(self, text):
        print(f"{text} Seçildi.")
        if "ASAMA 2" in text:
            self.stage_2()
            self.btn_asama2.setText("TAKIP AKTIF...")
            self.btn_asama2.setStyleSheet("background-color: #4CAF50; color: white; padding: 8px;")
            
    def stage_2():
        pass
        
