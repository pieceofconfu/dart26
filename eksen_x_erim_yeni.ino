#include <SPI.h>
#include <mcp2515.h>
#include <math.h> 

// Adım Motoru Pinleri
const int dirPin = 8;
const int stepPin = 9;

// KRİTİK KATSAYILAR
// Python'dan tam adım geldiği için ANGLE_DESCALER'ı 1.0 olarak kabul ediyoruz.
const float ANGLE_DESCALER = 1.0; 

// MOTOR KONTROL DEĞİŞKENLERİ (Bloklamayan Kontrol İçin)
volatile long remaining_steps = 0;      // Atılması gereken toplam adım sayısı
unsigned long last_step_time = 0;      // Son adımın atıldığı zaman (micros())
const unsigned int STEP_INTERVAL_US = 500; // Adım aralığı (Hız kontrolü: 500 us = 2000 adım/saniye)

// CAN Bus Kurulumu
MCP2515 mcp2515(10);
struct can_frame canMsg;

void setup() {
    Serial.begin(115200);

    // PINMODES
    pinMode(dirPin, OUTPUT);
    pinMode(stepPin, OUTPUT);

    // CAN KURULUMU
    mcp2515.reset();
    mcp2515.setBitrate(CAN_125KBPS);
    mcp2515.setNormalMode();

    Serial.println(F("Arduino X-Ekseni Hazır - PYTHON ADIM KOMUT MODU."));
}

void loop() {
    
    // --- 1. SÜREKLİ CAN MESAJINI DİNLE (Hızlı ve Bloklamaz) ---
    if (mcp2515.readMessage(&canMsg) == MCP2515::ERROR_OK) {
        if (canMsg.can_id == 0x123) { // X eksenine ait ID
            
            // Python'dan gelen int16_t değer, işaretli Adım Farkı'dır.
            int16_t donme_degeri_signed = ((int16_t)canMsg.data[0] << 8) | canMsg.data[1];
            
            // Eğer adım yoksa, kalan adımı sıfırla
            if (donme_degeri_signed == 0) {
                remaining_steps = 0;
                return;
            }

            // Yönü Belirle: (+) Sola (LOW), (-) Sağa (HIGH)
            if (donme_degeri_signed > 0) {
                digitalWrite(dirPin, LOW);
            } else { 
                digitalWrite(dirPin, HIGH); 
            }

            // Kalan adımı ayarla (Hata = Gitmesi gereken toplam adım sayısı)
            remaining_steps = fabs(donme_degeri_signed);
            
            // Loglama
            Serial.print(F("X | Yeni Komut Adım: "));
            Serial.print(donme_degeri_signed);
            Serial.print(F(" | Kalan Adım: "));
            Serial.println(remaining_steps);
        }
    }

    // --- 2. BLOKLAMAYAN ADIM ATMA MEKANİZMASI ---
    if (remaining_steps > 0) {
        if (micros() - last_step_time >= STEP_INTERVAL_US) {
            
            // Adım Sinyali At
            digitalWrite(stepPin, HIGH);
            delayMicroseconds(300); 
            digitalWrite(stepPin, LOW);
            delayMicroseconds(300); 
            
            remaining_steps--;        
            last_step_time = micros(); 
        }
    }
}
