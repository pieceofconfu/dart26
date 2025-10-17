import cv2
from ultralytics import YOLO
import rospy
from std_msgs.msg import Int32, Float32 
import math
import time 
import numpy as np 

# -------------------------- KRİTİK KATSAYILAR --------------------------
ADIM_BOLU_DERECE = 1600.0 / 360.0 # k ≈ 4.44444 (Dereceyi adıma çeviren katsayı)
HASSASIYET_CARPANI = 1000 

# Kamera/Görüş Alanı (FOV) Ayarı
YATAY_FOV_DEĞERCE = 25.0    
DIKEY_FOV_DEĞERCE = 8.0    

# -------------------------- KALMAN KONTROL KATSAYILARI --------------------------
# K_A: Agresiflik Katsayısı (Tüm komutun agresifliği. Sizin bulduğunuz 1.65 değeri)
K_A = 1.65

# YÖN DÜZELTME (Eğer motor ters gidiyorsa -1.0 yapılmalıdır)
YON_AYARI_X = 1.0 
YON_AYARI_Y = 1.0 
# ---------------------------------------------------------------------------------

# -------------------------- KALMAN FİLTRESİ PARAMETRELERİ --------------------------
Q = 0.001 # (1e-3) İşlem Gürültüsü (Hızlı tepki için)
R = 0.04  # Ölçüm Gürültüsü (Stabilite için)
kalman_filter = None 
# ---------------------------------------------------------------------------------

# -------------------------- SANAL KONUM VE DURUM DEĞİŞKENLERİ --------------------------
current_pos_steps_x = 0 
current_pos_steps_y = 0 
# -----------------------------------------------------------------------------------------

# -------------------------- ROS KURULUMU --------------------------
rospy.init_node('yolov8_adim_yayinci', anonymous=True)
x_pub = rospy.Publisher('x_pos_topic', Int32, queue_size=1)
y_pub = rospy.Publisher('y_pos_topic', Int32, queue_size=1) 
kalman_x_pub = rospy.Publisher('kalman_x_topic', Float32, queue_size=1)
kalman_y_pub = rospy.Publisher('kalman_y_topic', Float32, queue_size=1)
# ------------------------------------------------------------------

# -------------------------- KALMAN FİLTRESİ BAŞLATMA FONKSİYONU --------------------------
def initialize_kalman(initial_x, initial_y, Q, R):
    kf = cv2.KalmanFilter(4, 2)
    kf.transitionMatrix = np.array([[1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 1]], np.float32)
    kf.measurementMatrix = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], np.float32)
    kf.processNoiseCov = np.eye(4, dtype=np.float32) * Q 
    kf.measurementNoiseCov = np.eye(2, dtype=np.float32) * R 
    kf.statePost = np.array([[initial_x], [initial_y], [0], [0]], np.float32)
    return kf
# -----------------------------------------------------------------------------------------

# 1. Modeli Yükle
MODEL_YOLU = '/home/merve/Music/best.pt'
model = YOLO(MODEL_YOLU)

# 2. Kamerayı Başlat
cap = cv2.VideoCapture(2) 

if not cap.isOpened():
    print("HATA: Kamera açılamadı.")
    exit()

# 3. Görüntü Boyutlarını Al
genislik = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
yukseklik = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

# Piksel Başına Derece Çarpanları
DERECE_BOLU_PIKSEL_X = YATAY_FOV_DEĞERCE / genislik
DERECE_BOLU_PIKSEL_Y = DIKEY_FOV_DEĞERCE / yukseklik 

# Ekranın Merkez (Orijin) Noktası
merkez_x_f = genislik / 2.0
merkez_y_f = yukseklik / 2.0
merkez_x_int = int(merkez_x_f)
merkez_y_int = int(merkez_y_f)

print(f"Görüntü Boyutları: {genislik}x{yukseklik}")

