// Phát hiện ngã bằng gia tốc kế (FR-34, CFG-17). Không phụ thuộc Arduino để đọc và kiểm dễ.
#pragma once
#include <stdint.h>
#include <math.h>

// CFG-17 — đổi phải nạp lại firmware
const float    FREEFALL_G       = 0.4f;  // rơi tự do: |a| dưới mức này
const float    IMPACT_G         = 2.5f;  // va chạm: |a| trên mức này
const uint32_t IMPACT_WINDOW_MS = 1000;  // va chạm phải tới trong 1 s sau khi bắt đầu rơi
const uint32_t SETTLE_MS        = 500;   // bỏ qua 0,5 s lăn / nảy sau va chạm
const uint32_t STILL_MS         = 2000;  // rồi phải nằm yên 2 s
const float    STILL_TOL_G      = 0.3f;  // "yên" = |a| lệch 1 g ít hơn mức này

struct FallDetector {
  enum { IDLE, FREEFALL, IMPACT } state = IDLE;
  uint32_t t = 0;  // lúc bắt đầu rơi hoặc lúc va chạm

  // a: độ lớn gia tốc (g), now: millis(). Trả true đúng một lần khi xác nhận ngã.
  bool step(float a, uint32_t now) {
    switch (state) {
      case IDLE:
        if (a < FREEFALL_G) { state = FREEFALL; t = now; }
        return false;
      case FREEFALL:
        if (a > IMPACT_G) { state = IMPACT; t = now; }
        else if (now - t > IMPACT_WINDOW_MS) state = IDLE;
        return false;
      case IMPACT: {
        uint32_t dt = now - t;
        if (dt < SETTLE_MS) return false;
        if (fabsf(a - 1.0f) >= STILL_TOL_G) { state = IDLE; return false; }  // còn cử động → không phải nằm sau ngã
        if (dt >= SETTLE_MS + STILL_MS) { state = IDLE; return true; }
        return false;
      }
    }
    return false;
  }
};

// Tự kiểm: chạy một chuỗi mẫu 50 Hz, đếm số lần báo ngã.
inline int fallCount(const float* seq, const int* reps, int n) {
  FallDetector d;
  uint32_t now = 0;
  int falls = 0;
  for (int i = 0; i < n; i++)
    for (int r = 0; r < reps[i]; r++, now += 20) falls += d.step(seq[i], now);
  return falls;
}

// Trả 0 nếu đúng hết, khác 0 = số thứ tự ca sai.
inline int fallSelfTest() {
  { // ngã thật: đứng yên, rơi 0,2 s, đập 3 g, nằm yên 3 s → 1 lần
    const float s[] = {1.0f, 0.2f, 3.0f, 1.0f}; const int r[] = {10, 10, 2, 150};
    if (fallCount(s, r, 4) != 1) return 1;
  }
  { // đặt tay xuống nhẹ: có lúc nhẹ đi nhưng không va chạm → 0
    const float s[] = {1.0f, 0.2f, 1.0f}; const int r[] = {10, 10, 150};
    if (fallCount(s, r, 3) != 0) return 2;
  }
  { // vỗ tay mạnh, không rơi trước → 0
    const float s[] = {1.0f, 3.0f, 1.0f}; const int r[] = {10, 3, 150};
    if (fallCount(s, r, 3) != 0) return 3;
  }
  { // ngã rồi đứng dậy đi tiếp (còn cử động) → 0
    const float s[] = {1.0f, 0.2f, 3.0f, 1.0f, 1.6f, 0.6f, 1.6f, 0.6f}; const int r[] = {10, 10, 2, 30, 10, 10, 10, 10};
    if (fallCount(s, r, 8) != 0) return 4;
  }
  { // nhẹ đi rồi hơn 1 s sau mới có va chạm (không liền nhau) → 0
    const float s[] = {1.0f, 0.2f, 1.0f, 3.0f, 1.0f}; const int r[] = {10, 10, 60, 2, 150};
    if (fallCount(s, r, 5) != 0) return 5;
  }
  return 0;
}
