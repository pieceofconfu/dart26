include <SPI.h>
#include <mcp2515.h>
#include <math.h> // fabs ve round için

// Adım Motoru Pinleri
const int dirPin = 8;
const int stepPin = 9;

// KRİTİK KATSAYILAR
// K Katsayısı: 1 derece için gereken adım sayısı (1600 adım/tur motor için)
const float k = 1600.0 / 360.0; // k ≈ 4.4444

// Ölçek Bölücü: Python'dan gelen değeri açıya çevirmek için (10000 ile çarpıldığı için)
const float ANGLE_DESCALER = 1000.0; 

// CAN Bus Kurulumu
MCP2515 mcp2515(10);
struct can_frame canMsg;

void setup() {
    Serial.begin(115200);
    // PINMODES ve CAN kurulumları
    pinMode(dirPin, OUTPUT);
    pinMode(stepPin, OUTPUT);
    mcp2515.reset();
    mcp2515.setBitrate(CAN_125KBPS);
    mcp2515.setNormalMode();
    Serial.println(F("Arduino X-Ekseni Hazır - Derece Komut Modu."));
}

void loop() {
    if (mcp2515.readMessage(&canMsg) == MCP2515::ERROR_OK) {
        if (canMsg.can_id == 0x123) { // X eksenine ait ID
            
            // 1. Gelen Veriyi Yorumla (İmzalı Tam Sayı)
            int16_t donme_degeri_scaled = ((int16_t)canMsg.data[0] << 8) | canMsg.data[1];
            
            // 2. Ölçeklenmiş Değeri Gerçek Açı Farkına Çevir
            float angle_diff = (float)donme_degeri_scaled / ANGLE_DESCALER;
            
            // --- NOT: 3 KAT MANTIĞI EKLENECEKSE BURAYA EKLENMELİ ---
            // Önceki gereksiniminizde X'e özel 3 katı vardı:
            // angle_diff = angle_diff * 3.0;
            // --------------------------------------------------------

            // 3. Yönü Belirle: (+) Sola (LOW), (-) Sağa (HIGH)
            if (angle_diff > 0) {
                digitalWrite(dirPin, LOW); 
            } else if (angle_diff < 0) {
                digitalWrite(dirPin, HIGH); 
            } else {
                return; // Hareket yok
            }
            
            // 4. Açıdan Adım Sayısına Çevir ve Yuvarla
            int steps = round(fabs(angle_diff) * k);
            
            Serial.print(F("X | Aci: "));
            Serial.print(angle_diff, 4); 
            Serial.print(F(" | Adım: "));
            Serial.println(steps);

            // 5. Motoru Hareket Ettir
            if (steps > 0) {
                for (int i = 0; i < steps; i++) {
                    digitalWrite(stepPin, HIGH);
                    delayMicroseconds(300);
                    digitalWrite(stepPin, LOW);
                    delayMicroseconds(300);
                }
            }
        }
    }
}
