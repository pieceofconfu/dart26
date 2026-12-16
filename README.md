# dart26

**dart26**, kamera görüntüsü üzerinden **YOLOv8** ile gerçek zamanlı hedef tespiti yapan ve **ROS 1**, **CAN Bus (MCP2515)** ve **Arduino** tabanlı step motor sürücüleri aracılığıyla iki eksenli (X/Y - Pan/Tilt) otonom ve manuel takip gerçekleştiren bir kontrol sistemidir.

---

## Sistem Mimarisi

Sistem üç ana katmandan oluşur:

1. **Görüntü İşleme ve Kontrol Katmanı (Bilgisayar / Python + ROS 1):** Kameradan alınan görüntüde YOLOv8 ile hedef tespiti yapılır; hedefin ekran merkezine göre piksel hatası, kamera görüş açısı (FOV) ve motor adım çözünürlüğü kullanılarak X ve Y adım farklarına (delta step) dönüştürülür ve ROS üzerinden yayınlanır. İsteğe bağlı olarak Kivy arayüzü ile otonom ve joystick tabanlı manuel mod arasında geçiş yapılabilir.
2. **ROS – CAN Bus Köprüsü ve Kontrol Paneli (`uno/uno.ino`):** `rosserial` üzerinden ROS başlıklarını dinler, X/Y/Shot komutlarını CAN Bus hattına aktarır ve fiziksel buton/anahtar durumlarını ROS ağına yayınlar.
3. **Eksen Motor Sürücüleri (`eksen_x_erim_yeni.ino`, `eksen_y_erim_yeni.ino`):** CAN Bus üzerinden kendi eksenlerine ait adım komutlarını okuyarak step motorları yön ve adım sinyalleriyle sürer.

```mermaid
flowchart LR
    CAM["Kamera (VideoCapture 2)"] --> PY["Python / ROS Düğümü (YOLOv8 / Kivy UI)"]
    JOY["Joystick (Seri Port /dev/ttyACM0)"] -.->|"Manuel Mod (interface_within)"| PY
    PY -->|"ROS: x_pos_topic, y_pos_topic (Int32)"| UNO["Arduino Uno (uno.ino - rosserial 57600)"]
    BTN["Fiziksel Butonlar (Pin 5-9)"] --> UNO
    UNO -->|"ROS: button_data*, new_*_pos_topic"| PY
    UNO -->|"CAN 0x123 (X) - 125 kbps"| AX["Arduino X Ekseni (eksen_x_erim_yeni.ino)"]
    UNO -->|"CAN 0x122 (Y) - 125 kbps"| AY["Arduino Y Ekseni (eksen_y_erim_yeni.ino)"]
    UNO -->|"CAN 0x124 (Shot) - 125 kbps"| SHOT["Atış / Tetik Birimi (Harici Alıcı)"]
    AX --> MX["X Step Motoru"]
    AY --> MY["Y Step Motoru"]
```

---

## Depo Yapısı

| Dosya | Platform / Dil | Görevi |
| :--- | :--- | :--- |
| `abovsade.py` | Python (ROS, OpenCV, Ultralytics) | Filtresiz, doğrudan piksel → derece → adım dönüşümü yapan temel otonom takip betiği. |
| `abovpid.py` | Python (ROS, OpenCV, Ultralytics) | Salınımı azaltmak için adım hatası üzerinde PD (Oransal-Türev) kontrolü uygulayan otonom takip betiği. |
| `abov.py` | Python (ROS, OpenCV, Ultralytics) | OpenCV Kalman Filtresi, agresiflik katsayısı (`K_A`) ve Y ekseni ölü bölge (dead band) içeren otonom takip betiği. |
| `interface_within` | Python (Kivy, ROS, PySerial, Ultralytics) | Canlı kamera görüntüsü, nişangâh (crosshair), otonom/manuel mod geçişi ve seri port joystick desteği sunan GUI uygulaması (uzantısız Python dosyası). |
| `uno/uno.ino` | Arduino (C++ / `rosserial` / `mcp2515`) | ROS ile CAN Bus arasında köprü kuran ve 5 fiziksel butonu okuyup ROS'a yayınlayan merkez düğüm. |
| `eksen_x_erim_yeni.ino` | Arduino (C++ / `mcp2515`) | CAN ID `0x123` mesajlarını okuyarak X ekseni step motorunu süren kontrolcü. |
| `eksen_y_erim_yeni.ino` | Arduino (C++ / `mcp2515`) | CAN ID `0x122` mesajlarını okuyarak Y ekseni step motorunu süren kontrolcü. |

---

## Python Takip Betiklerinin Karşılaştırması

Tüm Python takip betikleri kamera görüntüsünü yatayda aynalar (`cv2.flip(frame, 1)`), yalnızca tespit edilen ilk hedefi (`boxes[0]`) takip eder ve `1600 adım / 360°` (`≈ 4.4444 adım/derece`) oranını kullanır.

