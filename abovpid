import cv2
from ultralytics import YOLO
import rospy
from std_msgs.msg import Int32 
import math
import time 

# -------------------------- KRİTİK KATSAYILAR --------------------------
ADIM_BOLU_DERECE = 1600.0 / 360.0 
HASSASIYET_CARPANI = 1000 

# Kamera/Görüş Alanı (FOV) Ayarı
YATAY_FOV_DERECE = 30.0
DIKEY_FOV_DERECE = 10.0 

# -------------------------- PID KONTROL KAZANÇLARI --------------------------
KP = 1.0        # P-termi (Sizin P ayarınız)
KI = 0.005      # YENİ I-TERİMİ: Çok düşük bir değerle başla. Titreme varsa daha da düşür!
KD = 0.181      # D-termi (Sizin bulduğunuz optimum gecikme telafisi değeri)
# --------------------------------------------------------------------------

# -------------------------- SANAL KONUM VE DURUM DEĞİŞKENLERİ --------------------------
# Motorun başlangıçtan beri attığı toplam adımı takip eder (Manuel Konum)
current_pos_steps_x = 0 
current_pos_steps_y = 0 

last_error_x = 0.0
last_error_y = 0.0
last_time = time.time()

# INTEGRAL DEĞİŞKENLERİ
integral_x = 0.0
integral_y = 0.0
# I-teriminin alabileceği maksimum değeri sınırlar (Anti-windup)
INTEGRAL_LIMIT = 50.0 
# -----------------------------------------------------------------------------------------

# -------------------------- ROS KURULUMU --------------------------
rospy.init_node('yolov8_adim_yayinci', anonymous=True)
x_pub = rospy.Publisher('x_pos_topic', Int32, queue_size=1)
y_pub = rospy.Publisher('y_pos_topic', Int32, queue_size=1) 
# ------------------------------------------------------------------

# 1. Modeli Yükle
MODEL_YOLU = '/home/merve/Music/best.pt'
model = YOLO(MODEL_YOLU)
VIDEO_YOLU = '/home/merve/Downloads/WhatsApp Video 2025-10-16 at 14.39.27.mp4'
# 2. Kamerayı Başlat
cap = cv2.VideoCapture(0) # Canlı kamera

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
merkez_x_f = genislik / 2.0
merkez_y_f = yukseklik / 2.0
merkez_x_int = int(merkez_x_f)
merkez_y_int = int(merkez_y_f)

print(f"Görüntü Boyutları: {genislik}x{yukseklik}")
print(f"Piksel Başına Derece (X): {DERECE_BOLU_PIKSEL_X:.4f}")
print(f"Piksel Başına Derece (Y): {DIKEY_FOV_DERECE / yukseklik:.4f}")

while not rospy.is_shutdown():
    
    current_time = time.time()
    dt = current_time - last_time
    
    ret, frame = cap.read()
    frame = cv2.flip(frame, 1)
    
    if not ret:
        break
        
    # Eğer video biterse başa sar (Canlı kamera için gerekli değil)
    if not ret and cap.get(cv2.CAP_PROP_FRAME_COUNT) > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue


    results = model(frame, verbose=False, stream=True)
    cv2.circle(frame, (merkez_x_int, merkez_y_int), 5, (0, 255, 255), -1)
    
    tespit_var = False
    
    # Varsayılan sıfır komutu 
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
            
            # --------------------------- PİKSEL -> DERECE (HATA) ÇEVRİMİ ---------------------------
            delta_x_piksel = box_merkez_x_f - merkez_x_f
            current_error_x = delta_x_piksel * DERECE_BOLU_PIKSEL_X 

            delta_y_piksel = merkez_y_f - box_merkez_y_f 
            current_error_y = delta_y_piksel * DERECE_BOLU_PIKSEL_Y 
            
            # --------------------------- PID KONTROL UYGULAMASI ---------------------------
            
            # D-Terimi Hesaplama
            d_term_x = 0.0
            d_term_y = 0.0
            if dt > 0.0:
                d_term_x = (current_error_x - last_error_x) / dt
                d_term_y = (current_error_y - last_error_y) / dt
                
            # I-Terimi Güncelleme (Integral Anti-Windup ile)
            if abs(current_error_x) < 5.0: 
                integral_x += current_error_x * dt
                integral_x = max(min(integral_x, INTEGRAL_LIMIT), -INTEGRAL_LIMIT) # Limitle
            else:
                integral_x = 0.0 # Hata büyükse birikimi sıfırla

            if abs(current_error_y) < 5.0:
                integral_y += current_error_y * dt
                integral_y = max(min(integral_y, INTEGRAL_LIMIT), -INTEGRAL_LIMIT) # Limitle
            else:
                integral_y = 0.0
                
            # Kontrol Çıkışı: total_command = P * Hata + I * Integral + D * Türev
            total_command_aci_x = (KP * current_error_x) + (KI * integral_x) + (KD * d_term_x)
            total_command_aci_y = (KP * current_error_y) + (KI * integral_y) + (KD * d_term_y)

            # --------------------------- STABİLİZASYON VE ADIM ÇEVRİMİ ---------------------------
            
            # Y EKSENİ DEAD BAND KONTROLÜ (0.20 derece tolerans)
            if abs(total_command_aci_y) < 0.20:
                total_command_aci_y = 0.0

            # X EKSENİ ADIM ÇEVRİMİ
            delta_adim_x_float = total_command_aci_x * ADIM_BOLU_DERECE
            gonderilecek_delta_x_adim = int(round(delta_adim_x_float))
            
            # Y EKSENİ ADIM ÇEVRİMİ
            delta_adim_y_float = total_command_aci_y * ADIM_BOLU_DERECE
            gonderilecek_delta_y_adim = int(round(delta_adim_y_float))
            
            # --------------------------- SANAL KONUMU GÜNCELLE ---------------------------
            current_pos_steps_x += gonderilecek_delta_x_adim
            current_pos_steps_y += gonderilecek_delta_y_adim
            
            # Hata ve Zamanı Güncelle (Bir sonraki döngü için)
            last_error_x = current_error_x
            last_error_y = current_error_y
            last_time = current_time
            
            # --- Görselleştirme Değerleri ---
            konum_x_aci = current_pos_steps_x / ADIM_BOLU_DERECE
            konum_y_aci = current_pos_steps_y / ADIM_BOLU_DERECE
            
            uzaklik_metni = f"dX:{gonderilecek_delta_x_adim} | dY:{gonderilecek_delta_y_adim}"
            konum_metni = f"X Konum: {konum_x_aci:.2f}° | Y Konum: {konum_y_aci:.2f}°"
            
            # Görselleştirme
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.circle(frame, (int(box_merkez_x_f), int(box_merkez_y_f)), 5, (0, 255, 0), -1)
            cv2.putText(frame, class_name, (x1, y1 - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, uzaklik_metni, (x1, y1 - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(frame, konum_metni, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 100, 255), 2) # Sanal Konum
            
            break 
        
    # Eğer tespit yoksa, tüm hata birikimlerini sıfırla
    if not tespit_var:
        last_error_x = 0.0
        last_error_y = 0.0
        integral_x = 0.02
        integral_y = 0.0
        
    # Her zaman komut gönder 
    x_pub.publish(Int32(gonderilecek_delta_x_adim))
    y_pub.publish(Int32(gonderilecek_delta_y_adim))
    
    # Görüntüyü Göster
    cv2.imshow('YOLOv8 Gercek Zamanli Tespit', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# 6. Temizliği Yap
cap.release()
cv2.destroyAllWindows()
