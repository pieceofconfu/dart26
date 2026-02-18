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

void setup() {
  Serial.begin(115200);
  pinMode(pwmPin, OUTPUT);
  mcp2515.reset();
  mcp2515.setBitrate(CAN_125KBPS);  // 8MHz kristal varsayımı
  mcp2515.setNormalMode();

  Serial.println("CAN alıcı başlatıldı.");
}

void loop() {
  // CAN mesajı varsa oku
  if (mcp2515.readMessage(&canMsg) == MCP2515::ERROR_OK) {
    if (canMsg.can_id == 0x124) {  // Sadece ID’si 0x124 olan mesajlar
      if (canMsg.data[0] == 1) {
        sayac++; // her doğru mesajda sayaç artıyor
        Serial.print("Onay sayısı: ");
        Serial.println(sayac);

        if (sayac >= FILTRE_SAYISI) {
          lazerDurumu = true;
          Serial.println("Lazer AÇIK (filtre geçti)");
        }
      } 
      else if (canMsg.data[0] == 0) {
        lazerDurumu = false;
        sayac = 0;  // sıfırlandı
        Serial.println("Lazer kapalı (sayaç sıfırlandı)");
      }
    }
  }

  // Pot değeriyle PWM kontrolü
  if (lazerDurumu) {
    int potDeger = analogRead(potPin);           // 0–1023
    int pwmDeger = map(potDeger, 0, 1023, 0, 255);
    analogWrite(pwmPin, pwmDeger);               // PWM çıkışı
    Serial.print("PWM: ");
    Serial.println(pwmDeger);
  } else {
    analogWrite(pwmPin, 0);  // Lazer kapalı
  }
}
