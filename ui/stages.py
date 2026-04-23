from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt

class AsamaPaneli(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ana_pencere = parent # ui.py'deki AnaPencere'ye erişmek için
        
        # Layout (Düzen) Ayarları
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(5)
        self.layout.setContentsMargins(0, 0, 0, 0)

        # Başlık
        self.lbl_baslik = QLabel("GOREV ASAMALARI")
        self.lbl_baslik.setAlignment(Qt.AlignCenter)
        self.lbl_baslik.setStyleSheet("font-weight: bold; padding: 5px;")
        self.layout.addWidget(self.lbl_baslik)

        # Aşama Butonlarını Oluştur
        self.btn_asama1 = QPushButton("ASAMA 1: BASLANGIC")
        self.btn_asama2 = QPushButton("ASAMA 2: TAKIP")
        self.btn_asama3 = QPushButton("ASAMA 3: IMHA")
        self.btn_asama4 = QPushButton("BEKLEME MODU")

        # Butonları Listeye ekle ve ilk stillerini ver
        for btn in [self.btn_asama1, self.btn_asama2, self.btn_asama3, self.btn_asama4]:
            btn.setMinimumHeight(65)
            btn.setStyleSheet("border-radius: 5px;")
            self.layout.addWidget(btn)

        # Tıklama bağlantıları
        self.btn_asama1.clicked.connect(self.asama1_tiklandi)
        self.btn_asama2.clicked.connect(self.asama2_tiklandi)
        self.btn_asama3.clicked.connect(self.asama3_tiklandi)
        self.btn_asama4.clicked.connect(self.asama4_tiklandi)
        
        self.layout.addStretch()

    def stilleri_sifirla(self):
        """Tüm butonları eski gri haline döndürür"""
        self.btn_asama1.setStyleSheet("border-radius: 5px;")
        self.btn_asama2.setStyleSheet("border-radius: 5px;")
        self.btn_asama3.setStyleSheet("border-radius: 5px;")
        self.btn_asama4.setStyleSheet("border-radius: 5px;")     
        self.btn_asama1.setText("ASAMA 1: BASLANGIC")
        self.btn_asama2.setText("ASAMA 2: TAKIP")
        self.btn_asama3.setText("ASAMA 3: IMHA")
        self.btn_asama4.setText("BEKLEME MODU")


    def asama1_tiklandi(self):
        self.stilleri_sifirla()
        self.btn_asama1.setStyleSheet("background-color: #D65A31; color: white; border-radius: 5px; font-weight: bold;") 
        self.btn_asama1.setText("BASLANGIC AKTIF...")
        if self.ana_pencere:
            self.ana_pencere.asama_degistir(1)

    def asama2_tiklandi(self):
        self.stilleri_sifirla()
        self.btn_asama2.setStyleSheet("background-color: #D65A31; color: white; border-radius: 5px; font-weight: bold;") 
        self.btn_asama2.setText("TAKIP AKTIF...")
        if self.ana_pencere:
            self.ana_pencere.asama_degistir(2)

    def asama3_tiklandi(self):
        self.stilleri_sifirla()
        self.btn_asama3.setStyleSheet("background-color: #D65A31; color: white; border-radius: 5px; font-weight: bold;") 
        self.btn_asama3.setText("IMHA AKTIF...")
        if self.ana_pencere:
            self.ana_pencere.asama_degistir(3)
    
    def asama4_tiklandi(self):
        self.stilleri_sifirla()
        self.btn_asama4.setStyleSheet("background-color: #D65A31; color: white; border-radius: 5px; font-weight: bold;") 
        self.btn_asama4.setText("BEKLEME MODU AKTIF")
        if self.ana_pencere:
            self.ana_pencere.asama_degistir(4)