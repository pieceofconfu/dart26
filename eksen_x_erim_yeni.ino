#include <SPI.h>
#include <mcp2515.h>
#include <math.h> 
#include <Wire.h> 

// AS5600 I2C Tanımlamaları
#define AS5600_I2C_ADDR 0x36
#define RAW_ANGLE_MSB 0x0C
#define RAW_ANGLE_LSB 0x0D

// Adım Motoru Pinleri
const int dirPin = 8;
const int stepPin = 9;

// KRİTİK KATSAYILAR
const float k = 1600.0 / 360.0; // k: 1 derece için gereken adım sayısı
const float ANGLE_DESCALER = 1000.0; 

// BAŞLANGIÇ HEDEFİ
const float INITIAL_TARGET_ANGLE = 15.0; // Açılışta gidilecek hedef (35 derece)

// CAN Bus Kurulumu
MCP2515 mcp2515(10);
struct can_frame canMsg;

// AS5600'den Ham Açıyı Oku (0-360°)
float readAS5600Angle() {
    Wire.beginTransmission(AS5600_I2C_ADDR);
    Wire.write(RAW_ANGLE_MSB);
    // Tekrar başlatma (repeated start) sinyali gönder. 
    // Bu, bazı Wire kütüphaneleri için zorunludur.
    Wire.endTransmission(false); 

    Wire.requestFrom(AS5600_I2C_ADDR, 2);
    if (Wire.available() >= 2) {
        uint8_t msb = Wire.read();
        uint8_t lsb = Wire.read();
        int raw_angle = ((msb << 8) | lsb) & 0x0FFF; 
        return (raw_angle / 4096.0) * 360.0; 
    }
    // Okuma hatası varsa, kalibrasyonu engellemek için -1.0 döndürülür
    return -1.0; 
}

// Adım Motoru Hareket Fonksiyonu
void move_motor(float angle_diff) {
    
    // Hassasiyet eşiği: 0.05 dereceden küçük farkları yok say
    if (fabs(angle_diff) < 0.05) return; 

    // Yönü Belirle: (+) Sola (LOW), (-) Sağa (HIGH)
    if (angle_diff > 0) {
        digitalWrite(dirPin, LOW);
    } else { 
        digitalWrite(dirPin, HIGH); 
    }

    // Açıdan Adım Sayısına Çevir ve Yuvarla
    int steps = round(fabs(angle_diff) * k);

    // Motoru Hareket Ettir (Bloklayıcı)
    if (steps > 0) {
        for (int i = 0; i < steps; i++) {
            digitalWrite(stepPin, HIGH);
            // Hız ayarı, adım kaybını önlemek için burayı artırabilirsiniz (örn: 500)
            delayMicroseconds(250); 
            digitalWrite(stepPin, LOW);
            delayMicroseconds(250);
        }
    }
    
    // Loglama
    Serial.print(F("X | Delta Aci: "));
    Serial.print(angle_diff, 4);
    Serial.print(F(" | Adım: "));
    Serial.println(steps);
}


void setup() {
    Serial.begin(115200);
    Wire.begin(); 

    // PINMODES
    pinMode(dirPin, OUTPUT);
    pinMode(stepPin, OUTPUT);

    // CAN KURULUMU
    mcp2515.reset();
    mcp2515.setBitrate(CAN_125KBPS);
    mcp2515.setNormalMode();

    Serial.println(F("Arduino X-Ekseni Hazır - Delta Komut Modu."));

    // --- BAŞLANGIÇ HAREKETİ: 35.0 Dereceye Gitme ---
    Serial.println(F("--- X-Ekseni Kalibrasyonu: 35.0 Dereceye Gitme ---"));
    
    float current_angle = readAS5600Angle(); 
    if (current_angle < 0) {
        Serial.println(F("HATA: AS5600 okunamadi. Kalibrasyon atlandi!"));
        return; // Kalibrasyon başarısızsa, CAN dinlemeye geçer.
    }
    
    float initial_diff = INITIAL_TARGET_ANGLE - current_angle;
    
    Serial.print(F("Baslangic Aci: ")); Serial.print(current_angle, 4);
    Serial.print(F(" | Gerekli Fark: ")); Serial.println(initial_diff, 4);
    
    move_motor(initial_diff); 
    
    Serial.print(F("Kalibrasyon Tamam. Yeni Aci: "));
    Serial.println(readAS5600Angle(), 4);
}

void loop() {
    
    // SÜREKLİ CAN MESAJINI DİNLE
    if (mcp2515.readMessage(&canMsg) == MCP2515::ERROR_OK) {
        if (canMsg.can_id == 0x123) { // X eksenine ait ID
            
            // 1. Gelen Veriyi Yorumla 
            int16_t donme_degeri_scaled = ((int16_t)canMsg.data[0] << 8) | canMsg.data[1];
            
            // 2. Ölçeklenmiş Değeri Gerçek Açı Farkına Çevir
            float angle_diff = (float)donme_degeri_scaled / ANGLE_DESCALER;
            
            // 3. Motoru Hareket Ettir (Python'dan gelen hata kadar hareket et)
            move_motor(angle_diff);
        }
    }
}
