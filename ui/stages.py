# ui/stages.py
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label

class AsamaPaneli(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.spacing = 5
        self.size_hint = (1, 0.4) # Sağ panelin %40'ını kaplasın

        # Başlık
        self.add_widget(Label(text="GOREV ASAMALARI", size_hint=(1, 0.2), color=(0.7,0.7,0.7,1)))

        # Aşama Butonlarını Oluştur
        self.btn_asama1 = self._buton_olustur("ASAMA 1: BASLANGIC")
        self.btn_asama2 = self._buton_olustur("ASAMA 2: TAKIP")
        self.btn_asama3 = self._buton_olustur("ASAMA 3: IMHA")

        self.add_widget(self.btn_asama1)
        self.add_widget(self.btn_asama2)
        self.add_widget(self.btn_asama3)
    
    def _buton_olustur(self, yazi):
        btn = Button(text=yazi, background_normal='', 
                     background_color=(0.9, 0.9, 0.9, 1), 
                     color=(0.2, 0.2, 0.2, 1))
        btn.bind(on_press=self.asama_tiklandi)
        return btn

    def asama_tiklandi(self, instance):
        print(f"{instance.text} Seçildi.")
        # İleride buraya aşama değişince yapılacakları yazabilirsin.