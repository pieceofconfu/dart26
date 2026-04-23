#include <SPI.h>
#include <mcp2515.h>

struct can_frame canMsg;
MCP2515 mcp2515(10);  // CS pini 10

const int pwmPin = 9;
const int potPin = A0;

bool lazerDurumu = false;

// --- Filtre ayarları ---
const int FILTRE_SAYISI = 2;  // X adet mesaj görmeden açmasın
int sayac = 0;

// --- FAILSAFE / TIMEOUT ---
const unsigned long canTimeoutMs = 300;   // 0.3s mesaj gelmezse lazeri kes (ihtiyaca göre 200-1000 arası ayarla)
unsigned long lastOnMsgMs = 0;            // en son "1" mesajını aldığımız zaman

void lazerKapat(const char* sebep) {
  if (lazerDurumu || sayac != 0) {
    lazerDurumu = false;
    sayac = 0;
    analogWrite(pwmPin, 0);
    Serial.print("Lazer KAPALI (");
    Serial.print(sebep);
    Serial.println(")");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(pwmPin, OUTPUT);
  analogWrite(pwmPin, 0);

  mcp2515.reset();
  mcp2515.setBitrate(CAN_125KBPS);  // 8MHz kristal varsayımı
  mcp2515.setNormalMode();

  Serial.println("CAN alıcı baslatildi.");
}

void loop() {
  // CAN mesajı varsa oku
  if (mcp2515.readMessage(&canMsg) == MCP2515::ERROR_OK) {

    if (canMsg.can_id == 0x124) {  // Sadece ID’si 0x124 olan mesajlar

      uint8_t cmd = canMsg.data[0];

      if (cmd == 1) {
        // "1" mesajı keep-alive sayılır → timeout sıfırlanır
        lastOnMsgMs = millis();

        sayac++;
        Serial.print("Onay sayisi: ");
        Serial.println(sayac);

        if (sayac >= FILTRE_SAYISI && !lazerDurumu) {
          lazerDurumu = true;
          Serial.println("Lazer ACIK (filtre gecti)");
        }
      }
      else if (cmd == 0) {
        lazerKapat("CAN cmd=0");
      }
      // cmd başka bir şeyse görmezden gel
    }
  }

  // --- TIMEOUT KONTROLÜ ---
  // Lazer açıksa ve belirli süre "1" mesajı gelmediyse kapat
  if (lazerDurumu) {
    if (millis() - lastOnMsgMs > canTimeoutMs) {
      lazerKapat("CAN timeout");
    }
  }

  // Pot değeriyle PWM kontrolü
  if (lazerDurumu) {
    int potDeger = analogRead(potPin);           // 0–1023
    int pwmDeger = map(potDeger, 0, 1023, 0, 255);
    analogWrite(pwmPin, pwmDeger);
    Serial.print("PWM: ");
    Serial.println(pwmDeger);
  } else {
    analogWrite(pwmPin, 0);
  }
}
