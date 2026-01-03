#include <lab-activity-monitor_inferencing.h>
#include <Arduino_LSM9DS1.h>
#include <PDM.h>

// Audio buffer
static const char channels = 1;
static const int frequency = 16000;
short sampleBuffer[512];
volatile int samplesRead;

// Sitting time tracking
unsigned long sittingStartTime = 0;
unsigned long totalSittingTime = 0;
bool currentlySitting = false;
const unsigned long ALERT_THRESHOLD = 30 * 60 * 1000; // 30 minutes

// Inference data
static float features[EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE];
static int feature_ix = 0;

void setup() {
  Serial.begin(115200);
  while (!Serial);
  
  // Initialize IMU
  if (!IMU.begin()) {
    Serial.println("{\"error\":\"IMU initialization failed\"}");
    while (1);
  }
  
  // Initialize Microphone
  PDM.onReceive(onPDMdata);
  if (!PDM.begin(channels, frequency)) {
    Serial.println("{\"error\":\"Microphone initialization failed\"}");
    while (1);
  }
  
  Serial.println("{\"status\":\"ready\",\"message\":\"Lab Activity Monitor Initialized\"}");
  delay(2000);
}

void loop() {
  // Collect sensor data for inference window
  if (feature_ix < EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE) {
    float accel_x = 0, accel_y = 0, accel_z = 0;
    float gyro_x = 0, gyro_y = 0, gyro_z = 0;
    
    // Read IMU
    if (IMU.accelerationAvailable()) {
      IMU.readAcceleration(accel_x, accel_y, accel_z);
    }
    if (IMU.gyroscopeAvailable()) {
      IMU.readGyroscope(gyro_x, gyro_y, gyro_z);
    }
    
    // Calculate audio RMS
    float audioRMS = 0;
    if (samplesRead) {
      for (int i = 0; i < samplesRead; i++) {
        audioRMS += sampleBuffer[i] * sampleBuffer[i];
      }
      audioRMS = sqrt(audioRMS / samplesRead);
      samplesRead = 0;
    }
    
    // Store features
    features[feature_ix++] = accel_x;
    features[feature_ix++] = accel_y;
    features[feature_ix++] = accel_z;
    features[feature_ix++] = gyro_x;
    features[feature_ix++] = gyro_y;
    features[feature_ix++] = gyro_z;
    features[feature_ix++] = audioRMS;
    
    delay(16);
    return;
  }
  
  // Run inference
  feature_ix = 0;
  
  ei_impulse_result_t result = {0};
  signal_t signal;
  signal.total_length = EI_CLASSIFIER_DSP_INPUT_FRAME_SIZE;
  signal.get_data = &get_signal_data;
  
  EI_IMPULSE_ERROR res = run_classifier(&signal, &result, false);
  
  if (res != EI_IMPULSE_OK) {
    return;
  }
  
  // Find predicted class
  float sitting_confidence = 0;
  float standing_confidence = 0;
  String predicted_activity = "";
  float max_confidence = 0;
  
  for (size_t ix = 0; ix < EI_CLASSIFIER_LABEL_COUNT; ix++) {
    if (String(result.classification[ix].label) == "Sitting") {
      sitting_confidence = result.classification[ix].value;
    } else if (String(result.classification[ix].label) == "Standing") {
      standing_confidence = result.classification[ix].value;
    }
    
    if (result.classification[ix].value > max_confidence) {
      max_confidence = result.classification[ix].value;
      predicted_activity = result.classification[ix].label;
    }
  }
  
  // Update sitting time tracking
  bool alert = false;
  if (predicted_activity == "Sitting") {
    if (!currentlySitting) {
      sittingStartTime = millis();
      currentlySitting = true;
    } else {
      totalSittingTime = millis() - sittingStartTime;
      if (totalSittingTime >= ALERT_THRESHOLD) {
        alert = true;
        sittingStartTime = millis(); // Reset to avoid repeated alerts
      }
    }
  } else {
    if (currentlySitting) {
      totalSittingTime = millis() - sittingStartTime;
      currentlySitting = false;
      sittingStartTime = 0;
    }
  }
  
  // Output JSON
  unsigned long sitting_minutes = currentlySitting ? (totalSittingTime / 60000) : 0;
  unsigned long sitting_seconds = currentlySitting ? ((totalSittingTime % 60000) / 1000) : 0;
  
  Serial.print("{");
  Serial.print("\"timestamp\":");
  Serial.print(millis());
  Serial.print(",\"activity\":\"");
  Serial.print(predicted_activity);
  Serial.print("\",\"confidence\":");
  Serial.print(max_confidence * 100, 2);
  Serial.print(",\"sitting_confidence\":");
  Serial.print(sitting_confidence * 100, 2);
  Serial.print(",\"standing_confidence\":");
  Serial.print(standing_confidence * 100, 2);
  Serial.print(",\"sitting_time_min\":");
  Serial.print(sitting_minutes);
  Serial.print(",\"sitting_time_sec\":");
  Serial.print(sitting_seconds);
  Serial.print(",\"alert\":");
  Serial.print(alert ? "true" : "false");
  Serial.println("}");
  
  delay(2000);
}

void onPDMdata() {
  int bytesAvailable = PDM.available();
  PDM.read(sampleBuffer, bytesAvailable);
  samplesRead = bytesAvailable / 2;
}

static int get_signal_data(size_t offset, size_t length, float *out_ptr) {
  memcpy(out_ptr, features + offset, length * sizeof(float));
  return 0;
}