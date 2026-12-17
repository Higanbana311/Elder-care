// Vòng tay ElderCare — nRF52840 SuperMini + MAX30102 + MPU6050 + nút SOS (techstack §3.5, LLD §2.8, CR-05)
//
// Nạp: Arduino IDE 2.3.x, lõi "Adafruit nRF52" 1.7.x, board "Nordic nRF52840 DK" (adafruit:nrf52:pca10056, SoftDevice S140 6.1.1):
//      lõi không có board nice!nano; board DK đánh số chân Arduino = P0.xx và nạp được qua bootloader nice!nano của SuperMini.
//      thư viện "SparkFun MAX3010x Pulse and Proximity Sensor Library" 1.1.x. MPU6050 đọc thẳng thanh ghi, không cần thư viện.
// Mỗi vòng đổi BAND_CODE = wearables.code in trên hộp rồi nạp lại qua USB-C (không OTA).
// Mở Serial Monitor 115200 lúc khởi động: phải thấy "fall self-test: PASS".

#include <bluefruit.h>
#include <Wire.h>
#include "MAX30105.h"        // SparkFun: dùng chung cho MAX30102
#include "spo2_algorithm.h"  // SparkFun: thuật toán Maxim tính nhịp tim + SpO2
#include "fall.h"

#define BAND_CODE "EC-0001"  // = wearables.code = tên quảng bá BLE

// shortcut: số chân theo board "nice!nano" (số chân Arduino = P0.xx). Chọn board khác thì đổi 4 số này.
const uint8_t PIN_SDA = 17, PIN_SCL = 20, PIN_BTN = 22, PIN_VCC_EN = 13;

const uint8_t  PIN_LED       = 15;     // đèn trên SuperMini
const uint32_t SOS_HOLD_MS   = 3000;   // CFG-12
const uint8_t  OFF_TAPS      = 5;      // bấm nhanh 5 lần trong 3 s = tắt vòng
const uint32_t OFF_WINDOW_MS = 3000;
const uint32_t WDT_SECONDS   = 60;     // treo quá 60 s thì chip tự khởi động lại; ngắn hơn thì nạp qua USB (~20 s) bị cắt ngang
const uint8_t  HR_KEEP       = 9;      // số giữa của 9 lần đo gần nhất: một lần sai lặp 3 s liền (cửa sổ 4 s trượt 1 s) không áp đảo được
const uint32_t FALL_COOLDOWN = 30000;  // sau 1 lần báo ngã, 30 s mới xét tiếp
const uint32_t FALL_WORN_GRACE = 10000;  // D-60: chỉ báo ngã khi đang đeo hoặc vừa thấy da trong 10 s trước (vòng lệch lúc ngã vẫn báo)
const uint32_t WORN_IR       = 50000;  // mức IR coi là đang áp da (theo ví dụ SparkFun)
const uint8_t  MPU_ADDR      = 0x68;

// ---- BLE (UUID 128-bit viết ngược byte theo yêu cầu Bluefruit; n = 2 byte cuối của phần đầu 4ec1000n)
#define EC_UUID(n) {0x5b,0x4a,0x3f,0x2e,0x1d,0x0c,0x8f,0x9e,0x3d,0x4c,0x2b,0x1a,n,0x00,0xc1,0x4e}
const uint8_t U_SVC[16] = EC_UUID(0x01), U_CODE[16] = EC_UUID(0x02), U_WORN[16] = EC_UUID(0x03),
              U_SPO2[16] = EC_UUID(0x04), U_SOS[16] = EC_UUID(0x05), U_FALL[16] = EC_UUID(0x06);

BLEService        hrs(UUID16_SVC_HEART_RATE);
BLECharacteristic hrm(UUID16_CHR_HEART_RATE_MEASUREMENT);
BLEBas            bas;
BLEService        ecSvc(U_SVC);
BLECharacteristic codeChr(U_CODE), wornChr(U_WORN), spo2Chr(U_SPO2), sosChr(U_SOS), fallChr(U_FALL);

MAX30105 max3010x;
FallDetector fall;

