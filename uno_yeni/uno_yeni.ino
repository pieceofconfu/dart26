#include <micro_ros_arduino.h>
#include <stdio.h>
#include <rcl/rcl.h>
#include <rcl/error_handling.h>
#include <rclc/rclc.h>
#include <rclc/executor.h>
#include <std_msgs/msg/int32.h>
#include <SPI.h>
#include <mcp2515.h>

// ROS2 Nesneleri
rcl_node_t node;
rclc_support_t support;
rcl_allocator_t allocator;
rclc_executor_t executor;

// Publisherlar
rcl_publisher_t pub_x, pub_y, pub_btn, pub_btn1, pub_btn2, pub_btn3, pub_btn4;
std_msgs__msg__Int32 msg_x, msg_y, msg_btn, msg_btn1, msg_btn2, msg_btn3, msg_btn4;

// Subscriberlar
rcl_subscription_t sub_x, sub_y, sub_shot;
std_msgs__msg__Int32 msg_sub_x, msg_sub_y, msg_sub_shot;

int received_x = 0, received_y = 0, received_shot = 0;

// CAN BUS Ayarları
MCP2515 mcp2515(10);
struct can_frame canMsgX, canMsgY, canMsgShot;
int canStep = 0;
unsigned long lastCanTime_us = 0;

// Pinler
const int buttonPins[] = {8, 5, 6, 7, 9}; // Acil, SağÜst, OrtaÜst, SolÜst, Anahtar
int lastStates[5] = {1, 1, 1, 1, 1};

// Callback Fonksiyonları
void callback_x(const void * msgin) {
  const std_msgs__msg__Int32 * msg = (const std_msgs__msg__Int32 *)msgin;
  received_x = msg->data;
}
void callback_y(const void * msgin) {
  const std_msgs__msg__Int32 * msg = (const std_msgs__msg__Int32 *)msgin;
  received_y = msg->data;
}
void callback_shot(const void * msgin) {
  const std_msgs__msg__Int32 * msg = (const std_msgs__msg__Int32 *)msgin;
  received_shot = msg->data;
}

void setup() {
  set_microros_transports(); // USB üzerinden haberleşme
  
  for(int i=0; i<5; i++) pinMode(buttonPins[i], INPUT_PULLUP);

  mcp2515.reset();
  mcp2515.setBitrate(CAN_125KBPS);
  mcp2515.setNormalMode();

  allocator = rcl_get_default_allocator();
  rclc_support_init(&support, 0, NULL, &allocator);
  rclc_node_init_default(&node, "arduino_node", "", &support);

  // Publisher kurulumları
  rclc_publisher_init_default(&pub_x, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "new_x_pos_topic");
  rclc_publisher_init_default(&pub_y, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "new_y_pos_topic");
  rclc_publisher_init_default(&pub_btn, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "button_data");
  // ... Diğer butonlar da benzer şekilde init edilecek ...

  // Subscriber kurulumları
  rclc_subscription_init_default(&sub_x, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "x_pos_topic");
  rclc_subscription_init_default(&sub_y, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "y_pos_topic");
  rclc_subscription_init_default(&sub_shot, &node, ROSIDL_GET_MSG_TYPE_SUPPORT(std_msgs, msg, Int32), "shot_topic");

  rclc_executor_init(&executor, &support.context, 3, &allocator);
  rclc_executor_add_subscription(&executor, &sub_x, &msg_sub_x, &callback_x, ON_NEW_DATA);
  rclc_executor_add_subscription(&executor, &sub_y, &msg_sub_y, &callback_y, ON_NEW_DATA);
  rclc_executor_add_subscription(&executor, &sub_shot, &msg_sub_shot, &callback_shot, ON_NEW_DATA);
}

void loop() {
  rclc_executor_spin_some(&executor, RCL_MS_TO_NS(10));
  
  // Buton kontrol ve publish mantığı (ROS1 ile aynı logic)
  int b = digitalRead(buttonPins[0]);
  if (b == HIGH && lastStates[0] == LOW) {
    msg_btn.data = 3;
    rcl_publish(&pub_btn, &msg_btn, NULL);
  }
  lastStates[0] = b;

  // CAN Gönderimi
  processCan(received_x, received_y, received_shot);
}

void processCan(int x, int y, int shot) {
  unsigned long now = micros();
  if (now - lastCanTime_us < 2000) return;
  lastCanTime_us = now;

  if (canStep == 0) {
    canMsgX.can_id = 0x123; canMsgX.can_dlc = 2;
    canMsgX.data[0] = (x >> 8) & 0xFF; canMsgX.data[1] = x & 0xFF;
    mcp2515.sendMessage(&canMsgX);
    canStep = 1;
  } else if (canStep == 1) {
    canMsgY.can_id = 0x122; canMsgY.can_dlc = 2;
    canMsgY.data[0] = (y >> 8) & 0xFF; canMsgY.data[1] = y & 0xFF;
    mcp2515.sendMessage(&canMsgY);
    canStep = 2;
  } else {
    canMsgShot.can_id = 0x124; canMsgShot.can_dlc = 1;
    canMsgShot.data[0] = shot & 0xFF;
    mcp2515.sendMessage(&canMsgShot);
    canStep = 0;
  }
}
