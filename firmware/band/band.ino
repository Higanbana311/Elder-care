// VÒNG TAY ELDERCARE: mạch nRF52840 SuperMini + MAX30102 (nhịp tim, SpO2) + MPU6050 (gia tốc) + nút SOS
// Tài liệu: techstack §3.5, LLD §2.8 (bảng đặc tính Bluetooth), CR-05.
//
// Cách đọc file: 1. Cài đặt → 2. setup() và loop() → các phần 3–8, mỗi phần lo một việc:
//   3. Bluetooth · 4. Nhịp tim, SpO2, đang đeo · 5. Phát hiện ngã · 6. Nút SOS, tắt vòng · 7. Pin · 8. Chống treo
//
// Cách nạp: Arduino IDE 2.3.x, lõi "Adafruit nRF52" 1.7.x, board "Nordic nRF52840 DK" (SoftDevice S140 6.1.1),
//   thư viện "SparkFun MAX3010x Pulse and Proximity Sensor Library" 1.1.x. Chọn board DK vì số chân của nó = P0.xx in trên mạch.
//   Mở Serial Monitor 115200 lúc khởi động: phải thấy "fall self-test: PASS".

// ==================== 1. CÀI ĐẶT ====================

// Mã vòng = wearables.code in trên hộp = tên Bluetooth. Mỗi vòng một mã: đổi dòng dưới rồi nạp lại qua USB-C.
#define BAND_CODE "EC-0001"

#include <algorithm>         // std::sort
#include <bluefruit.h>       // Bluetooth
#include <Wire.h>            // I2C: hai dây SDA, SCL nối với 2 cảm biến
#include "MAX30105.h"        // SparkFun: dùng chung cho MAX30102
#include "spo2_algorithm.h"  // SparkFun: thuật toán Maxim tính nhịp tim và SpO2
#include "fall.h"            // thuật toán phát hiện ngã

// Chân nối dây (số chân = P0.xx in trên mạch)
const uint8_t PIN_SDA          = 17;
const uint8_t PIN_SCL          = 20;
const uint8_t PIN_BUTTON       = 22;  // nút SOS, nối xuống GND: bấm = LOW, thả = HIGH
const uint8_t PIN_SENSOR_POWER = 13;  // HIGH = cấp điện cho 2 cảm biến
const uint8_t PIN_LED          = 15;

// Nhịp tim, SpO2, đang đeo
const int      SAMPLE_COUNT      = 100;    // thuật toán Maxim cần 100 mẫu = 4 giây
const int      SAMPLES_PER_CALC  = 25;     // có thêm 25 mẫu mới (1 giây) thì tính lại
const uint32_t WORN_IR           = 50000;  // hồng ngoại dội lại trên mức này = đang áp vào da
const uint32_t WORN_SETTLE_MS    = 5000;   // 5 giây đầu sau khi đeo số đo còn sai (vd 214) nên bỏ qua
const uint32_t SENSOR_SILENT_MS  = 2000;   // cảm biến im quá 2 giây = vừa mất điện, phải cài lại
const int      KEEP_RESULTS      = 9;      // giữ 9 kết quả gần nhất, gửi đi số giữa để loại số nhiễu
const int      MIN_RESULTS       = 5;      // có ít nhất 5 kết quả mới tin
const uint32_t RESULT_EXPIRES_MS = 5000;   // 5 giây không có kết quả mới thì số cũ hết giá trị

// Phát hiện ngã (ngưỡng rơi và va chạm nằm trong fall.h)
const uint32_t MOTION_EVERY_MS = 20;     // đọc gia tốc 50 lần / giây
const uint32_t FALL_COOLDOWN   = 30000;  // báo ngã xong thì 30 giây sau mới báo tiếp
const uint32_t FALL_WORN_GRACE = 10000;  // D-60: tháo vòng (hoặc vòng lệch khỏi da) chưa quá 10 giây vẫn báo ngã

// Nút SOS
const uint32_t SOS_HOLD_MS         = 3000;  // CFG-12: giữ 3 giây = SOS
const int      POWER_OFF_TAPS      = 5;     // bấm nhanh 5 lần...
const uint32_t POWER_OFF_WINDOW_MS = 3000;  // ...trong 3 giây = tắt vòng
const uint32_t TAP_MIN_MS          = 40;    // ngắn hơn là nút bị rung, không phải người bấm
const uint32_t TAP_MAX_MS          = 600;   // dài hơn không còn là bấm nhanh