while not rospy.is_shutdown():
    
    ret, frame = cap.read()
    
    if not ret:
        break
        
    frame = cv2.flip(frame, 1) 
    
    gonderilecek_delta_x_adim = 0
    gonderilecek_delta_y_adim = 0
    kalman_aci_x = 0.0
    kalman_aci_y = 0.0

    # 1. KALMAN TAHMİNİ (PREDICT)
    if kalman_filter:
        kalman_filter.predict()
        predicted_state = kalman_filter.predict()
        cv2.circle(frame, (int(predicted_state[0, 0]), int(predicted_state[1, 0])), 5, (255, 0, 0), -1)

    results = model(frame, verbose=False, stream=True)
    cv2.circle(frame, (merkez_x_int, merkez_y_int), 5, (0, 255, 255), -1)
    
    tespit_var = False
    
    for r in results:
        boxes = r.boxes
        
        if boxes:
            box = boxes[0]
            tespit_var = True
            
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            box_merkez_x_f = (x1 + x2) / 2.0
            box_merkez_y_f = (y1 + y2) / 2.0
            
            cls = int(box.cls[0])
            class_name = model.names[cls]
            
            # --- 2. KALMAN FİLTRESİNİ BAŞLAT (İlk Tespitte) ---
            if kalman_filter is None:
                kalman_filter = initialize_kalman(box_merkez_x_f, box_merkez_y_f, Q, R)
                continue 
            
            # --- 3. KALMAN ÖLÇÜMÜ (CORRECT) ---
            measurement = np.array([[box_merkez_x_f], [box_merkez_y_f]], np.float32)
            estimated_state = kalman_filter.correct(measurement)
            
            filtered_x = estimated_state[0, 0]
            filtered_y = estimated_state[1, 0]
            
            # --------------------------- KALMAN KONTROLÜ (HATA KOMUTU) ---------------------------
            
            # 1. Tahmin Edilen Pozisyondan Hata Hesapla (Filtrenin sonucu merkeze ne kadar uzak?)
            # Bu, motorun P-komutunun kaynağıdır.
            error_piksel_x = filtered_x - merkez_x_f
            error_piksel_y = merkez_y_f - filtered_y 
            
            # 2. Hata Komutuna Agresiflik (K_A) ve Yön Ayarı Uygula
            
            # X EKSENİ KOMUTU
            command_aci_x = (error_piksel_x * DERECE_BOLU_PIKSEL_X) * K_A * YON_AYARI_X
            
            # Y EKSENİ KOMUTU
            command_aci_y = (error_piksel_y * DERECE_BOLU_PIKSEL_Y) * K_A * YON_AYARI_Y
            
            # 3. Y EKSENİ DEAD BAND KONTROLÜ
            if abs(command_aci_y) < 0.20:
                command_aci_y = 0.0

            # 4. ADIM ÇEVRİMİ
            gonderilecek_delta_x_adim = int(round(command_aci_x * ADIM_BOLU_DERECE))
            gonderilecek_delta_y_adim = int(round(command_aci_y * ADIM_BOLU_DERECE))
            
            # --------------------------- SANAL KONUM GÜNCELLEME ---------------------------
            current_pos_steps_x += gonderilecek_delta_x_adim
            current_pos_steps_y += gonderilecek_delta_y_adim
            
            # Yayınlanacak Kalman Açısı
            kalman_aci_x = (filtered_x - merkez_x_f) * DERECE_BOLU_PIKSEL_X
            kalman_aci_y = (merkez_y_f - filtered_y) * DERECE_BOLU_PIKSEL_Y
            
            # --- GÖRSELLEŞTİRME ---
            konum_x_aci = current_pos_steps_x / ADIM_BOLU_DERECE
            konum_y_aci = current_pos_steps_y / ADIM_BOLU_DERECE
            
            uzaklik_metni = f"dX:{gonderilecek_delta_x_adim} | dY:{gonderilecek_delta_y_adim}"
            konum_metni = f"K-X:{kalman_aci_x:.2f}° | S-Y:{konum_y_aci:.2f}°"
            
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.circle(frame, (int(filtered_x), int(filtered_y)), 5, (0, 0, 255), -1) 
            cv2.putText(frame, class_name, (x1, y1 - 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, uzaklik_metni, (x1, y1 - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(frame, konum_metni, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 100, 255), 2)
            
            break 
        
    if not boxes:
        pass

    x_pub.publish(Int32(gonderilecek_delta_x_adim))
    y_pub.publish(Int32(gonderilecek_delta_y_adim))
    
    kalman_x_pub.publish(Float32(kalman_aci_x))
    kalman_y_pub.publish(Float32(kalman_aci_y))
    
    cv2.imshow('YOLOv8 Gercek Zamanli Tespit', frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# 6. Temizliği Yap
cap.release()
cv2.destroyAllWindows()