// Bộ đệm 100 mẫu (4 s ở 25 mẫu/s) cho thuật toán Maxim; tính lại mỗi 25 mẫu mới (1 s).
const int32_t N = 100;
uint32_t irBuf[N], redBuf[N];
int32_t filled = 0, sinceCalc = 0;
uint32_t lastIr = 0;
bool maxOk = false, mpuOk = false, worn = false;
uint32_t lastWornAt = 0;  // lần cuối còn thấy da (millis), 0 = chưa đeo lần nào từ lúc bật

void initChr(BLECharacteristic& c, uint8_t props, uint8_t len) {
  c.setProperties(props);
  c.setPermission(SECMODE_OPEN, SECMODE_NO_ACCESS);
  c.setFixedLen(len);
  c.begin();
}

void notify8(BLECharacteristic& c, uint8_t v) {
  c.write8(v);  // giá trị đọc được (read)
  if (Bluefruit.connected()) c.notify8(v);
}

void setupBle() {
  Bluefruit.begin();
  Bluefruit.setName(BAND_CODE);
  Bluefruit.setTxPower(0);

  hrs.begin();
  initChr(hrm, CHR_PROPS_NOTIFY, 2);
  bas.begin();
  bas.write(100);

  ecSvc.begin();
  initChr(codeChr, CHR_PROPS_READ, strlen(BAND_CODE));
  codeChr.write(BAND_CODE, strlen(BAND_CODE));
  initChr(wornChr, CHR_PROPS_READ | CHR_PROPS_NOTIFY, 1);
  initChr(spo2Chr, CHR_PROPS_READ | CHR_PROPS_NOTIFY, 1);
  wornChr.write8(0); spo2Chr.write8(0);  // giá trị đầu: máy NCT đọc ngay lúc nối, còn notify chỉ gửi khi đổi
  initChr(sosChr, CHR_PROPS_NOTIFY, 1);
  initChr(fallChr, CHR_PROPS_NOTIFY, 1);

  // flags 3 + UUID 128-bit 18 + tên "EC-0001" 9 = 30 byte ≤ 31: vừa một gói quảng bá
  Bluefruit.Advertising.addFlags(BLE_GAP_ADV_FLAGS_LE_ONLY_GENERAL_DISC_MODE);
  Bluefruit.Advertising.addService(ecSvc);
  Bluefruit.Advertising.addName();
  Bluefruit.Advertising.restartOnDisconnect(true);
  Bluefruit.Advertising.setInterval(32, 1600);  // 20 ms lúc đầu, sau 30 s chậm lại 1 s cho đỡ pin
  Bluefruit.Advertising.setFastTimeout(30);
  Bluefruit.Advertising.start(0);
}

// ---- MPU6050: chỉ gia tốc kế, ±8 g, 50 Hz
void mpuWrite(uint8_t reg, uint8_t v) {
  Wire.beginTransmission(MPU_ADDR); Wire.write(reg); Wire.write(v); Wire.endTransmission();
}

bool setupMpu() {
  Wire.beginTransmission(MPU_ADDR); Wire.write(0x75);  // WHO_AM_I
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(MPU_ADDR, (uint8_t)1) != 1) return false;
  uint8_t who = Wire.read();  // 0x68 = MPU6050; 0x70 = MPU6500, nhiều bo GY-521 rẻ gắn chip này, thanh ghi gia tốc giống hệt
  if (who != 0x68 && who != 0x70) return false;
  mpuWrite(0x6B, 0x00);  // thức dậy
  mpuWrite(0x6C, 0x07);  // tắt gyro X/Y/Z cho đỡ pin
  mpuWrite(0x1A, 0x03);  // lọc thông thấp ~44 Hz
  if (who == 0x70) mpuWrite(0x1D, 0x03);  // MPU6500 lọc gia tốc ở thanh ghi riêng: ~44 Hz
  mpuWrite(0x19, 19);    // 1 kHz / (1 + 19) = 50 Hz
  mpuWrite(0x1C, 0x10);  // ±8 g → 4096 LSB/g
  return true;
}

float mpuAccelG() {
  Wire.beginTransmission(MPU_ADDR); Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(MPU_ADDR, (uint8_t)6) != 6) return 1.0f;  // lỗi đọc → coi như đứng yên
  float sq = 0;
  for (int i = 0; i < 3; i++) {  // đọc từng byte theo thứ tự cao → thấp (không gộp 2 lần read() trong một biểu thức)
    uint8_t hi = Wire.read(), lo = Wire.read();
    int16_t v = (int16_t)((hi << 8) | lo);
    sq += (float)v * v;
  }
  return sqrtf(sq) / 4096.0f;
}

