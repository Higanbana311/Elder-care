// PHÁT HIỆN NGÃ bằng gia tốc (FR-34, CFG-17). Không dùng gì của Arduino nên dễ đọc và dễ kiểm.
//
// Một cú ngã có 3 đoạn nối nhau:  rơi (người nhẹ đi) → va chạm (đập mạnh) → nằm yên 2 giây.
// Thiếu một đoạn thì không tính là ngã. Gia tốc tính bằng g: đứng yên = 1 g, đang rơi gần 0 g.
#pragma once
#include <initializer_list>
#include <math.h>
#include <stdint.h>

// CFG-17: đổi các số này thì phải nạp lại firmware
const float    FREEFALL_G       = 0.4f;  // dưới mức này = đang rơi
const float    IMPACT_G         = 2.5f;  // trên mức này = va chạm
const uint32_t IMPACT_WINDOW_MS = 1000;  // va chạm phải tới trong 1 giây kể từ lúc bắt đầu rơi
const uint32_t SETTLE_MS        = 500;   // bỏ qua 0,5 giây lăn, nảy sau va chạm
const uint32_t STILL_MS         = 2000;  // rồi phải nằm yên 2 giây
const float    STILL_TOL_G      = 0.3f;  // nằm yên = lệch khỏi 1 g ít hơn mức này

struct FallDetector {
  enum { IDLE, FREEFALL, IMPACT } state = IDLE;  // bình thường · đang rơi · đã va chạm, chờ xem có nằm yên
  uint32_t stateSince = 0;                       // lúc bắt đầu rơi hoặc lúc va chạm

  // Gọi mỗi khi có số gia tốc mới. Trả true đúng một lần, khi chắc chắn là ngã.
  bool step(float acceleration, uint32_t now) {
    uint32_t elapsed = now - stateSince;

    if (state == IDLE) {
      if (acceleration < FREEFALL_G) enter(FREEFALL, now);
      return false;
    }

    if (state == FREEFALL) {
      if (acceleration > IMPACT_G) enter(IMPACT, now);
      else if (elapsed > IMPACT_WINDOW_MS) state = IDLE;  // rơi mà không va chạm
      return false;
    }

    // Còn lại: state == IMPACT
    if (elapsed < SETTLE_MS) return false;
    bool still = fabsf(acceleration - 1.0f) < STILL_TOL_G;
    if (!still) {  // còn cử động thì không phải nằm sau ngã
      state = IDLE;
      return false;
    }
    if (elapsed < SETTLE_MS + STILL_MS) return false;  // chưa nằm yên đủ lâu
    state = IDLE;
    return true;
  }

  void enter(decltype(state) newState, uint32_t now) {
    state = newState;
    stateSince = now;
  }
};

// ---------- Tự kiểm: cho thuật toán chạy qua các tình huống giả, xem nó đếm đúng số lần ngã không ----------

struct Phase {
  float acceleration;  // g
  int samples;         // kéo dài bao nhiêu mẫu, 50 mẫu = 1 giây
};

inline int countFalls(std::initializer_list<Phase> phases) {
  FallDetector detector;
  uint32_t now = 0;
  int falls = 0;
  for (const Phase& phase : phases) {
    for (int i = 0; i < phase.samples; i++) {
      if (detector.step(phase.acceleration, now)) falls++;
      now += 20;  // 50 mẫu / giây
    }
  }
  return falls;
}

// Trả 0 nếu đúng hết, khác 0 = số thứ tự tình huống sai.
inline int fallSelfTest() {
  // 1. Ngã thật: đứng yên, rơi 0,2 giây, đập 3 g, nằm yên 3 giây
  if (countFalls({{1.0f, 10}, {0.2f, 10}, {3.0f, 2}, {1.0f, 150}}) != 1) return 1;

  // 2. Đặt tay xuống nhẹ: có lúc nhẹ đi nhưng không va chạm
  if (countFalls({{1.0f, 10}, {0.2f, 10}, {1.0f, 150}}) != 0) return 2;

  // 3. Vỗ tay mạnh: có va chạm nhưng không rơi trước đó
  if (countFalls({{1.0f, 10}, {3.0f, 3}, {1.0f, 150}}) != 0) return 3;

  // 4. Ngã rồi đứng dậy đi tiếp: sau va chạm còn cử động
  if (countFalls({{1.0f, 10}, {0.2f, 10}, {3.0f, 2}, {1.0f, 30}, {1.6f, 10}, {0.6f, 10}, {1.6f, 10}, {0.6f, 10}}) != 0) return 4;

  // 5. Nhẹ đi, hơn 1 giây sau mới có va chạm: hai việc không liên quan
  if (countFalls({{1.0f, 10}, {0.2f, 10}, {1.0f, 60}, {3.0f, 2}, {1.0f, 150}}) != 0) return 5;

  return 0;
}