// Pin
const uint32_t BATTERY_EVERY_MS = 60000;
const uint32_t BATTERY_EMPTY_MV = 3300;  // 0%
const uint32_t BATTERY_FULL_MV  = 4200;  // 100%

// Chống treo: phải dài hơn một lần nạp firmware qua USB (khoảng 20 giây), không thì đang nạp bị cắt ngang
const uint32_t WATCHDOG_SECONDS = 60;

// Trạng thái nhiều phần cùng dùng
bool heartSensorOk = false;   // lúc bật vòng có thấy MAX30102 không
bool motionSensorOk = false;  // lúc bật vòng có thấy MPU6050 không
bool worn = false;            // đang đeo?
uint32_t lastWornAt = 0;      // lần cuối còn đeo, tính bằng millis(); 0 = chưa đeo lần nào từ lúc bật

// ==================== 2. CHƯƠNG TRÌNH CHÍNH ====================

// Chạy một lần khi bật vòng.
void setup() {
  bool wasFrozen = restartedByWatchdog();  // phải gọi trước startBluetooth(): bật Bluetooth rồi thì không đọc được nữa
  startSerial();
  runFallSelfTest();
  if (wasFrozen) Serial.println("WATCHDOG RESET: vong vua bi treo va tu khoi dong lai");
  runMedianSelfTest();

  startPins();
  startSensors();
  startBluetooth();
  sendBattery();
  startWatchdog();
}

// Chạy lặp lại mãi. Mỗi hàm tự xem đã tới lúc làm việc của mình chưa.
void loop() {
  feedWatchdog();
  readHeartSensor();
  checkButton();
  checkFall();
  checkBattery();
  delay(5);  // cho chip nghỉ giữa các vòng lặp để đỡ tốn pin
}

void startSerial() {
  Serial.begin(115200);
  bool usbPlugged = NRF_POWER->USBREGSTATUS & POWER_USBREGSTATUS_VBUSDETECT_Msk;
  if (!usbPlugged) return;
  while (!Serial && millis() < 6000) delay(10);  // chờ Serial Monitor mở cổng, tối đa 6 giây
}

void startPins() {
  pinMode(PIN_SENSOR_POWER, OUTPUT);
  digitalWrite(PIN_SENSOR_POWER, HIGH);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  blink(2);   // nháy 2 lần = vừa bật
  delay(50);  // chờ cảm biến có đủ điện
}

void startSensors() {
  Wire.setPins(PIN_SDA, PIN_SCL);
  Wire.begin();
  Wire.setClock(400000);
  heartSensorOk = startHeartSensor();
  motionSensorOk = startMotionSensor();
  Serial.printf("MAX30102 %s, MPU6050 %s\n", heartSensorOk ? "OK" : "KHONG THAY", motionSensorOk ? "OK" : "KHONG THAY");
}

void blink(int times) {
  for (int i = 0; i < times; i++) {
    digitalWrite(PIN_LED, HIGH);
    delay(150);
    digitalWrite(PIN_LED, LOW);
    delay(150);
  }
}

// ==================== 3. BLUETOOTH ====================
// Vòng có 3 dịch vụ: Nhịp tim và Pin (chuẩn quốc tế), ElderCare (tự đặt). Mỗi dịch vụ gồm các "đặc tính" (Chr),
// mỗi đặc tính chứa một giá trị. Điện thoại đọc giá trị đó (read) hoặc được vòng báo khi có số mới (notify).
// Phía điện thoại: apps/mobile/lib/elder_mode/band_service.dart

// Mã nhận dạng 4ec1000X-1a2b-4c3d-9e8f-0c1d2e3f4a5b, chỉ khác nhau ở số X. Thư viện bắt viết ngược từ byte cuối lên.
#define ELDERCARE_UUID(x) {0x5b, 0x4a, 0x3f, 0x2e, 0x1d, 0x0c, 0x8f, 0x9e, 0x3d, 0x4c, 0x2b, 0x1a, x, 0x00, 0xc1, 0x4e}
const uint8_t UUID_SERVICE[16] = ELDERCARE_UUID(0x01);
const uint8_t UUID_CODE[16]    = ELDERCARE_UUID(0x02);
const uint8_t UUID_WORN[16]    = ELDERCARE_UUID(0x03);
const uint8_t UUID_SPO2[16]    = ELDERCARE_UUID(0x04);
const uint8_t UUID_SOS[16]     = ELDERCARE_UUID(0x05);
const uint8_t UUID_FALL[16]    = ELDERCARE_UUID(0x06);

