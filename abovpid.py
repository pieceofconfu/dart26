import cv2
from ultralytics import YOLO
import rospy
from std_msgs.msg import Int32 
import math

# -------------------------- KRİTİK KATSAYILAR --------------------------
# Bu katsayı, 1 derece için gereken adım sayısıdır. (1600 adım/tur)
ADIM_BOLU_DERECE = 1600.0 / 360.0 # k ≈ 4.44444

# CAN Bus'a tam tamsayı gönderildiği için, Arduino'daki ANGLE_DESCALER = 1.0 olmalıdır.
# Bu değişken, hata mesajında kullanılmak üzere 1000'de tutulabilir.
HASSASIYET_CARPANI = 1000 

# Kamera/Görüş Alanı (FOV) Ayarı
YATAY_FOV_DERECE = 30.0    # Kamera yatay görüş alanı (X Ekseni Kontrolü)
DIKEY_FOV_DERECE = 10.0    # Kamera dikey görüş alanı (Y Ekseni Kontrolü)
# ------------------------------------------------------------------

# -------------------------- PID DEĞİŞKENLERİ --------------------------
# Motorun salınımını azaltmak için Türev (D) terimine ağırlık verilir.

# **Önemli:** Bu değerler deneme-yanılma ile optimize edilmelidir!
# Salınımı azaltmak için KD değeri kullanılacaktır.
# Not: Tam bir PID için Kp, Ki ve geribildirim gereklidir. Bu, basit bir D filtresi gibi çalışır.
KP = 0.1875  # Oransal kazanç (Mevcut hataya doğrudan tepki)
KD = 0.375  # Türev kazancı (Salınımı azaltmak için kritik)

# Önceki hataları saklamak için değişkenler
onceki_hata_x = 0.0
onceki_hata_y = 0.0
# ------------------------------------------------------------------


# -------------------------- ROS KURULUMU --------------------------
rospy.init_node('yolov8_adim_yayinci', anonymous=True)
# X ekseni için (0x123)
x_pub = rospy.Publisher('x_pos_topic', Int32, queue_size=1)
# Y ekseni için (0x122)
y_pub = rospy.Publisher('y_pos_topic', Int32, queue_size=1) 
# ------------------------------------------------------------------

# 1. Modeli Yükle
MODEL_YOLU = '/home/merve/Music/best.pt'
model = YOLO(MODEL_YOLU)

# 2. Kamerayı Başlat
cap = cv2.VideoCapture(2)

if not cap.isOpened():
    print("HATA: Kamera açılamadı.")
    exit()

# 3. Görüntü Boyutlarını Al
genislik = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
yukseklik = cap.get(cv2.CAP_PROP_FRAME_HEIGHT)

# Piksel Başına Derece Çarpanları
DERECE_BOLU_PIKSEL_X = YATAY_FOV_DERECE / genislik
DERECE_BOLU_PIKSEL_Y = DIKEY_FOV_DERECE / yukseklik 

# Ekranın Merkez (Orijin) Noktası
merkez_x_int = int(genislik // 2)
merkez_y_int = int(yukseklik // 2)

print(f"Görüntü Boyutları: {genislik}x{yukseklik}")
print(f"Piksel Başına Derece (X): {DERECE_BOLU_PIKSEL_X:.4f}")
print(f"Piksel Başına Derece (Y): {DERECE_BOLU_PIKSEL_Y:.4f}")

while not rospy.is_shutdown():
    ret, frame = cap.read()
    frame = cv2.flip(frame, 1)
    
    if not ret:
        break

    results = model(frame, verbose=False, stream=True)
    cv2.circle(frame, (merkez_x_int, merkez_y_int), 5, (0, 255, 255), -1)
    
    tespit_var = False
    
    # Varsayılan sıfır komutu (tespit yoksa 0 adım gönderilir)
    gonderilecek_delta_x_adim = 0
    gonderilecek_delta_y_adim = 0
    uzaklik_metni = "Adim: 0 (YOK)"
    
    
    for r in results:
        boxes = r.boxes
        
        if boxes:
            tespit_var = True
            box = boxes[0]
            
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            box_merkez_x_f = (x1 + x2) / 2.0
            box_merkez_y_f = (y1 + y2) / 2.0
            
            cls = int(box.cls[0])
            class_name = model.names[cls]
            
            # --------------------------- PİKSEL -> DERECE -> ADIM ÇEVRİMİ ---------------------------
            
            # X EKSENİ HESAPLAMA (Mevcut Hata - Adım Cinsinden)
            delta_x_piksel = box_merkez_x_f - genislik / 2.0
            delta_aci_x = delta_x_piksel * DERECE_BOLU_PIKSEL_X
            mevcut_hata_x = delta_aci_x * ADIM_BOLU_DERECE # Adım cinsinden hata
            
            # Y EKSENİ HESAPLAMA (Mevcut Hata - Adım Cinsinden)
            delta_y_piksel = merkez_y_int - box_merkez_y_f 
            delta_aci_y = delta_y_piksel * DERECE_BOLU_PIKSEL_Y
            mevcut_hata_y = delta_aci_y * ADIM_BOLU_DERECE # Adım cinsinden hata
            
            # --------------------------- P-D KONTROL MANTIĞI ---------------------------
            
            # Türev Terimi (Hata Değişim Hızı)
            # Salınım sırasında hatanın hızla azaldığını görünce komutu yavaşlatır.
            türev_hata_x = mevcut_hata_x - onceki_hata_x
            türev_hata_y = mevcut_hata_y - onceki_hata_y
            
            # Kontrol Çıkışı (Motorun Atacağı Adım Miktarı)
            # PID Çıkışı = (Kp * Hata) + (Kd * Hata Değişimi)
            pid_cikis_x = (KP * mevcut_hata_x) + (KD * türev_hata_x)
            pid_cikis_y = (KP * mevcut_hata_y) + (KD * türev_hata_y)
            
            # Tamsayı adıma yuvarla (Arduino'ya gönderilecek nihai değer)
            gonderilecek_delta_x_adim = int(round(pid_cikis_x))
            gonderilecek_delta_y_adim = int(round(pid_cikis_y))
            
            # Bir sonraki döngü için mevcut hatayı kaydet
            onceki_hata_x = mevcut_hata_x
            onceki_hata_y = mevcut_hata_y

            # --- Görselleştirme Değerleri ---
            uzaklik_metni = f"dX Adim: {gonderilecek_delta_x_adim} | dY Adim: {gonderilecek_delta_y_adim}"
            
            # Görselleştirme
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.circle(frame, (int(box_merkez_x_f), int(box_merkez_y_f)), 5, (0, 255, 0), -1)
            cv2.putText(frame, class_name, (x1, y1 - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, uzaklik_metni, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            break 
        
    # Tespit yoksa hata 0'dır, ancak önceki hata değişkenleri korunur.
    if not tespit_var:
        # Eğer tespit yoksa, önceki hata değişkenlerini de sıfırla ki, 
        # yeni bir tespit geldiğinde büyük bir türev hatası oluşmasın.
        onceki_hata_x = 0.0
        onceki_hata_y = 0.0

        
    # Her zaman komut gönder (tespit olsa da olmasa da 0 adım gönderilir)
    x_pub.publish(Int32(gonderilecek_delta_x_adim))
    y_pub.publish(Int32(gonderilecek_delta_y_adim))
    
    # Görüntüyü Göster
    cv2.imshow('YOLOv8 Gercek Zamanli Tespit', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# 6. Temizliği Yap
cap.release()
cv2.destroyAllWindows()
