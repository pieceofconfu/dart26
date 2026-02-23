#define USE_USBCON  // Leonardo / Micro / Due için gerekliyse aktif kalsın
#include <ros.h>
#include <std_msgs/Int32.h>
#include <SPI.h>
#include <mcp2515.h>

// ==================== ROS TANIMLAMALARI ====================
ros::NodeHandle nh;

std_msgs::Int32 x_msg, y_msg;
std_msgs::Int32 button_msg, button1_msg, button2_msg, button3_msg, button4_msg;

volatile int received_x = 0;
volatile int received_y = 0;
volatile int received_shot = 0;

// Callback'ler
void xCallback(const std_msgs::Int32& msg) { received_x = msg.data; }
void yCallback(const std_msgs::Int32& msg) { received_y = msg.data; }
void shotCallback(const std_msgs::Int32& msg) { received_shot = msg.data; }

// Publisher / Subscriber
ros::Publisher pub_x("new_x_pos_topic", &x_msg);
ros::Publisher pub_y("new_y_pos_topic", &y_msg);
ros::Publisher pub_button   ("button_data",   &button_msg);
ros::Publisher pub_button_1 ("button_data_1", &button1_msg);
ros::Publisher pub_button_2 ("button_data_2", &button2_msg);
ros::Publisher pub_button_3 ("button_data_3", &button3_msg);
ros::Publisher pub_button_4 ("button_data_4", &button4_msg);

ros::Subscriber<std_msgs::Int32> sub_x("x_pos_topic", &xCallback);
ros::Subscriber<std_msgs::Int32> sub_y("y_pos_topic", &yCallback);
ros::Subscriber<std_msgs::Int32> sub_shot("shot_topic", &shotCallback);

// ==================== PİNLER VE DEĞİŞKENLER ====================
const int buttonPin  = 8;  // Acil
const int button1Pin = 5;  // Sağ Üst
const int button2Pin = 6;  // Orta Üst
const int button3Pin = 7;  // Sol Üst
const int button4Pin = 9;  // Anahtar

int lastButtonState = 1, lastButton1State = 1, lastButton2State = 1, lastButton3State = 1, lastButton4State = 1;

// ==================== CAN BUS AYARLARI ====================
struct can_frame canMsgX, canMsgY, canMsgShot;
MCP2515 mcp2515(10); 

static unsigned long lastCanTime_us = 0;
static int canStep = 0;

// ROS Yayın periyodu (ms)
unsigned long lastRosPubTime = 0;
const unsigned int ROS_PUB_INTERVAL = 50; // 20Hz hızında geri bildirim

// ==================== CAN GÖNDERİM FONKSİYONU ====================
void processCan(int x, int y, int shot) {
  const unsigned long interval_us = 2000; // Mesajlar arası 3ms boşluk
  unsigned long now = micros();

  if (now - lastCanTime_us < interval_us) return;
  lastCanTime_us = now;

  if (canStep == 0) {
    canMsgX.can_id  = 0x123;
    canMsgX.can_dlc = 2;
    canMsgX.data[0] = (x >> 8) & 0xFF;
    canMsgX.data[1] = x & 0xFF;
    mcp2515.sendMessage(&canMsgX);
    canStep = 1;
  }
  else if (canStep == 1) {
    canMsgY.can_id  = 0x122;
    canMsgY.can_dlc = 2;
    canMsgY.data[0] = (y >> 8) & 0xFF;
    canMsgY.data[1] = y & 0xFF;
    mcp2515.sendMessage(&canMsgY);
    canStep = 2;
  }
  else {
    canMsgShot.can_id  = 0x124;
    canMsgShot.can_dlc = 1;
    canMsgShot.data[0] = shot & 0xFF;
    mcp2515.sendMessage(&canMsgShot);
    canStep = 0;
  }
}

// ==================== SETUP ====================
void setup() {
  // rosserial için standart baud hızı. PC tarafıyla aynı olmalı!
  nh.getHardware()->setBaud(57600);

  pinMode(buttonPin,  INPUT_PULLUP);
  pinMode(button1Pin, INPUT_PULLUP);
  pinMode(button2Pin, INPUT_PULLUP);
  pinMode(button3Pin, INPUT_PULLUP);
  pinMode(button4Pin, INPUT_PULLUP);

  mcp2515.reset();
  mcp2515.setBitrate(CAN_125KBPS);
  mcp2515.setNormalMode();

  nh.initNode();
  nh.subscribe(sub_x);
  nh.subscribe(sub_y);
  nh.subscribe(sub_shot);
  nh.advertise(pub_x);
  nh.advertise(pub_y);
  nh.advertise(pub_button);
  nh.advertise(pub_button_1);
  nh.advertise(pub_button_2);
  nh.advertise(pub_button_3);
  nh.advertise(pub_button_4);
}

// ==================== LOOP ====================
void loop() {
  // 1. ROS Spin (En kritik: Mesaj alışverişini yönetir)
  nh.spinOnce();

  // 2. Buton Kontrolü (Sadece kenar değişiminde publish yapar)
  int b  = digitalRead(buttonPin);
  int b1 = digitalRead(button1Pin);
  int b2 = digitalRead(button2Pin);
  int b3 = digitalRead(button3Pin);
  int b4 = digitalRead(button4Pin);

  if (b == HIGH && lastButtonState == LOW) { button_msg.data = 3; pub_button.publish(&button_msg); }
  if (b1 == HIGH && lastButton1State == LOW) { button1_msg.data = 10; pub_button_1.publish(&button1_msg); }
  if (b2 == HIGH && lastButton2State == LOW) { button2_msg.data = 20; pub_button_2.publish(&button2_msg); }
  if (b3 == HIGH && lastButton3State == LOW) { button3_msg.data = 30; pub_button_3.publish(&button3_msg); }

  if (b4 != lastButton4State) { // Anahtar durumu değiştiyse
    button4_msg.data = (b4 == HIGH) ? 40 : 50;
    pub_button_4.publish(&button4_msg);
  }

  lastButtonState  = b;
  lastButton1State = b1;
  lastButton2State = b2;
  lastButton3State = b3;
  lastButton4State = b4;

  // 3. ROS Geri Bildirim Yayınla (Checksum hatasını önlemek için zaman ayarlı)
  unsigned long currentMillis = millis();
  if (currentMillis - lastRosPubTime >= ROS_PUB_INTERVAL) {
    lastRosPubTime = currentMillis;
    
    x_msg.data = received_x;
    y_msg.data = received_y;
    pub_x.publish(&x_msg);
    pub_y.publish(&y_msg);
  }

  // 4. CAN Mesajlarını Gönder (3ms aralıklarla non-blocking)
  processCan(received_x, received_y, received_shot);
}