// ---- Pin: đo VDDH/5 bên trong chip (board nối pin vào VDDH)
uint8_t batteryPct() {
  analogReadResolution(12);
  // shortcut: hệ số chưa đo với đồng hồ vạn năng (RT-13); có hàng thì so số mV in ra Serial với số đo thật rồi chỉnh.
  uint32_t mv = analogReadVDDHDIV5() * 5UL * 3600UL / 4095UL;
  Serial.printf("battery %lu mV\n", mv);
  if (mv <= 3300) return 0;
  if (mv >= 4200) return 100;
  return (mv - 3300) * 100 / 900;
}

bool startMax() {
  if (!max3010x.begin(Wire, I2C_SPEED_FAST)) return false;
  // độ sáng LED 60, trung bình 4, LED đỏ + IR, 100 mẫu/s → 25 mẫu/s sau trung bình, độ rộng xung 411 µs, dải 4096
  max3010x.setup(60, 4, 2, 100, 411, 4096);
  return true;
}

int32_t medianOf(const int32_t* v, uint8_t n);

// Giữ HR_KEEP số đo gần nhất; value() = số giữa, 0 khi chưa đủ 5 số hoặc 5 s chưa có số mới (không gửi số cũ như số mới)
struct Smoother {
  int32_t v[HR_KEEP];
  uint8_t n = 0, at = 0;
  uint32_t lastAt = 0;
  void add(int32_t x) { v[at] = x; at = (at + 1) % HR_KEEP; if (n < HR_KEEP) n++; lastAt = millis(); }
  int32_t value() const { return n >= 5 && millis() - lastAt <= 5000 ? medianOf(v, n) : 0; }
};

// ---- MAX30102: đọc FIFO, mỗi 25 mẫu mới thì tính nhịp tim + SpO2 và gửi
void readMax() {
  static uint32_t lastSampleAt = 0;
  uint32_t now = millis();
  max3010x.check();
  if (max3010x.available()) lastSampleAt = now;
  else if (now - lastSampleAt > 2000) {  // 25 mẫu/s mà 2 s không có mẫu: chip vừa mất điện và tự reset, cài lại
    Serial.println("MAX30102 im 2 s, cai dat lai");
    if (worn) { worn = false; lastWornAt = now; notify8(wornChr, 0); }  // đang không đo được thì không coi là đang đeo
    filled = sinceCalc = 0;
    startMax();
    lastSampleAt = now;
    return;
  }
  while (max3010x.available()) {
    if (filled == N) {  // dịch bộ đệm, bỏ mẫu cũ nhất
      memmove(irBuf, irBuf + 1, (N - 1) * sizeof(uint32_t));
      memmove(redBuf, redBuf + 1, (N - 1) * sizeof(uint32_t));
      filled--;
    }
    redBuf[filled] = max3010x.getFIFORed();
    irBuf[filled] = lastIr = max3010x.getFIFOIR();
    filled++; sinceCalc++;
    max3010x.nextSample();
  }
  if (filled < N || sinceCalc < 25) return;
  sinceCalc = 0;

  bool nowWorn = lastIr > WORN_IR;
  if (worn || nowWorn) lastWornAt = millis();
  static uint32_t wornAt = 0;
  if (nowWorn != worn) { worn = nowWorn; wornAt = millis(); notify8(wornChr, worn); }
  // 5 s đầu sau khi đeo: cửa sổ 4 s của thuật toán còn lẫn lúc đặt tay vào → ra số ảo (vd 214), không tính
  bool settled = worn && millis() - wornAt >= 5000;

  int32_t spo2, hr; int8_t spo2Ok, hrOk;
  maxim_heart_rate_and_oxygen_saturation(irBuf, N, redBuf, &spo2, &spo2Ok, &hr, &hrOk);

  // Số gửi đi = số giữa của HR_KEEP lần đo hợp lệ gần nhất (mỗi lần 1 s), bỏ các lần thuật toán nhảy lẻ.
  static Smoother hrF, spo2F;
  if (!worn) { hrF.n = hrF.at = 0; spo2F.n = spo2F.at = 0; }
  if (settled && hrOk && hr >= 20 && hr <= 250) hrF.add(hr);
  if (settled && spo2Ok && spo2 >= 70 && spo2 <= 100) spo2F.add(spo2);
  int32_t hrSend = hrF.value(), spo2Send = spo2F.value();  // 0 = chưa đủ số để tin
  Serial.printf("ir %lu worn %d hr %ld (tho %ld%s) spo2 %ld (tho %ld%s)\n", lastIr, worn, hrSend, hr, hrOk ? "" : "?", spo2Send, spo2, spo2Ok ? "" : "?");  // ? = thuật toán chưa tin

  // SpO2: 0 = chưa đo được (máy NCT gửi null); chỉ để hiển thị "tham khảo" (D-56)
  notify8(spo2Chr, spo2Send);
  // Heart Rate SIG: byte cờ (bit 2 = có cảm biến tiếp xúc, bit 1 = đang tiếp xúc) + bpm 8 bit; chỉ gửi khi đủ số
  if (hrSend && Bluefruit.connected()) {
    uint8_t m[2] = {0x06, (uint8_t)hrSend};
    hrm.notify(m, 2);
  }
}