BLEService        heartRateService(UUID16_SVC_HEART_RATE);
BLECharacteristic heartRateChr(UUID16_CHR_HEART_RATE_MEASUREMENT);
BLEBas            batteryService;
BLEService        elderCareService(UUID_SERVICE);
BLECharacteristic codeChr(UUID_CODE);  // mã vòng
BLECharacteristic wornChr(UUID_WORN);  // 1 = đang đeo, 0 = không
BLECharacteristic spo2Chr(UUID_SPO2);  // 70–100, 0 = chưa đo được
BLECharacteristic sosChr(UUID_SOS);    // gửi 1 khi giữ nút SOS
BLECharacteristic fallChr(UUID_FALL);  // gửi 1 khi phát hiện ngã

void startBluetooth() {
  Bluefruit.begin();
  Bluefruit.setName(BAND_CODE);
  Bluefruit.setTxPower(0);

  // Đặc tính thuộc về dịch vụ được begin() ngay trước nó, nên không đổi thứ tự các dòng dưới
  heartRateService.begin();
  startCharacteristic(heartRateChr, CHR_PROPS_NOTIFY, 2);

  batteryService.begin();
  batteryService.write(100);

  elderCareService.begin();
  startCharacteristic(codeChr, CHR_PROPS_READ, strlen(BAND_CODE));
  startCharacteristic(wornChr, CHR_PROPS_READ | CHR_PROPS_NOTIFY, 1);
  startCharacteristic(spo2Chr, CHR_PROPS_READ | CHR_PROPS_NOTIFY, 1);
  startCharacteristic(sosChr, CHR_PROPS_NOTIFY, 1);
  startCharacteristic(fallChr, CHR_PROPS_NOTIFY, 1);

  // Giá trị đầu tiên, để điện thoại vừa nối là đọc được ngay
  codeChr.write(BAND_CODE, strlen(BAND_CODE));
  wornChr.write8(0);
  spo2Chr.write8(0);

  startAdvertising();
}

void startCharacteristic(BLECharacteristic& chr, uint8_t properties, uint8_t length) {
  chr.setProperties(properties);
  chr.setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS);  // ai cũng đọc được, không ai ghi được
  chr.setFixedLen(length);
  chr.begin();
}

// Quảng bá: vòng liên tục phát tên và mã dịch vụ để điện thoại quét thấy.
// Một gói chỉ chứa 31 byte: cờ 3 + mã dịch vụ 18 + tên (2 + số ký tự) → BAND_CODE dài tối đa 8 ký tự.
void startAdvertising() {
  Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
  Bluefruit.Advertising.addService(elderCareService);
  Bluefruit.Advertising.addName();
  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.setInterval(32, 1600);  // đơn vị 0,625 ms: lúc đầu 20 ms một lần, sau đó 1 giây cho đỡ pin
  Bluefruit.Advertising.setFastTimeout(30);     // phát nhanh trong 30 giây đầu
  Bluefruit.Advertising.start(0);               // 0 = phát mãi
}

// Lưu giá trị mới (để điện thoại đọc lại được), đang có điện thoại nối thì báo luôn.
void sendByte(BLECharacteristic& chr, uint8_t value) {
  chr.write8(value);
  if (Bluefruit.connected()) chr.notify8(value);
}

// ==================== 4. NHỊP TIM, SPO2, ĐANG ĐEO (MAX30102) ====================
// MAX30102 chiếu đèn đỏ và hồng ngoại vào da rồi đo ánh sáng dội lại, 25 mẫu / giây.
// LUỒNG: gom đủ mẫu → xem có đang đeo không → thuật toán Maxim tính → lấy số giữa → gửi điện thoại

MAX30105 heartSensor;

uint32_t irSamples[SAMPLE_COUNT];   // mẫu hồng ngoại, cũ nhất ở đầu
uint32_t redSamples[SAMPLE_COUNT];  // mẫu đèn đỏ
int sampleCount = 0;                // đang có bao nhiêu mẫu
int newSamples = 0;                 // số mẫu mới từ lần tính trước
uint32_t lastSampleAt = 0;          // lần cuối cảm biến có mẫu
uint32_t wornChangedAt = 0;         // lần cuối chuyển giữa đeo và không đeo