| Özellik | `abovsade.py` | `abovpid.py` | `abov.py` | `interface_within` |
| :--- | :--- | :--- | :--- | :--- |
| **Kontrol Yöntemi** | Doğrudan oransal | PD (`KP=0.1875`, `KD=0.375`) | Kalman Filtresi (`Q=0.001`, `R=0.04`) + `K_A=1.65` | Otonom (doğrudan) + Manuel (Joystick) |
| **Yatay / Dikey FOV** | `25.0°` / `8.0°` | `30.0°` / `10.0°` | `25.0°` / `8.0°` | `25.0°` / `8.0°` |
| **Ölü Bölge (Dead Band)** | Yok | Yok | Y ekseninde `0.20°` | Yok |
| **Arayüz** | OpenCV penceresi | OpenCV penceresi | OpenCV penceresi | Kivy GUI + Crosshair |
| **ROS Düğüm Adı** | `yolov8_adim_yayinci` | `yolov8_adim_yayinci` | `yolov8_adim_yayinci` | `yolov8_kivy_hybrid` |
| **Ek ROS Yayınları** | — | — | `kalman_x_topic`, `kalman_y_topic` (`Float32`) | — |

### `interface_within` (Kivy Hibrit Arayüz) Detayları
- **Otonom Mod (`SISTEMI AC`):** 30 FPS döngüsünde YOLOv8 ile hedef merkezini bulur ve adım komutlarını `x_pos_topic` / `y_pos_topic` üzerinden yayınlar.
- **Manuel Mod (Varsayılan):** Arka plandaki seri port iş parçacığı (`/dev/ttyACM0`, `9600` baud) üzerinden gelen sayısal joystick verilerini düzenli ifade (`\d+`) ile ayrıştırır ve `(ham_deger - 50) / 10` formülüyle tam sayı adım komutuna dönüştürerek yayınlar.
- **Aşama Butonları:** Sağ panelde yer alan `ASAMA 1`, `ASAMA 2` ve `ASAMA 3` butonları arayüzde tanımlıdır ancak henüz bir işlev bağlanmamıştır.

---

## Haberleşme Protokolleri ve Donanım Bağlantıları

### ROS Başlıkları (Topics)

| Topic | Mesaj Tipi | Yön (`uno/uno.ino` açısından) | Açıklama |
| :--- | :--- | :--- | :--- |
| `x_pos_topic` | `std_msgs/Int32` | Abone (Subscribe) | X ekseni işaretli adım farkı komutu |
| `y_pos_topic` | `std_msgs/Int32` | Abone (Subscribe) | Y ekseni işaretli adım farkı komutu |
| `shot_topic` | `std_msgs/Int32` | Abone (Subscribe) | Atış / tetik komutu |
| `new_x_pos_topic` | `std_msgs/Int32` | Yayın (Publish) | Arduino'nun aldığı X değerinin geri bildirimi |
| `new_y_pos_topic` | `std_msgs/Int32` | Yayın (Publish) | Arduino'nun aldığı Y değerinin geri bildirimi |
| `kalman_x_topic` / `kalman_y_topic` | `std_msgs/Float32` | Python (`abov.py`) Yayını | Kalman filtresinden geçen X/Y açı hataları |
| `button_data` | `std_msgs/Int32` | Yayın (Publish) | Pin 8 (Acil) yükselen kenarda `3` gönderir |
| `button_data_1` | `std_msgs/Int32` | Yayın (Publish) | Pin 5 (Sağ üst) yükselen kenarda `10` gönderir |
| `button_data_2` | `std_msgs/Int32` | Yayın (Publish) | Pin 6 (Orta üst) yükselen kenarda `20` gönderir |
| `button_data_3` | `std_msgs/Int32` | Yayın (Publish) | Pin 7 (Sol üst) yükselen kenarda `30` gönderir |
| `button_data_4` | `std_msgs/Int32` | Yayın (Publish) | Pin 9 (Anahtar) yükselen kenarda `40`, düşen kenarda `50` gönderir |

### CAN Bus Protokolü (`125 kbps`)

| CAN ID | Uzunluk (DLC) | Veri Formatı | Açıklama |
| :--- | :--- | :--- | :--- |
| `0x123` | `2` byte | Big-endian işaretli `int16_t` | X ekseni adım komutu (`+`: Sola / `LOW`, `-`: Sağa / `HIGH`, `0`: Dur) |
| `0x122` | `2` byte | Big-endian işaretli `int16_t` | Y ekseni adım komutu (`+`: Yukarı / `LOW`, `-`: Aşağı / `HIGH`, `0`: Dur) |
| `0x124` | `1` byte | `uint8_t` (`shot & 0xFF`) | Atış / tetik komutu |

### Arduino Pin Şeması

