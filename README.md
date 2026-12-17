# dart26

**dart26** is a real-time two-axis (X/Y — Pan/Tilt) autonomous and manual target-tracking control system combining **YOLOv8** computer vision, **ROS 1**, **CAN Bus (MCP2515)**, and **Arduino** stepper motor drivers.

---

## System Architecture

The system is organized into three layers:

1. **Computer Vision & Control Layer (Host PC / Python + ROS 1):** Detects targets from a live camera stream using YOLOv8, converts pixel offsets from the frame center into angular and step deltas using camera FOV and motor step resolution, and publishes commands over ROS. An optional Kivy GUI enables switching between autonomous tracking and serial joystick manual control.
2. **ROS–CAN Bus Bridge & Control Panel (`uno/uno.ino`):** Subscribes to ROS topics via `rosserial`, forwards X/Y/Shot commands onto the CAN Bus, and publishes physical panel button and switch states back to ROS.
3. **Axis Motor Controllers (`eksen_x_erim_yeni.ino`, `eksen_y_erim_yeni.ino`):** Dedicated Arduino nodes listening to their assigned CAN IDs to drive pan and tilt stepper motors via direction and step signals.

```mermaid
flowchart LR
    CAM["Camera (VideoCapture 2)"] --> PY["Python / ROS Node (YOLOv8 / Kivy UI)"]
    JOY["Joystick (Serial /dev/ttyACM0)"] -.->|"Manual Mode (interface_within)"| PY
    PY -->|"ROS: x_pos_topic, y_pos_topic (Int32)"| UNO["Arduino Uno (uno.ino - rosserial 57600)"]
    BTN["Physical Buttons (Pins D5-D9)"] --> UNO
    UNO -->|"ROS: button_data*, new_*_pos_topic"| PY
    UNO -->|"CAN 0x123 (X) - 125 kbps"| AX["Arduino X Axis (eksen_x_erim_yeni.ino)"]
    UNO -->|"CAN 0x122 (Y) - 125 kbps"| AY["Arduino Y Axis (eksen_y_erim_yeni.ino)"]
    UNO -->|"CAN 0x124 (Shot) - 125 kbps"| SHOT["Firing / Trigger Unit (External Receiver)"]
    AX --> MX["X Stepper Motor"]
    AY --> MY["Y Stepper Motor"]
```

---

## Repository Structure

| File | Platform / Language | Responsibility |
| :--- | :--- | :--- |
| `abovsade.py` | Python (ROS, OpenCV, Ultralytics) | Baseline unfiltered autonomous tracker performing direct pixel → degree → step conversion. |
| `abovpid.py` | Python (ROS, OpenCV, Ultralytics) | Autonomous tracker applying PD (Proportional-Derivative) control on step error to dampen oscillation. |
| `abov.py` | Python (ROS, OpenCV, Ultralytics) | Autonomous tracker featuring an OpenCV Kalman Filter, aggressiveness gain (`K_A`), and Y-axis dead band. |
| `interface_within` | Python (Kivy, ROS, PySerial, Ultralytics) | Hybrid GUI application with live camera feed, crosshair overlay, autonomous/manual switching, and serial joystick support (extensionless Python script). |
| `uno/uno.ino` | Arduino (C++ / `rosserial` / `mcp2515`) | Central ROS-to-CAN Bus bridge that also reads 5 physical panel inputs and publishes them to ROS. |
| `eksen_x_erim_yeni.ino` | Arduino (C++ / `mcp2515`) | X-axis stepper controller subscribed to CAN ID `0x123`. |
| `eksen_y_erim_yeni.ino` | Arduino (C++ / `mcp2515`) | Y-axis stepper controller subscribed to CAN ID `0x122`. |

---

## Comparison of Python Tracking Scripts

All Python tracking nodes mirror the incoming camera frame horizontally (`cv2.flip(frame, 1)`), track the first detected bounding box (`boxes[0]`), and convert angles using `1600 steps / 360°` (`≈ 4.4444 steps/degree`).