bool startHeartSensor() {
  if (!heartSensor.begin(Wire, I2C_SPEED_FAST)) return false;
  // Độ sáng đèn 60, gộp 4 mẫu thành 1, dùng 2 đèn (đỏ + hồng ngoại), 100 mẫu / giây (gộp 4 còn 25),
  // mỗi lần chiếu 411 µs, dải đo 4096
  heartSensor.setup(60, 4, 2, 100, 411, 4096);
  return true;
}

void readHeartSensor() {
  if (!collectSamples()) return;  // chưa đủ dữ liệu mới để tính
  updateWorn();
  calculateAndSend();
}

// Lấy các mẫu đang chờ trong cảm biến. Trả true khi đủ 100 mẫu và có ít nhất 25 mẫu mới.
bool collectSamples() {
  heartSensor.check();
  if (heartSensor.available()) {
    lastSampleAt = millis();
  } else if (millis() - lastSampleAt > SENSOR_SILENT_MS) {
    restartHeartSensor();
    return false;
  }

  while (heartSensor.available()) {
    if (sampleCount == SAMPLE_COUNT) removeOldestSample();
    redSamples[sampleCount] = heartSensor.getFIFORed();
    irSamples[sampleCount] = heartSensor.getFIFOIR();
    sampleCount++;
    newSamples++;
    heartSensor.nextSample();
  }

  if (sampleCount < SAMPLE_COUNT || newSamples < SAMPLES_PER_CALC) return false;
  newSamples = 0;
  return true;
}

// Bỏ mẫu cũ nhất ở đầu mảng, dồn các mẫu còn lại lên một ô.
void removeOldestSample() {
  for (int i = 1; i < SAMPLE_COUNT; i++) {
    irSamples[i - 1] = irSamples[i];
    redSamples[i - 1] = redSamples[i];
  }
  sampleCount--;
}

// Cảm biến vừa mất điện (vd lỏng dây): bỏ mẫu cũ và cài lại từ đầu.
void restartHeartSensor() {
  Serial.println("MAX30102 im 2 s, cai dat lai");
  lastSampleAt = millis();
  if (worn) {  // không đo được thì không coi là đang đeo
    worn = false;
    lastWornAt = millis();
    sendByte(wornChr, 0);
  }
  sampleCount = 0;
  newSamples = 0;
  startHeartSensor();
}

// Áp vào da thì hồng ngoại dội lại nhiều. Vừa đeo hoặc vừa tháo thì báo điện thoại ngay.
void updateWorn() {
  bool touchingSkin = irSamples[SAMPLE_COUNT - 1] > WORN_IR;  // xét mẫu mới nhất
  if (worn || touchingSkin) lastWornAt = millis();
  if (touchingSkin == worn) return;  // không có gì thay đổi

  worn = touchingSkin;
  wornChangedAt = millis();
  sendByte(wornChr, worn);
}

// Số ở giữa sau khi xếp từ nhỏ tới lớn, vd 42 72 75 78 166 → 75. Một hai số sai lệch hẳn không làm hỏng kết quả.
int32_t medianOf(const int32_t* values, int count) {
  int32_t sorted[KEEP_RESULTS];
  for (int i = 0; i < count; i++) sorted[i] = values[i];
  std::sort(sorted, sorted + count);
  return sorted[count / 2];
}

// Giữ KEEP_RESULTS kết quả gần nhất: đầy thì số mới ghi đè số cũ nhất.
struct RecentResults {
  int32_t values[KEEP_RESULTS];
  int count = 0;
  int nextIndex = 0;  // ô sẽ ghi lần tới
  uint32_t lastAddedAt = 0;

  void add(int32_t value) {
    values[nextIndex] = value;
    nextIndex = (nextIndex + 1) % KEEP_RESULTS;  // hết mảng thì quay về ô 0
    if (count < KEEP_RESULTS) count++;
    lastAddedAt = millis();
  }

  void clear() {
    count = 0;
    nextIndex = 0;
  }

  // Số để gửi đi; 0 = chưa đủ kết quả để tin
  int32_t median() {
    if (count < MIN_RESULTS) return 0;
    if (millis() - lastAddedAt > RESULT_EXPIRES_MS) return 0;
    return medianOf(values, count);
  }
};

RecentResults heartRates;
RecentResults spo2s;