| Kart / Kod | Pin | İşlev |
| :--- | :--- | :--- |
| **`uno/uno.ino`** | `D5`, `D6`, `D7`, `D8`, `D9` | Sırasıyla sağ üst, orta üst, sol üst, acil ve anahtar girişleri (`INPUT_PULLUP`) |
| **`uno/uno.ino`** | `D10` (+ SPI) | MCP2515 CAN Bus modülü CS pini |
| **`eksen_x_erim_yeni.ino`** / **`eksen_y_erim_yeni.ino`** | `D8` | Step motor sürücü yön pini (`dirPin`) |
| **`eksen_x_erim_yeni.ino`** / **`eksen_y_erim_yeni.ino`** | `D9` | Step motor sürücü adım pini (`stepPin`) |
| **`eksen_x_erim_yeni.ino`** / **`eksen_y_erim_yeni.ino`** | `D10` (+ SPI) | MCP2515 CAN Bus modülü CS pini |

---

## Gereksinimler

### Bilgisayar (Ubuntu / ROS 1 Ortamı)
- **ROS 1** (ör. ROS Noetic) ve `rosserial_python`
- **Python 3** paketleri:
  - `opencv-python`
  - `ultralytics` (YOLOv8)
  - `numpy`
  - `rospy` / `std_msgs`
  - `kivy` ve `pyserial` (yalnızca `interface_within` için)
- Eğitilmiş YOLOv8 ağırlık dosyası (`best.pt`)

### Arduino Tarafı
- `rosserial_arduino` (`ros.h`, `std_msgs/Int32.h`) — `uno/uno.ino` için
- `autowp/arduino-mcp2515` (`mcp2515.h`) ve dahili `SPI.h` kütüphanesi — tüm `.ino` dosyaları için

---

## Kurulum ve Çalıştırma

### 1. Dosya Yollarını ve Donanım Ayarlarını Güncelleyin
Çalıştırmak istediğiniz Python dosyasında aşağıdaki sabitleri kendi sisteminize göre düzenleyin:
- `MODEL_YOLU`: Varsayılan `/home/merve/Music/best.pt`
- `LOGO_YOLU` (`interface_within`): Varsayılan `/home/merve/Music/logo.png`
- `cv2.VideoCapture(2)`: Bağlı kameranın indeks numarası (`0`, `1`, `2` vb.)
- `SERI_PORT` (`interface_within`): Joystick bağlı seri port (varsayılan `/dev/ttyACM0`)

### 2. Arduino Kodlarını Yükleyin
- Merkez köprü Arduino'suna `uno/uno.ino`
- Yatay eksen sürücü Arduino'suna `eksen_x_erim_yeni.ino`
- Dikey eksen sürücü Arduino'suna `eksen_y_erim_yeni.ino`

### 3. ROS ve Takip Yazılımını Başlatın

1. **ROS Master'ı başlatın:**
   ```bash
   roscore
   ```
2. **Merkez Arduino için `rosserial` bağlantısını başlatın** (portu kendi cihazınıza göre değiştirin):
   ```bash
   rosrun rosserial_python serial_node.py _port:=/dev/ttyUSB0 _baud:=57600
   ```
3. **İstediğiniz takip betiğini veya Kivy arayüzünü çalıştırın:**
   ```bash
   # Temel takip
   python3 abovsade.py

   # PD kontrollü takip
   python3 abovpid.py

   # Kalman filtreli takip
   python3 abov.py

   # Kivy hibrit (Otonom / Manuel) arayüzü
   python3 interface_within
   ```

OpenCV tabanlı betiklerde çıkmak için pencere aktifken **`q`** tuşuna basın.

---

## Bilinen Notlar ve Geliştirme Önerileri

- **Model dosyası depoda yer almaz:** `best.pt` ağırlık dosyası ve `logo.png` görseli yerel makinede ayrı olarak bulundurulmalı veya göreceli yol/çevre değişkeni ile yapılandırılmalıdır.
- **Dosya uzantısı:** `interface_within` dosyası Python kodu içerdiği için bakım kolaylığı açısından `interface_within.py` olarak yeniden adlandırılabilir.
- **Kalman çift tahmin çağrısı (`abov.py`):** Döngü içinde `kalman_filter.predict()` art arda iki kez (satır 99 ve 100) çağrılmaktadır; tek çağrıya indirilmesi filtre dinamiğini daha tutarlı hale getirecektir.
- **Adım motoru zamanlaması (`eksen_x_erim_yeni.ino` / `eksen_y_erim_yeni.ino`):** `STEP_INTERVAL_US = 500` olarak tanımlanmıştır; ancak adım darbesi içinde toplam `600 µs` (`2 × delayMicroseconds(300)`) bekleme bulunduğundan fiili adım periyodu yaklaşık `1100 µs` (~900 adım/sn) olmaktadır.
- **Eksik alıcı düğümü:** `uno/uno.ino`, `shot_topic` üzerinden gelen veriyi CAN ID `0x124` ile yayınlamaktadır; ancak depoda bu ID'yi dinleyen atış/tetik sürücü kodu bulunmamaktadır.