| Feature | `abovsade.py` | `abovpid.py` | `abov.py` | `interface_within` |
| :--- | :--- | :--- | :--- | :--- |
| **Control Law** | Direct proportional | PD (`KP=0.1875`, `KD=0.375`) | Kalman Filter (`Q=0.001`, `R=0.04`) + `K_A=1.65` | Autonomous (direct) + Manual (Joystick) |
| **Horizontal / Vertical FOV** | `25.0°` / `8.0°` | `30.0°` / `10.0°` | `25.0°` / `8.0°` | `25.0°` / `8.0°` |
| **Dead Band** | None | None | `0.20°` on Y axis | None |
| **Interface** | OpenCV window | OpenCV window | OpenCV window | Kivy GUI + Crosshair |
| **ROS Node Name** | `yolov8_adim_yayinci` | `yolov8_adim_yayinci` | `yolov8_adim_yayinci` | `yolov8_kivy_hybrid` |
| **Additional ROS Topics** | — | — | `kalman_x_topic`, `kalman_y_topic` (`Float32`) | — |

### `interface_within` (Kivy Hybrid GUI) Details
- **Autonomous Mode (`SISTEMI AC`):** Runs YOLOv8 at 30 FPS to compute target center offsets and publishes step commands on `x_pos_topic` / `y_pos_topic`.
- **Manual Mode (Default):** A background serial thread (`/dev/ttyACM0`, `9600` baud) parses numeric joystick values via regex (`\d+`) and converts them to signed integer step commands via `(raw_value - 50) / 10`.
- **Stage Buttons:** `ASAMA 1`, `ASAMA 2`, and `ASAMA 3` buttons are laid out in the right panel as placeholders for future mission-stage bindings.

---

## Communication Protocols & Hardware Pinout

### ROS Topics

| Topic | Message Type | Direction (relative to `uno/uno.ino`) | Description |
| :--- | :--- | :--- | :--- |
| `x_pos_topic` | `std_msgs/Int32` | Subscribe | Signed X-axis step delta command |
| `y_pos_topic` | `std_msgs/Int32` | Subscribe | Signed Y-axis step delta command |
| `shot_topic` | `std_msgs/Int32` | Subscribe | Firing / trigger command |
| `new_x_pos_topic` | `std_msgs/Int32` | Publish | Feedback echo of received X step value |
| `new_y_pos_topic` | `std_msgs/Int32` | Publish | Feedback echo of received Y step value |
| `kalman_x_topic` / `kalman_y_topic` | `std_msgs/Float32` | Published by Python (`abov.py`) | Kalman-filtered X/Y angular errors |
| `button_data` | `std_msgs/Int32` | Publish | Pin D8 (Emergency) sends `3` on rising edge |
| `button_data_1` | `std_msgs/Int32` | Publish | Pin D5 (Top-right) sends `10` on rising edge |
| `button_data_2` | `std_msgs/Int32` | Publish | Pin D6 (Top-center) sends `20` on rising edge |
| `button_data_3` | `std_msgs/Int32` | Publish | Pin D7 (Top-left) sends `30` on rising edge |
| `button_data_4` | `std_msgs/Int32` | Publish | Pin D9 (Key switch) sends `40` on rising edge, `50` on falling edge |

### CAN Bus Protocol (`125 kbps`)

| CAN ID | Length (DLC) | Data Format | Description |
| :--- | :--- | :--- | :--- |
| `0x123` | `2` bytes | Big-endian signed `int16_t` | X-axis step command (`+`: Left / `LOW`, `-`: Right / `HIGH`, `0`: Stop) |
| `0x122` | `2` bytes | Big-endian signed `int16_t` | Y-axis step command (`+`: Up / `LOW`, `-`: Down / `HIGH`, `0`: Stop) |
| `0x124` | `1` byte | `uint8_t` (`shot & 0xFF`) | Firing / trigger command |

### Arduino Pinout