// Số giữa của n số (n <= HR_KEEP), không đổi mảng gốc.
int32_t medianOf(const int32_t* v, uint8_t n) {
  int32_t s[HR_KEEP];
  memcpy(s, v, n * sizeof(int32_t));
  for (uint8_t i = 1; i < n; i++)  // sắp xếp chèn, n rất nhỏ
    for (uint8_t j = i; j > 0 && s[j - 1] > s[j]; j--) { int32_t t = s[j]; s[j] = s[j - 1]; s[j - 1] = t; }
  return s[n / 2];
}

void blink(uint8_t n) {
  for (uint8_t i = 0; i < n; i++) { digitalWrite(PIN_LED, HIGH); delay(150); digitalWrite(PIN_LED, LOW); delay(150); }
}

// ---- Tắt vòng: tắt 2 cảm biến, cắt nguồn VCC, chip ngủ sâu. Bấm nút (hoặc cắm USB) là khởi động lại từ đầu.
void powerOff() {
  Serial.println("POWER OFF");
  if (maxOk) max3010x.shutDown();
  if (mpuOk) mpuWrite(0x6B, 0x40);  // MPU ngủ
  digitalWrite(PIN_VCC_EN, LOW);
  blink(3);
  while (digitalRead(PIN_BTN) == LOW) delay(10);  // chờ thả tay, không thì thức dậy ngay
  delay(50);
  systemOff(PIN_BTN, LOW);
}

// ---- Nút SOS: giữ đủ 3 s thì gửi 1 lần; phải thả ra mới bấm lại được.
//      Bấm nhanh 5 lần trong 3 s thì tắt vòng. Lần bấm dưới 40 ms là nảy tiếp điểm, không tính.
void checkButton(uint32_t now) {
  static uint32_t downAt = 0, taps[OFF_TAPS] = {0};
  static uint8_t tapIdx = 0;
  static bool sent = false;
  if (digitalRead(PIN_BTN) == HIGH) {  // kéo lên: HIGH = không bấm
    if (downAt && !sent && now - downAt >= 40 && now - downAt < 600) {
      taps[tapIdx] = now;
      tapIdx = (tapIdx + 1) % OFF_TAPS;  // taps[tapIdx] giờ là lần bấm cũ nhất trong OFF_TAPS lần gần nhất
      if (taps[tapIdx] && now - taps[tapIdx] <= OFF_WINDOW_MS) powerOff();
    }
    downAt = 0; sent = false; return;
  }
  if (downAt == 0) downAt = now ? now : 1;
  if (!sent && now - downAt >= SOS_HOLD_MS) { sent = true; notify8(sosChr, 1); Serial.println("SOS"); }
}

