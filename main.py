import sys
from PySide6.QtWidgets import QApplication
from ui.ui import AnaPencere

if __name__ == "__main__":
    # Uygulamayı yarat
    app = QApplication(sys.argv)
    
    # Pencereyi oluştur
    pencere = AnaPencere()
    pencere.show()
    
    # Döngüye gir (Kapanana kadar çalışır)
    sys.exit(app.exec())