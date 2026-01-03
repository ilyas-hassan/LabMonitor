# Lab Activity Monitor - IoT Workspace Monitoring System

Arduino-based workspace monitoring system using Edge Impulse machine learning for occupancy detection.

## Hardware Used
- Arduino Nano 33 BLE Sense (or your specific board)
- Motion/PIR sensors
- USB cable for programming

## Installation Instructions

### 1. Install Arduino IDE
Download from: https://www.arduino.cc/en/software

### 2. Install Required Libraries
Open Arduino IDE → Sketch → Include Library → Manage Libraries

Install the following:
- **PubSubClient** (for MQTT)
- **ArduinoBLE** (if using BLE features)
- Any WiFi library for your Arduino board

### 3. Edge Impulse Model
The Edge Impulse ML model is **already included** in this repository:
- `edge-impulse-sdk/` folder
- `model-parameters/` folder  
- `tflite-model/` folder
- `lab-activity-monitor_inferencing.h` file

**No additional installation needed** - the model is ready to use.

### 4. Configure Settings
Open `lab_activity_monitor.ino` and update if needed:
- WiFi credentials (if using WiFi)
- MQTT broker address (if using MQTT)
- Pin configurations for your sensors

### 5. Compile and Upload

1. Open `lab_activity_monitor.ino` in Arduino IDE
2. Select your board: Tools → Board → (your Arduino model)
3. Select your port: Tools → Port → (your COM/USB port)
4. Click **Verify** (checkmark icon) to compile
5. Click **Upload** (arrow icon) to upload to Arduino
6. Open Serial Monitor (Tools → Serial Monitor) to view output

## Project Files

- `lab_activity_monitor.ino` - Main Arduino sketch
- `edge-impulse-sdk/` - Edge Impulse ML inference library
- `model-parameters/` - ML model configuration
- `tflite-model/` - TensorFlow Lite model files
- `lab-activity-monitor_inferencing.h` - Inference header
- `dashboard.py` - Python dashboard for visualization (optional)
- `activity_log_*.csv` - Sample sensor data

## Testing the ML Model

Once uploaded:
1. Open Serial Monitor (set baud rate to 115200)
2. Move in front of the sensor
3. Watch the ML model classify occupancy in real-time
4. Output shows inference results and confidence scores

## Dashboard (Optional)

To run the Python dashboard:
```bash
python dashboard.py
```

Requirements:
- Python 3.x
- Install: `pip install paho-mqtt matplotlib` (or requirements listed in dashboard.py)

## Troubleshooting

**Compilation errors:**
- Make sure all required libraries are installed
- Verify board selection matches your Arduino

**Upload fails:**
- Check correct port is selected
- Ensure Arduino is connected via USB
- Try pressing reset button before upload

**Model not running:**
- Check Serial Monitor for error messages
- Verify sensor connections
- Ensure model files are in correct location

## Project Details

- **ML Platform:** Edge Impulse
- **Communication:** MQTT protocol with Mosquitto broker
- **Inference:** On-device TensorFlow Lite model
- **Sensors:** Motion detection for occupancy classification

