from PySide6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QFrame, QMessageBox)
from PySide6.QtGui import QPixmap, QImage, QIcon, QPainter, QPainterPath
from PySide6.QtCore import Qt, Slot

# Kendi modüllerimiz
import config
from core.camera_thread import VideoThread
from core.vision import GoruntuIsleyici
from core.hardware import DonanimYoneticisi
import sys
import os
# stages.py'nin bulunduğu ana dizini yol listesine ekle
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui.stages import AsamaPaneli
class AnaPencere(QWidget):
    def __init__(self):
        super().__init__()
        # --- MODÜLLER ---
        self.vision = GoruntuIsleyici()
        self.hardware = DonanimYoneticisi()
        self.donanim = DonanimYoneticisi()
        self.manuel_aktif = False
        self.takip_modu = False 
        self.bekleme_modu = True
        
        self.setWindowTitle("DART 2026 | GÖREV KONTROL MERKEZİ")
        self.setWindowIcon(QIcon(config.LOGO_YOLU))
        self.setWindowState(Qt.WindowMaximized)
        
        # --- STİL ---
        self.setStyleSheet("""
            QWidget { background-color: #121212; color: #E0E0E0; font-family: 'Segoe UI'; }
            QLabel#Baslik { font-size: 20px; font-weight: bold; color: #00ADB5; }
            QLabel#Kamera { border: 2px solid #393E46; border-radius: 10px; background-color: #000; }
            QFrame#Panel { background-color: #222831; border-radius: 15px; }
            QPushButton { 
                background-color: #393E46; color: white; border-radius: 8px; 
                padding: 10px; font-weight: bold; font-size: 14px;
            }
            QPushButton:hover { background-color: #00ADB5; color: black; }
        """)

        ana_layout = QHBoxLayout(self)
        ana_layout.setContentsMargins(15, 15, 15, 15)
        ana_layout.setSpacing(15)

        # 1. SOL: Kamera ve Dinamik Veriler
        sol_widget = QWidget()
        sol_layout = QVBoxLayout(sol_widget)
        
        bilgi_layout = QHBoxLayout()
        self.lbl_mesafe = QLabel("MESAFE: 0m")
        self.lbl_x = QLabel("X: 0")
        self.lbl_y = QLabel("Y: 0")
        self.lbl_hedef = QLabel("HEDEF: YOK")
        
        bilgi_stili = "font-size: 22px; font-weight: bold; color: #00ADB5; margin-right: 20px;"
        for lbl in [self.lbl_mesafe, self.lbl_x, self.lbl_y, self.lbl_hedef]:
            lbl.setStyleSheet(bilgi_stili)
            bilgi_layout.addWidget(lbl)
        
        bilgi_layout.addStretch()
        sol_layout.addLayout(bilgi_layout)
        sol_layout.addSpacing(25)

        self.kamera_label = QLabel("Kamera ve Sistem Başlatılıyor...")
        self.kamera_label.setObjectName("Kamera")
        self.kamera_label.setAlignment(Qt.AlignCenter)
        self.kamera_label.setFixedSize(1280, 720)
        sol_layout.addWidget(self.kamera_label)
        ana_layout.addWidget(sol_widget, 0, Qt.AlignVCenter | Qt.AlignLeft)

        # 2. SAĞ: Kontrol Paneli
        sag_frame = QFrame()
        sag_frame.setObjectName("Panel")
        sag_frame.setFixedWidth(450) 
        sag_layout = QVBoxLayout(sag_frame)
        sag_layout.setContentsMargins(20, 30, 20, 30)
        
        lbl_logo = QLabel()
        lbl_logo.setAlignment(Qt.AlignCenter)
        pix_logo = QPixmap(config.LOGO_YOLU)
        if not pix_logo.isNull():
            lbl_logo.setPixmap(pix_logo.scaled(250, 250, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        sag_layout.addWidget(lbl_logo)
        
        lbl_baslik = QLabel("KONTROL PANELİ")
        lbl_baslik.setObjectName("Baslik")
        lbl_baslik.setAlignment(Qt.AlignCenter)
        sag_layout.addWidget(lbl_baslik)
        
        sag_layout.addSpacing(20)

        self.lbl_durum = QLabel("DURUM: BEKLEMEDE")
        self.lbl_durum.setStyleSheet("font-size: 16px; color: #FFD369;")
        sag_layout.addWidget(self.lbl_durum)

        sag_layout.addSpacing(30)

        # Manuel Başlat Butonu
        self.btn_baslat = QPushButton("MANUEL BAŞLAT")
        self.btn_baslat.setMinimumHeight(65)
        self.btn_baslat.clicked.connect(self.sistem_tetikle)
        sag_layout.addWidget(self.btn_baslat)

        sag_layout.addSpacing(10)
        
        # --- STAGES.PY'DEN GELEN AŞAMA PANELİ ---
        self.asama_paneli = AsamaPaneli(self) # Kendisini parent olarak veriyoruz
        sag_layout.addWidget(self.asama_paneli)
        
        sag_layout.addStretch() 
        ana_layout.addWidget(sag_frame, 1)

        # Thread Başlatma
        self.thread = VideoThread(self.vision, cam_id=config.KAMERA_ID)
        self.thread.goruntu_sinyali.connect(self.goruntu_guncelle)
        self.thread.veri_sinyali.connect(self.veri_isleme)
        self.thread.start()
        
        # Çıkış Butonu
        self.btn_cikis = QPushButton("UYGULAMADAN ÇIK")
        self.btn_cikis.setFixedWidth(200)
        self.btn_cikis.setMinimumHeight(80)
        self.btn_cikis.setStyleSheet("""
            QPushButton {
                background-color: #121212;
                color: #D65A31; 
                border: 2px solid #393E46;
                border-radius: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #D65A31;  
                color: white;              
                border: 2px solid #D65A31; 
            }
            QPushButton:pressed {
                background-color: #b04a29;  
            }
        """)
        self.btn_cikis.clicked.connect(self.uygulamayi_kapat)
        sol_layout.addSpacing(10)
        sol_layout.addWidget(self.btn_cikis)

    def uygulamayi_kapat(self):
        onay = QMessageBox(self)
        onay.setWindowTitle("Sistem Kapatılıyor")
        onay.setText("Uygulamadan çıkmak istediğinize emin misiniz?")
        onay.setIcon(QMessageBox.Question)
        evet_btn = onay.addButton("Evet, Kapat", QMessageBox.YesRole)
        onay.addButton("Vazgeç", QMessageBox.NoRole)
        onay.exec()
        if onay.clickedButton() == evet_btn:
            self.close()

    @Slot(int, int)
    def veri_isleme(self, x, y):
        self.lbl_x.setText(f"X: {x}")
        self.lbl_y.setText(f"Y: {y}")
        
        if x != 0 or y != 0:
            self.lbl_hedef.setText("HEDEF: KİLİTLENDİ")
            self.lbl_hedef.setStyleSheet("font-size: 22px; font-weight: bold; color: #D65A31;")
        else:
            self.lbl_hedef.setText("HEDEF: YOK")
            self.lbl_hedef.setStyleSheet("font-size: 22px; font-weight: bold; color: #00ADB5;")

        if self.takip_modu:
            self.hardware.veri_gonder(x * -1, y)
        elif self.manuel_aktif:
            self.hardware.veri_gonder(self.hardware.joy_x, self.hardware.joy_y * -1)
        elif self.bekleme_modu:
            self.hardware.veri_gonder(0,0)

    @Slot(QImage)
    def goruntu_guncelle(self, qt_img):
        pixmap = QPixmap.fromImage(qt_img)
        out_pixmap = QPixmap(pixmap.size())
        out_pixmap.fill(Qt.transparent)
        painter = QPainter(out_pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, pixmap.width(), pixmap.height(), 20, 20)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        self.kamera_label.setPixmap(out_pixmap.scaled(self.kamera_label.width(), self.kamera_label.height(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def asama_degistir(self, asama_no):
        self.takip_modu = (asama_no == 2)
        self.bekleme_modu = (asama_no == 4)
        durum_metni = {1: "ARAMA MODU", 2: "HEDEF TAKİBİ AKTİF", 3: "İMHA MODU", 4:"BEKLEMEDE"}
        self.lbl_durum.setText(f"DURUM: {durum_metni.get(asama_no)}")
        
        # Eğer manuel moddaysak ve bir aşamaya basıldıysa manueli kapatıyoruz
        if self.manuel_aktif:
            self.sistem_tetikle()

    def sistem_tetikle(self):
        self.manuel_aktif = not self.manuel_aktif
        if self.manuel_aktif:
            self.btn_baslat.setText("MANUEL DURDUR")
            self.btn_baslat.setStyleSheet("background-color: #D65A31;") 
            self.lbl_durum.setText("DURUM: MANUEL AKTİF")
            # Manuel aktifse aşama butonlarını gri yap (Sıfırla)
            self.asama_paneli.stilleri_sifirla()
            self.takip_modu = False
        else:
            self.btn_baslat.setText("MANUEL BAŞLAT")
            self.btn_baslat.setStyleSheet("") 
            self.bekleme_modu = True
            self.lbl_durum.setText("DURUM: BEKLEMEDE")


    def closeEvent(self, event):
        self.thread.stop()
        self.hardware.kapat()
        event.accept()