| Board / Sketch | Pin | Function |
| :--- | :--- | :--- |
| **`uno/uno.ino`** | `D5`, `D6`, `D7`, `D8`, `D9` | Top-right, top-center, top-left, emergency, and switch inputs (`INPUT_PULLUP`) |
| **`uno/uno.ino`** | `D10` (+ SPI) | MCP2515 CAN Bus module CS pin |
| **`eksen_x_erim_yeni.ino`** / **`eksen_y_erim_yeni.ino`** | `D8` | Stepper driver direction pin (`dirPin`) |
| **`eksen_x_erim_yeni.ino`** / **`eksen_y_erim_yeni.ino`** | `D9` | Stepper driver step pulse pin (`stepPin`) |
| **`eksen_x_erim_yeni.ino`** / **`eksen_y_erim_yeni.ino`** | `D10` (+ SPI) | MCP2515 CAN Bus module CS pin |

---

## Requirements

### Host PC (Ubuntu / ROS 1)
- **ROS 1** (e.g., ROS Noetic) and `rosserial_python`
- **Python 3** packages:
  - `opencv-python`
  - `ultralytics` (YOLOv8)
  - `numpy`
  - `rospy` / `std_msgs`
  - `kivy` and `pyserial` (for `interface_within` only)
- Trained YOLOv8 weights file (`best.pt`)

### Arduino Side
- `rosserial_arduino` (`ros.h`, `std_msgs/Int32.h`) — for `uno/uno.ino`
- `autowp/arduino-mcp2515` (`mcp2515.h`) and built-in `SPI.h` — for all `.ino` sketches

---

## Setup & Running

### 1. Configure Paths and Hardware Indices
Update the following constants in the Python script you plan to run:
- `MODEL_YOLU`: Default `/home/merve/Music/best.pt`
- `LOGO_YOLU` (`interface_within`): Default `/home/merve/Music/logo.png`
- `cv2.VideoCapture(2)`: Connected camera device index (`0`, `1`, `2`, etc.)
- `SERI_PORT` (`interface_within`): Joystick serial port (default `/dev/ttyACM0`)

### 2. Flash the Arduino Boards
- Central bridge Arduino: `uno/uno.ino`
- Horizontal axis driver Arduino: `eksen_x_erim_yeni.ino`
- Vertical axis driver Arduino: `eksen_y_erim_yeni.ino`

### 3. Launch ROS and the Tracking Node

1. **Start ROS Master:**
   ```bash
   roscore
   ```
2. **Start `rosserial` for the bridge Arduino** (adjust the port to match your device):
   ```bash
   rosrun rosserial_python serial_node.py _port:=/dev/ttyUSB0 _baud:=57600
   ```
3. **Run the desired tracking script or Kivy hybrid GUI:**
   ```bash
   # Baseline direct tracker
   python3 abovsade.py

   # PD-controlled tracker
   python3 abovpid.py

   # Kalman-filtered tracker
   python3 abov.py

   # Kivy hybrid (Autonomous / Manual) GUI
   python3 interface_within
   ```

In OpenCV-based scripts, press **`q`** while the preview window is focused to exit.

---

## Known Notes & Improvement Ideas

- **Model weights excluded from Git:** `best.pt` and `logo.png` must be stored locally or configured via relative paths/environment variables.
- **File extension:** Renaming `interface_within` to `interface_within.py` would make IDE and tooling discovery cleaner.
- **Duplicate Kalman predict call (`abov.py`):** `kalman_filter.predict()` is called twice consecutively inside the main loop (lines 99–100); consolidating to a single call will keep filter dynamics consistent.
- **Stepper pulse timing (`eksen_x_erim_yeni.ino` / `eksen_y_erim_yeni.ino`):** `STEP_INTERVAL_US` is set to `500`, while each pulse includes `600 µs` (`2 × delayMicroseconds(300)`), resulting in an effective step period of ~`1100 µs` (~900 steps/sec).
- **External trigger receiver:** `uno/uno.ino` transmits `shot_topic` payloads on CAN ID `0x124`, while the corresponding receiver firmware is maintained separately outside this repository.
