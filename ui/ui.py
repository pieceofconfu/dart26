from PySide6.QtWidgets import (QWidget, QLabel, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QFrame, QMessageBox)
from PySide6.QtGui import QPixmap, QImage, QIcon
from PySide6.QtCore import Qt, Slot

# Kendi modüllerimiz
import config
from core.camera_thread import VideoThread
from core.vision import GoruntuIsleyici
from core.hardware import DonanimYoneticisi
from PySide6.QtGui import QPainter, QBrush, QPainterPath

class AnaPencere(QWidget):
    def __init__(self):
        super().__init__()
        # --- MODÜLLER ---
        self.vision = GoruntuIsleyici()
        self.hardware = DonanimYoneticisi()
        self.sistem_aktif = False
        self.takip_modu = False 
        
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
            QPushButton#Acil { background-color: #D65A31; }
        """)

        # --- DÜZEN (LAYOUT) ---
        ana_layout = QHBoxLayout(self)
        ana_layout.setContentsMargins(15, 15, 15, 15)
        ana_layout.setSpacing(15)

        # 1. SOL: Kamera ve Dinamik Veriler
        sol_widget = QWidget()
        sol_layout = QVBoxLayout(sol_widget)
        sol_layout.setContentsMargins(0, 0, 0, 0)

        # Dinamik Veri Satırı (Mesafe, X, Y, Hedef)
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

        # 2. SAĞ: Kontrol Paneli ve Logo
        sag_frame = QFrame()
        sag_frame.setObjectName("Panel")
        sag_frame.setFixedWidth(450) 
        sag_layout = QVBoxLayout(sag_frame)
        sag_layout.setContentsMargins(20, 30, 20, 30)
        
        # --- LOGO (Orijinal Yerine Geri Geldi) ---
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
        sol_layout.addSpacing(25)

        # Butonlar
        self.btn_baslat = QPushButton("SİSTEMİ BAŞLAT")
        self.btn_baslat.setMinimumHeight(65)
        self.btn_baslat.clicked.connect(self.sistem_tetikle)
        sag_layout.addWidget(self.btn_baslat)

        sag_layout.addSpacing(10)
        
        # Aşama Butonları
        self.btn_asama1 = QPushButton("AŞAMA 1: ARAMA")
        self.btn_asama2 = QPushButton("AŞAMA 2: KİLİTLENME")
        self.btn_asama3 = QPushButton("AŞAMA 3: İMHA")
        
        for btn in [self.btn_asama1, self.btn_asama2, self.btn_asama3]:
            btn.setMinimumHeight(65)
            sag_layout.addWidget(btn)

        self.btn_asama1.clicked.connect(lambda: self.asama_degistir(1))
        self.btn_asama2.clicked.connect(lambda: self.asama_degistir(2))
        self.btn_asama3.clicked.connect(lambda: self.asama_degistir(3))
        
        sag_layout.addStretch() 
        ana_layout.addWidget(sag_frame, 1)

        # --- THREAD BAŞLATMA ---
        self.thread = VideoThread(self.vision, cam_id=config.KAMERA_ID)
        self.thread.goruntu_sinyali.connect(self.goruntu_guncelle)
        self.thread.veri_sinyali.connect(self.veri_isleme)
        self.thread.start()
        
        # --- ÇIKIŞ BUTONU ---
        cikis_layout = QHBoxLayout()
        
        self.btn_cikis = QPushButton("UYGULAMADAN ÇIK")
        self.btn_cikis.setFixedWidth(200)
        self.btn_cikis.setMinimumHeight(120)
        
        # Stil (Senin mevcut tasarımına uygun modern kırmızı çerçeve)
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
        """)
        
        # Butonu yeni yazdığımız fonksiyona bağlıyoruz
        self.btn_cikis.clicked.connect(self.uygulamayi_kapat)
        
        cikis_layout.addWidget(self.btn_cikis)
        cikis_layout.addStretch()
        sol_layout.addSpacing(10)
        sol_layout.addLayout(cikis_layout)

    # --- ONAY VE KAPATMA ---
    def uygulamayi_kapat(self):
        # Onay Kutusu Oluştur
        onay = QMessageBox(self)
        onay.setWindowTitle("Sistem Kapatılıyor")
        onay.setText("Uygulamadan çıkmak istediğinize emin misiniz?")
        onay.setInformativeText("Sistem durdurulacak ve bağlantılar kesilecektir.")
        onay.setIcon(QMessageBox.Question)
        
        # Butonları Özelleştir
        evet_btn = onay.addButton("Evet, Kapat", QMessageBox.YesRole)
        hayir_btn = onay.addButton("Vazgeç", QMessageBox.NoRole)
        
        onay.exec() # Kutuyu göster
        
        # Eğer kullanıcı 'Evet'e bastıysa
        if onay.clickedButton() == evet_btn:
            self.close() # Bu, senin yazdığın closeEvent'i tetikleyerek thread'i de güvenle kapatır

    @Slot(int, int)
    def veri_isleme(self, x, y):
        """Thread'den gelen verileri UI ve Donanıma iletir"""
        self.lbl_x.setText(f"X: {x}")
        self.lbl_y.setText(f"Y: {y}")
        
        if x != 0 or y != 0:
            self.lbl_hedef.setText("HEDEF: KİLİTLENDİ")
            self.lbl_hedef.setStyleSheet("font-size: 22px; font-weight: bold; color: #D65A31;")
        else:
            self.lbl_hedef.setText("HEDEF: YOK")
            self.lbl_hedef.setStyleSheet("font-size: 22px; font-weight: bold; color: #00ADB5;")

        if self.takip_modu:
            self.hardware.veri_gonder(x, y)

    @Slot(QImage)
    def goruntu_guncelle(self, qt_img):
        pixmap = QPixmap.fromImage(qt_img)
        self.kamera_label.setPixmap(pixmap.scaled(
            self.kamera_label.width(), 
            self.kamera_label.height(), 
            Qt.KeepAspectRatio, 
            Qt.SmoothTransformation
        ))
        out_pixmap = QPixmap(pixmap.size())
        out_pixmap.fill(Qt.transparent) # Arka planı şeffaf yap
        painter = QPainter(out_pixmap)
        painter.setRenderHint(QPainter.Antialiasing) # Pürüzsüz kenarlar
        
        # Yuvarlak bir yol çiz
        path = QPainterPath()
        path.addRoundedRect(0, 0, pixmap.width(), pixmap.height(), 20, 20) # 20px yuvarlama
        
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()

        self.kamera_label.setPixmap(out_pixmap)

        

    def asama_degistir(self, asama_no):
        self.takip_modu = (asama_no == 2)
        durum_metni = {1: "ARAMA MODU", 2: "HEDEF TAKİBİ AKTİF", 3: "İMHA MODU"}
        self.lbl_durum.setText(f"DURUM: {durum_metni.get(asama_no)}")

    def sistem_tetikle(self):
        self.sistem_aktif = not self.sistem_aktif
        if self.sistem_aktif:
            self.btn_baslat.setText("SİSTEMİ DURDUR")
            self.btn_baslat.setStyleSheet("background-color: #D65A31;") 
            self.lbl_durum.setText("DURUM: OTONOM AKTİF")
        else:
            self.btn_baslat.setText("SİSTEMİ BAŞLAT")
            self.btn_baslat.setStyleSheet("") 
            self.lbl_durum.setText("DURUM: MANUEL MOD")

    def closeEvent(self, event):
        self.thread.stop()
        self.hardware.kapat()
        event.accept()