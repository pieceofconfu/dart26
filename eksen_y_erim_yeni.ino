#include <SPI.h>
#include <mcp2515.h>
#include <math.h> // fabs ve round için

// Adım Motoru Pinleri
const int dirPin = 8;
const int stepPin = 9;

// KRİTİK KATSAYILAR
const float k = 1600.0 / 360.0; // k ≈ 4.4444 (1600 adım/tur)
const float ANGLE_DESCALER = 1000.0; 

// EKSEN SINIRLARI
// Toplam 40 derece hareket: +20 dereceden -20 dereceye
const float MAX_ANGLE = 20.0;
const float MIN_ANGLE = -20.0;

// EKSEN KONUMU (Açık döngü pozisyon takibi)
// Başlangıçta 0'da (merkezde) olduğunu varsayıyoruz.
float current_pos = 0.0; 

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
    Serial.println(F("Arduino Y-Ekseni Hazır - Sınırlı Derece Komut Modu."));
    Serial.print(F("Sinirler: "));
    Serial.print(MIN_ANGLE);
    Serial.print(F(" ile "));
    Serial.println(MAX_ANGLE);
}

void loop() {
    if (mcp2515.readMessage(&canMsg) == MCP2515::ERROR_OK) {
        if (canMsg.can_id == 0x122) { // Y Eksenine ait ID
            
            int16_t donme_degeri_scaled = ((int16_t)canMsg.data[0] << 8) | canMsg.data[1];
            float angle_diff = (float)donme_degeri_scaled / ANGLE_DESCALER;
            
            float target_pos = current_pos + angle_diff;
            
            // --------------------------- SINIR KONTROLÜ ---------------------------
            if (target_pos > MAX_ANGLE) {
                // Sınırı aşan kısmı kes
                angle_diff = MAX_ANGLE - current_pos; 
            } else if (target_pos < MIN_ANGLE) {
                // Sınırı aşan kısmı kes
                angle_diff = MIN_ANGLE - current_pos;
            }
            // ----------------------------------------------------------------------
            
            // Eğer kesme işlemi sonunda hareket edilecek açı kalmadıysa dur
            if (fabs(angle_diff) < 0.001) { // 0.001 derece hassasiyet
                return;
            }

            // 3. Yönü Belirle: (+) yukarı (LOW), (-) aşağı (HIGH)
            if (angle_diff > 0) {
                digitalWrite(dirPin, LOW); 
            } else {
                digitalWrite(dirPin, HIGH); 
            }
            
            // 4. Açıdan Adım Sayısına Çevir ve Yuvarla
            int steps = round(fabs(angle_diff) * k);
            
            // 5. Motoru Hareket Ettir
            if (steps > 0) {
                for (int i = 0; i < steps; i++) {
                    digitalWrite(stepPin, HIGH);
                    delayMicroseconds(300);
                    digitalWrite(stepPin, LOW);
                    delayMicroseconds(300);
                }
                // Hareketi başarıyla tamamladıktan sonra konumu güncelle
                current_pos += angle_diff;
            }

            Serial.print(F("Y | Delta: "));
            Serial.print(angle_diff, 4); 
            Serial.print(F(" | POS: "));
            Serial.print(current_pos, 4);
            Serial.print(F(" | Adım: "));
            Serial.println(steps);
        }
    }
}
