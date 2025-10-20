// #define USE_USBCON  // Eğer Leonardo / Micro / Due kullanıyorsan bu satırı AKTİF ET
#include <ros.h>
#include <std_msgs/Int32.h>
#include <SPI.h>
#include <mcp2515.h>

// ROS NodeHandle ve mesajlar
ros::NodeHandle nh;
std_msgs::Int32 x_msg, y_msg, shot_msg;
std_msgs::Int32 button_msg, button1_msg, button2_msg, button3_msg, button4_msg;

// Gelen veriler
int received_x = 0;
int received_y = 0;
int received_shot = 0;

// Buton pinleri
const int buttonPin = 8;   // acil
const int button1Pin = 5;  // sağüst
const int button2Pin = 6;  // ortaüst
const int button3Pin = 7;  // solüst
const int button4Pin = 9;  // anahtar

int buttonState = 1, button1State = 0, button2State = 0, button3State = 0, button4State = 1;
int lastButtonState = 1, lastButton1State = 1, lastButton2State = 1, lastButton3State = 1, lastButton4State = 1;

// Callback fonksiyonları
void xCallback(const std_msgs::Int32& msg) {
  received_x = msg.data;
}
void yCallback(const std_msgs::Int32& msg) {
  received_y = msg.data;
}
void shotCallback(const std_msgs::Int32& msg) {
  received_shot = msg.data;
}

// ROS Publisher ve Subscriber
ros::Publisher pub_x("new_x_pos_topic", &x_msg);
ros::Publisher pub_y("new_y_pos_topic", &y_msg);
ros::Publisher pub_button("button_data", &button_msg);
ros::Publisher pub_button_1("button_data_1", &button1_msg);
ros::Publisher pub_button_2("button_data_2", &button2_msg);
ros::Publisher pub_button_3("button_data_3", &button3_msg);
ros::Publisher pub_button_4("button_data_4", &button4_msg);

ros::Subscriber<std_msgs::Int32> sub_x("x_pos_topic", &xCallback);
ros::Subscriber<std_msgs::Int32> sub_y("y_pos_topic", &yCallback);
ros::Subscriber<std_msgs::Int32> sub_shot("shot_topic", &shotCallback);

// CAN Bus tanımları
struct can_frame canMsg1;
struct can_frame canMsg2;
struct can_frame canMsg3;

MCP2515 mcp2515(10);  // CS pini 10 (gerekirse değiştir)

void sendCanMessages(int x, int y, int shot) {
  // CAN Mesajı 1 (X)
  canMsg1.can_id  = 0x123;
  canMsg1.can_dlc = 2;
  canMsg1.data[0] = (x >> 8) & 0xFF;
  canMsg1.data[1] = x & 0xFF;
  mcp2515.sendMessage(&canMsg1);
  delay(10);

  // CAN Mesajı 2 (Y)
  canMsg2.can_id  = 0x122;
  canMsg2.can_dlc = 2;
  canMsg2.data[0] = (y >> 8) & 0xFF;
  canMsg2.data[1] = y & 0xFF;
  mcp2515.sendMessage(&canMsg2);
  delay(10);

  // CAN Mesajı 3 (Shot)
  canMsg3.can_id  = 0x124;
  canMsg3.can_dlc = 1;
  canMsg3.data[0] = shot & 0xFF;
  mcp2515.sendMessage(&canMsg3);
}

void setup() {
  nh.getHardware()->setBaud(57600);  // ROS bağlantı hızı — Serial.begin() kullanma!

  pinMode(buttonPin, INPUT_PULLUP);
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

void loop() {
  buttonState = digitalRead(buttonPin);
  button1State = digitalRead(button1Pin);
  button2State = digitalRead(button2Pin);
  button3State = digitalRead(button3Pin);
  button4State = digitalRead(button4Pin);

  if (buttonState == HIGH && lastButtonState == LOW) {
    button_msg.data = 3;
    pub_button.publish(&button_msg);
  }
  if (button1State == HIGH && lastButton1State == LOW) {
    button1_msg.data = 10;
    pub_button_1.publish(&button1_msg);
  }
  if (button2State == HIGH && lastButton2State == LOW) {
    button2_msg.data = 20;
    pub_button_2.publish(&button2_msg);
  }
  if (button3State == HIGH && lastButton3State == LOW) {
    button3_msg.data = 30;
    pub_button_3.publish(&button3_msg);
  }
  if (button4State == HIGH && lastButton4State == LOW) {
    button4_msg.data = 40;
    pub_button_4.publish(&button4_msg);
  }
  if (button4State == LOW && lastButton4State == HIGH) {
    button4_msg.data = 50;
    pub_button_4.publish(&button4_msg);
  }

  lastButtonState = buttonState;
  lastButton1State = button1State;
  lastButton2State = button2State;
  lastButton3State = button3State;
  lastButton4State = button4State;

  x_msg.data = received_x;
  y_msg.data = received_y;
  shot_msg.data = received_shot;

  sendCanMessages(received_x, received_y, received_shot);

  pub_x.publish(&x_msg);
  pub_y.publish(&y_msg);

  nh.spinOnce();
  delay(20);
}