void calculateAndSend() {
  int32_t rawSpo2, rawHeartRate;
  int8_t spo2Valid, heartRateValid;  // thuật toán có tin kết quả của nó không
  maxim_heart_rate_and_oxygen_saturation(irSamples, SAMPLE_COUNT, redSamples, &rawSpo2, &spo2Valid, &rawHeartRate, &heartRateValid);

  if (!worn) {
    heartRates.clear();
    spo2s.clear();
  }
  bool settled = worn && millis() - wornChangedAt >= WORN_SETTLE_MS;
  if (settled && heartRateValid && rawHeartRate >= 20 && rawHeartRate <= 250) heartRates.add(rawHeartRate);
  if (settled && spo2Valid && rawSpo2 >= 70 && rawSpo2 <= 100) spo2s.add(rawSpo2);

  int32_t heartRate = heartRates.median();
  int32_t spo2 = spo2s.median();
  // "tho" = số thuật toán vừa tính, chưa lọc; dấu ? = thuật toán chưa tin
  Serial.printf("ir %lu worn %d hr %ld (tho %ld%s) spo2 %ld (tho %ld%s)\n", irSamples[SAMPLE_COUNT - 1], worn,
                heartRate, rawHeartRate, heartRateValid ? "" : "?", spo2, rawSpo2, spo2Valid ? "" : "?");

  sendByte(spo2Chr, spo2);  // 0 = chưa đo được; app chỉ hiển thị để tham khảo (D-56)
  if (heartRate > 0) sendHeartRate(heartRate);
}

// Gói nhịp tim theo chuẩn quốc tế gồm 2 byte: byte cờ 0x06 (= có cảm biến tiếp xúc da và đang tiếp xúc) + số nhịp / phút.
void sendHeartRate(uint8_t beatsPerMinute) {
  if (!Bluefruit.connected()) return;
  uint8_t packet[2] = {0x06, beatsPerMinute};
  heartRateChr.notify(packet, 2);
}

void runMedianSelfTest() {
  const int32_t values[] = {166, 72, 75, 42, 78};
  bool ok = medianOf(values, 5) == 75 && medianOf(values, 4) == 75 && medianOf(values, 3) == 75;
  if (!ok) Serial.println("median self-test: FAIL");
}

// ==================== 5. PHÁT HIỆN NGÃ (MPU6050) ====================
// MPU6050 đo gia tốc theo 3 trục x, y, z. Đọc / ghi thẳng các ô nhớ (thanh ghi) của chip nên không cần thư viện.
// LUỒNG: đọc gia tốc 50 lần / giây → fall.step() trong fall.h xét → đang đeo thì báo điện thoại

const uint8_t MPU_ADDRESS          = 0x68;  // địa chỉ của MPU6050 trên hai dây I2C
const uint8_t MPU_SAMPLE_RATE      = 0x19;  // từ đây là số của từng thanh ghi, theo tài liệu của chip
const uint8_t MPU_FILTER           = 0x1A;
const uint8_t MPU_ACCEL_RANGE      = 0x1C;
const uint8_t MPU6500_ACCEL_FILTER = 0x1D;
const uint8_t MPU_ACCEL_DATA       = 0x3B;
const uint8_t MPU_POWER            = 0x6B;
const uint8_t MPU_POWER_2          = 0x6C;
const uint8_t MPU_WHO_AM_I         = 0x75;

FallDetector fall;
uint32_t lastMotionAt = 0;  // lần cuối đọc gia tốc
uint32_t lastFallAt = 0;    // lần cuối báo ngã, 0 = chưa báo lần nào

bool startMotionSensor() {
  if (!readMotionRegisters(MPU_WHO_AM_I, 1)) return false;
  uint8_t chipId = Wire.read();
  bool isMpu6050 = chipId == 0x68;
  bool isMpu6500 = chipId == 0x70;  // nhiều bo GY-521 rẻ gắn chip này, cách đọc gia tốc giống hệt
  if (!isMpu6050 && !isMpu6500) return false;

  writeMotionRegister(MPU_POWER, 0x00);                         // đánh thức chip
  writeMotionRegister(MPU_POWER_2, 0x07);                       // tắt con quay hồi chuyển (không dùng) cho đỡ pin
  writeMotionRegister(MPU_FILTER, 0x03);                        // lọc rung, chỉ giữ chuyển động dưới khoảng 44 Hz
  if (isMpu6500) writeMotionRegister(MPU6500_ACCEL_FILTER, 0x03);  // MPU6500 lọc gia tốc ở thanh ghi riêng
  writeMotionRegister(MPU_SAMPLE_RATE, 19);                     // 1000 / (1 + 19) = 50 lần / giây
  writeMotionRegister(MPU_ACCEL_RANGE, 0x10);                   // đo tới ±8 g; khi đó số đọc được 4096 = 1 g
  return true;
}