void setup() {
  uint32_t resetReason = NRF_POWER->RESETREAS;  // đọc trước khi bật Bluetooth (SoftDevice khóa thanh ghi POWER)
  NRF_POWER->RESETREAS = resetReason;           // ghi 1 để xóa
  Serial.begin(115200);
  if (NRF_POWER->USBREGSTATUS & POWER_USBREGSTATUS_VBUSDETECT_Msk)  // chỉ chờ khi đang cắm USB
    while (!Serial && millis() < 6000) delay(10);                   // chờ Serial Monitor mở cổng, tối đa 6 s
  int bad = fallSelfTest();
  if (bad) Serial.printf("fall self-test: FAIL case %d\n", bad);
  else Serial.println("fall self-test: PASS");
  if (resetReason & POWER_RESETREAS_DOG_Msk) Serial.println("WATCHDOG RESET: vong vua bi treo va tu khoi dong lai");
  const int32_t jumpy[HR_KEEP] = {166, 72, 75, 42, 78};
  if (medianOf(jumpy, 5) != 75 || medianOf(jumpy, 4) != 75 || medianOf(jumpy, 3) != 75) Serial.println("median self-test: FAIL");

  pinMode(PIN_VCC_EN, OUTPUT); digitalWrite(PIN_VCC_EN, HIGH);  // nice!nano: bật nguồn chân VCC cho cảm biến
  pinMode(PIN_BTN, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);  // board DK bật P0.15 lúc khởi động; trên SuperMini đó là đèn LED, để sáng là hao pin
  blink(2);                  // nháy 2 lần = vừa bật
  delay(50);
  Wire.setPins(PIN_SDA, PIN_SCL);
  Wire.begin();
  Wire.setClock(400000);

  maxOk = startMax();
  mpuOk = setupMpu();
  Serial.printf("MAX30102 %s, MPU6050 %s\n", maxOk ? "OK" : "KHONG THAY", mpuOk ? "OK" : "KHONG THAY");

  setupBle();
  bas.write(batteryPct());

  // Watchdog: loop() không chạy (treo I2C, kẹt chờ...) quá WDT_SECONDS thì chip tự khởi động lại; P0.13 về mặc định nên
  // cảm biến cũng mất điện rồi bật lại. Bootloader không nạp lại watchdog, vì vậy thời gian phải dài hơn một lần nạp firmware.
  NRF_WDT->CONFIG = WDT_CONFIG_SLEEP_Run << WDT_CONFIG_SLEEP_Pos;  // vẫn đếm khi CPU ngủ trong delay()
  NRF_WDT->CRV = WDT_SECONDS * 32768;
  NRF_WDT->RREN = WDT_RREN_RR0_Msk;
  NRF_WDT->TASKS_START = 1;
}

void loop() {
  static uint32_t lastMpu = 0, lastBat = 0, lastFallAt = 0;
  uint32_t now = millis();
  NRF_WDT->RR[0] = WDT_RR_RR_Reload;  // còn chạy được tới đây là chưa treo

  readMax();  // tự cài lại MAX30102 nếu nó im (kể cả lúc khởi động bị tuột dây)
  checkButton(now);

  if (mpuOk && now - lastMpu >= 20) {  // 50 Hz
    lastMpu = now;
    bool cooling = lastFallAt && now - lastFallAt < FALL_COOLDOWN;
    float a = mpuAccelG();
    static float aMin = 9, aMax = 0; static uint32_t aAt = 0;  // in gia tốc nhỏ / lớn nhất mỗi giây để chỉnh ngưỡng ngã
    aMin = min(aMin, a); aMax = max(aMax, a);
    if (now - aAt >= 1000) { if (aMin < 0.7f || aMax > 1.5f) Serial.printf("acc %.2f..%.2f g\n", aMin, aMax); aMin = 9; aMax = 0; aAt = now; }
    if (fall.step(a, now) && !cooling) {
      // D-60: vòng không đeo bị rơi (tháo ra thả xuống giường, rơi khỏi bàn) thì không báo. Dùng millis() vì readMax() có
      // thể vừa ghi lastWornAt sau `now`.
      bool wornRecently = worn || (lastWornAt && millis() - lastWornAt <= FALL_WORN_GRACE);
      if (wornRecently) {
        lastFallAt = now;
        notify8(fallChr, 1);
        Serial.println("FALL");
      } else {
        Serial.println("FALL bo qua: vong khong deo");
      }
    }
  }

  if (now - lastBat >= 60000) { lastBat = now; bas.write(batteryPct()); }  // máy NCT đọc pin mỗi 5 phút
  delay(5);  // FreeRTOS của lõi Adafruit cho CPU ngủ giữa các vòng
}
