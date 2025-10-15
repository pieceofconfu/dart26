import cv2
from ultralytics import YOLO
import rospy
from std_msgs.msg import Int32 

# -------------------------- KAMERA/GÖRÜŞ ALANI (FOV) AYARI --------------------------
# Lütfen bu FOV değerlerini kullandığınız kameranın gerçek ölçümleriyle değiştirin.
YATAY_FOV_DERECE = 30.0    # Kamera yatay görüş alanı (X Ekseni Kontrolü)
DIKEY_FOV_DERECE = 10.0    # Kamera dikey görüş alanı (Y Ekseni Kontrolü)
HASSASIYET_CARPANI = 1000 # Arduino'ya gönderilecek ölçek (10000.0'a bölerek geri alacak)
# ----------------------------------------------------------------------------------

# -------------------------- ROS KURULUMU --------------------------
rospy.init_node('yolov8_derece_yayinci', anonymous=True)
# X ekseni için (0x123) topuğı
x_pub = rospy.Publisher('x_pos_topic', Int32, queue_size=1)
# Y ekseni için (0x122) topuğı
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
DERECE_BOLU_PIKSEL_Y = DIKEY_FOV_DERECE / yukseklik # Yüksekliği kullanarak hesaplanır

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
    
    # Varsayılan sıfır komutu (tespit yoksa bu değerler gönderilir)
    gonderilecek_delta_x_scaled = 0
    gonderilecek_delta_y_scaled = 0
    uzaklik_metni = "Delta Aci: 0.0000 deg (YOK)"
    
    
    for r in results:
        boxes = r.boxes
        
        # Sadece ilk tespiti kullan
        if boxes:
            tespit_var = True
            box = boxes[0]
            
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            box_merkez_x_f = (x1 + x2) / 2.0
            box_merkez_y_f = (y1 + y2) / 2.0
            
            cls = int(box.cls[0])
            class_name = model.names[cls]
            
            # --------------------------- PİKSEL -> DERECE ÇEVRİMİ ---------------------------
            # X EKSENİ HESAPLAMA
            delta_x_piksel = box_merkez_x_f - genislik / 2.0
            delta_aci_x = delta_x_piksel * DERECE_BOLU_PIKSEL_X
            
            # Y EKSENİ HESAPLAMA
            # OpenCV'de Y artışı aşağıdır. Y eksenini ters çeviriyoruz (Yukarı + olmalı)
            delta_y_piksel = merkez_y_int - box_merkez_y_f 
            delta_aci_y = delta_y_piksel * DERECE_BOLU_PIKSEL_Y
            
            # ---------------- ROS'A GÖNDERİLECEK ÖLÇEKLİ DEĞERLER ----------------
            gonderilecek_delta_x_scaled = int(delta_aci_x * HASSASIYET_CARPANI)
            gonderilecek_delta_y_scaled = int(delta_aci_y * HASSASIYET_CARPANI)
            
            # --- Görselleştirme Değerleri (Ekrana Yazmak İçin) ---
            gosterilecek_aci_x = gonderilecek_delta_x_scaled / HASSASIYET_CARPANI
            gosterilecek_aci_y = gonderilecek_delta_y_scaled / HASSASIYET_CARPANI
            
            uzaklik_metni = f"dX: {gosterilecek_aci_x:6.4f} deg | dY: {gosterilecek_aci_y:6.4f} deg"
            
            # Görselleştirme
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.circle(frame, (int(box_merkez_x_f), int(box_merkez_y_f)), 5, (0, 255, 0), -1)
            cv2.putText(frame, class_name, (x1, y1 - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, uzaklik_metni, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            break # İlk tespitten sonra döngüyü kır
        
    # Her zaman komut gönder (tespit olsa da olmasa da)
    x_pub.publish(Int32(gonderilecek_delta_x_scaled))
    y_pub.publish(Int32(gonderilecek_delta_y_scaled))
    
    # Görüntüyü Göster
    cv2.imshow('YOLOv8 Gercek Zamanli Tespit', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# 6. Temizliği Yap
cap.release()
cv2.destroyAllWindows()