void writeMotionRegister(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  Wire.endTransmission();
}

// Xin chip gửi `count` byte từ thanh ghi `reg`, sau đó lấy từng byte bằng Wire.read(). Trả false nếu chip không trả lời.
bool readMotionRegisters(uint8_t reg, uint8_t count) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  return Wire.requestFrom(MPU_ADDRESS, count) == count;
}

// Độ lớn gia tốc, đơn vị g: đứng yên ≈ 1, đang rơi ≈ 0, va đập mạnh > 2,5.
float readAcceleration() {
  if (!readMotionRegisters(MPU_ACCEL_DATA, 6)) return 1.0f;  // đọc lỗi thì coi như đứng yên
  float sumOfSquares = 0;
  for (int axis = 0; axis < 3; axis++) {  // x, y, z: mỗi trục 2 byte, byte cao tới trước
    uint8_t high = Wire.read();
    uint8_t low = Wire.read();
    int16_t value = (int16_t)((high << 8) | low);
    sumOfSquares += (float)value * value;
  }
  return sqrtf(sumOfSquares) / 4096.0f;  // căn(x² + y² + z²), đổi ra g
}

void checkFall() {
  uint32_t now = millis();
  if (!motionSensorOk || now - lastMotionAt < MOTION_EVERY_MS) return;
  lastMotionAt = now;

  float acceleration = readAcceleration();
  printStrongMotion(acceleration, now);
  if (!fall.step(acceleration, now)) return;  // không phải ngã

  bool justReported = lastFallAt != 0 && now - lastFallAt < FALL_COOLDOWN;
  if (justReported) return;

  // D-60: vòng không đeo mà rơi (vd thả xuống giường) thì không báo
  bool wornRecently = worn || (lastWornAt != 0 && now - lastWornAt <= FALL_WORN_GRACE);
  if (!wornRecently) {
    Serial.println("FALL bo qua: vong khong deo");
    return;
  }

  lastFallAt = now;
  sendByte(fallChr, 1);
  Serial.println("FALL");
}

// Mỗi giây in gia tốc nhỏ nhất và lớn nhất nếu vòng có cử động mạnh, để chỉnh ngưỡng trong fall.h.
void printStrongMotion(float acceleration, uint32_t now) {
  static float lowest = 9;  // static: giữ giá trị giữa các lần gọi hàm
  static float highest = 0;
  static uint32_t lastPrintAt = 0;

  lowest = min(lowest, acceleration);
  highest = max(highest, acceleration);
  if (now - lastPrintAt < 1000) return;

  if (lowest < 0.7f || highest > 1.5f) Serial.printf("acc %.2f..%.2f g\n", lowest, highest);
  lowest = 9;
  highest = 0;
  lastPrintAt = now;
}

void runFallSelfTest() {
  int failedCase = fallSelfTest();
  if (failedCase == 0) Serial.println("fall self-test: PASS");
  else Serial.printf("fall self-test: FAIL case %d\n", failedCase);
}

// ==================== 6. NÚT SOS VÀ TẮT VÒNG ====================
// Giữ 3 giây = gửi SOS một lần (thả ra mới gửi lại được). Bấm nhanh 5 lần trong 3 giây = tắt vòng.

bool buttonDown = false;            // nút đang được bấm?
uint32_t buttonDownAt = 0;          // bắt đầu bấm lúc nào
bool sosSent = false;               // lần bấm này đã gửi SOS chưa
uint32_t tapTimes[POWER_OFF_TAPS];  // lúc của 5 lần bấm nhanh gần nhất, cũ nhất ở đầu; 0 = chưa có

