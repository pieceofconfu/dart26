#include <SPI.h>
#include <mcp2515.h>
#include <math.h>

// Adım Motoru Pinleri
const int dirPin = 8;
const int stepPin = 9;

// CAN Bus
MCP2515 mcp2515(10);
struct can_frame canMsg;

// -------------------- İVME AYARLARI (BURAYI AYARLA) --------------------
// En hızlı interval (küçük = hızlı). Senin 50/50 pulse yüzünden teorik limit ~100us.
// O yüzden min 120-200us aralığı mantıklı.
static const uint32_t MIN_INTERVAL_US = 25;   // max hız (daha hızlı istersen 110-120)
static const uint32_t MAX_INTERVAL_US = 2000;  // min hız (yavaş başlangıç için)

// Interval değişim hızı (ivme). Daha büyük = daha hızlı hızlanır/yavaşlar.
static const float ACCEL_INTERVAL_US_PER_S = 100000.0f; 
// örn: 8000 => interval saniyede 8000us değişir. (2000us -> 120us ~0.235s)

// Hata büyüdükçe daha hızlı gitsin diye basit bir harita (sadece "hız isteği")
static const int16_t ERROR_FOR_MAX_SPEED = 25; // hata >= 400 step ise max hıza yaklaş

// ----------------------------------------------------------------------

volatile long remaining_steps = 0;
unsigned long last_step_time = 0;

// Rampalı interval
uint32_t cur_interval_us = MAX_INTERVAL_US;
uint32_t target_interval_us = MAX_INTERVAL_US;
uint32_t last_ramp_update_us = 0;

static inline uint32_t mapErrorToInterval(int16_t eabs) {
  // eabs: 0..ERROR_FOR_MAX_SPEED üstünde doygun
  if (eabs <= 0) return MAX_INTERVAL_US;
  if (eabs >= ERROR_FOR_MAX_SPEED) return MIN_INTERVAL_US;

  // Lineer map: büyük hata => küçük interval
  // interval = MAX - (eabs/ERR)*(MAX-MIN)
  uint32_t span = (MAX_INTERVAL_US - MIN_INTERVAL_US);
  uint32_t dec  = (uint32_t)(( (uint32_t)eabs * span ) / (uint32_t)ERROR_FOR_MAX_SPEED);
  return (MAX_INTERVAL_US - dec);
}

void setup() {
  Serial.begin(115200);

  pinMode(dirPin, OUTPUT);
  pinMode(stepPin, OUTPUT);
  digitalWrite(stepPin, LOW);

  mcp2515.reset();
  mcp2515.setBitrate(CAN_125KBPS);
  mcp2515.setNormalMode();

  last_ramp_update_us = micros();

  Serial.println(F("Arduino X-Ekseni Hazir - ADIM KOMUT + IVME RAMPASI"));
}

void loop() {
  const uint32_t now = micros();

  // --- 1) CAN oku ---
  if (mcp2515.readMessage(&canMsg) == MCP2515::ERROR_OK) {
    if (canMsg.can_id == 0x123 && canMsg.can_dlc >= 2) {

      int16_t donme_degeri_signed = ((int16_t)canMsg.data[0] << 8) | canMsg.data[1];

      if (donme_degeri_signed == 0) {
        remaining_steps = 0;
        // hedefi yavaşa çek (rampa ile duracak)
        target_interval_us = MAX_INTERVAL_US;
      } else {
        if (donme_degeri_signed > 0) digitalWrite(dirPin, LOW);
        else                        digitalWrite(dirPin, HIGH);

        remaining_steps = (long)abs(donme_degeri_signed);

        // Hata büyüklüğüne göre hedef hızı seç
        target_interval_us = mapErrorToInterval((int16_t)abs(donme_degeri_signed));
      }

      // İstersen log:
      // Serial.print(F("cmd=")); Serial.print(donme_degeri_signed);
      // Serial.print(F(" targetInt=")); Serial.println(target_interval_us);
    }
  }

  // --- 2) IVME RAMPASI: cur_interval_us hedefe yumuşak yaklaşsın ---
  uint32_t dt_us = now - last_ramp_update_us;
  if (dt_us > 0) {
    float dt_s = dt_us * 1e-6f;

    float max_change = ACCEL_INTERVAL_US_PER_S * dt_s; // us
    if (max_change < 1.0f) max_change = 1.0f;

    if (cur_interval_us < target_interval_us) {
      uint32_t inc = (uint32_t)max_change;
      uint32_t newv = cur_interval_us + inc;
      cur_interval_us = (newv > target_interval_us) ? target_interval_us : newv;
    } else if (cur_interval_us > target_interval_us) {
      uint32_t dec = (uint32_t)max_change;
      uint32_t newv = (cur_interval_us > dec) ? (cur_interval_us - dec) : MIN_INTERVAL_US;
      cur_interval_us = (newv < target_interval_us) ? target_interval_us : newv;
    }
    last_ramp_update_us = now;
  }

  // --- 3) STEP üret (senin mantık, sadece interval rampalı) ---
  if (remaining_steps > 0) {
    if ((uint32_t)(now - last_step_time) >= cur_interval_us) {

      digitalWrite(stepPin, HIGH);
      delayMicroseconds(50);
      digitalWrite(stepPin, LOW);
      delayMicroseconds(50);

      remaining_steps--;
      last_step_time = micros();
    }
  } else {
    // adım yoksa hedefi yavaşa çek (dururken de yumuşak)
    target_interval_us = MAX_INTERVAL_US;
  }
}