void checkButton() {
  uint32_t now = millis();
  bool pressed = digitalRead(PIN_BUTTON) == LOW;

  if (pressed) {
    if (!buttonDown) {  // vừa bấm xuống
      buttonDown = true;
      buttonDownAt = now;
    }
    if (!sosSent && now - buttonDownAt >= SOS_HOLD_MS) {
      sosSent = true;
      sendByte(sosChr, 1);
      Serial.println("SOS");
    }
    return;
  }

  if (buttonDown && !sosSent) {  // vừa thả ra
    uint32_t heldMs = now - buttonDownAt;
    if (heldMs >= TAP_MIN_MS && heldMs < TAP_MAX_MS) countTap(now);
  }
  buttonDown = false;
  sosSent = false;
}

// Ghi thêm một lần bấm nhanh; đủ 5 lần trong 3 giây thì tắt vòng.
void countTap(uint32_t now) {
  for (int i = 1; i < POWER_OFF_TAPS; i++) tapTimes[i - 1] = tapTimes[i];  // bỏ lần cũ nhất
  tapTimes[POWER_OFF_TAPS - 1] = now;

  bool enoughTaps = tapTimes[0] != 0;
  if (enoughTaps && now - tapTimes[0] <= POWER_OFF_WINDOW_MS) powerOff();
}

// Tắt cảm biến, cắt điện cảm biến rồi cho chip ngủ sâu. Bấm nút hoặc cắm USB thì vòng khởi động lại từ setup().
void powerOff() {
  Serial.println("POWER OFF");
  if (heartSensorOk) heartSensor.shutDown();
  if (motionSensorOk) writeMotionRegister(MPU_POWER, 0x40);  // cho MPU6050 ngủ
  digitalWrite(PIN_SENSOR_POWER, LOW);
  blink(3);                                         // nháy 3 lần = đang tắt
  while (digitalRead(PIN_BUTTON) == LOW) delay(10);  // chờ thả nút, không thì vòng bật lại ngay
  delay(50);
  systemOff(PIN_BUTTON, LOW);
}

// ==================== 7. PIN ====================

uint32_t lastBatteryAt = 0;

void checkBattery() {
  if (millis() - lastBatteryAt < BATTERY_EVERY_MS) return;
  lastBatteryAt = millis();
  sendBattery();
}

// Cập nhật số pin; điện thoại tự đọc lúc nối và mỗi 5 phút.
void sendBattery() {
  batteryService.write(readBatteryPercent());
}

// Đang cắm USB thì số này gần 100% dù pin chưa đầy.
uint8_t readBatteryPercent() {
  analogReadResolution(12);  // số đọc được từ 0 tới 4095, ứng với 0 tới 3600 mV
  // Chip chỉ đo được 1/5 điện áp pin nên phải nhân 5.
  // shortcut: chưa so với đồng hồ vạn năng (RT-13); có số đo thật thì chỉnh công thức này.
  uint32_t millivolts = analogReadVDDHDIV5() * 5UL * 3600UL / 4095UL;
  Serial.printf("battery %lu mV\n", millivolts);

  if (millivolts <= BATTERY_EMPTY_MV) return 0;
  if (millivolts >= BATTERY_FULL_MV) return 100;
  return (millivolts - BATTERY_EMPTY_MV) * 100 / (BATTERY_FULL_MV - BATTERY_EMPTY_MV);
}

// ==================== 8. CHỐNG TREO (WATCHDOG) ====================
// Watchdog là đồng hồ đếm ngược trong chip. loop() phải đặt lại nó liên tục; chương trình treo thì không ai đặt lại,
// hết 60 giây chip tự khởi động lại.

void startWatchdog() {
  NRF_WDT->CONFIG = WDT_CONFIG_SLEEP_Run << WDT_CONFIG_SLEEP_Pos;  // vẫn đếm khi chip nghỉ trong delay()
  NRF_WDT->CRV = WATCHDOG_SECONDS * 32768;                         // đồng hồ này đếm 32768 nhịp mỗi giây
  NRF_WDT->RREN = WDT_RREN_RR0_Msk;
  NRF_WDT->TASKS_START = 1;
}

void feedWatchdog() {
  NRF_WDT->RR[0] = WDT_RR_RR_Reload;
}

// Lần khởi động này có phải do watchdog không (tức là vòng vừa bị treo)?
bool restartedByWatchdog() {
  uint32_t reason = NRF_POWER->RESETREAS;
  NRF_POWER->RESETREAS = reason;  // với thanh ghi này, ghi lại chính số vừa đọc là xóa nó cho lần sau
  return reason & POWER_RESETREAS_DOG_Msk;
}
