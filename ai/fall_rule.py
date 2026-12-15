"""Luật phát hiện ngã (FR-30, CFG-07, LLD §2.6): người nằm (thân ngang) liên tục đủ lâu thì báo ngã.

Không train model: YOLO26-pose chỉ trả khung người + 17 điểm khớp (chuẩn COCO), phần "ngã" do luật dưới đây quyết định.
"""
import math

# Chỉ số điểm khớp COCO mà YOLO-pose trả về
SHOULDERS = (5, 6)
HIPS = (11, 12)
MIN_KPT_CONF = 0.3  # điểm khớp mờ hơn mức này (bị che, ra ngoài khung) thì bỏ qua
LYING_ANGLE = 60  # thân lệch khỏi phương thẳng đứng từ 60° trở lên coi là nằm


def _mid(kpts, idx):
    """Trung điểm các điểm khớp nhìn rõ trong idx; không có điểm nào rõ thì None."""
    pts = [kpts[i] for i in idx if kpts[i][2] >= MIN_KPT_CONF]
    if not pts:
        return None
    return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)


def is_lying(box, kpts):
    """box = (x1, y1, x2, y2); kpts = 17 dòng (x, y, conf). True nếu người này đang nằm.

    Hai điều kiện cùng đúng:
    - Khung người rộng hơn cao (thay cho "hông gần sàn" vì camera không biết sàn ở đâu).
    - Trục thân (giữa vai → giữa hông) gần nằm ngang.
    """
    x1, y1, x2, y2 = box
    if x2 - x1 < y2 - y1:
        return False
    shoulder, hip = _mid(kpts, SHOULDERS), _mid(kpts, HIPS)
    if shoulder is None or hip is None:
        return False  # không thấy thân thì không đoán
    dx, dy = abs(shoulder[0] - hip[0]), abs(shoulder[1] - hip[1])
    return math.degrees(math.atan2(dx, dy)) >= LYING_ANGLE


class FallTimer:
    """Đếm thời gian nằm liên tục của 1 camera.

    Mất dấu ngắn (≤ gap giây, vd người đi ngang che khuất) không tính là đã đứng dậy.
    """

    def __init__(self, need_seconds, gap=1.0):
        self.need = need_seconds
        self.gap = gap
        self.since = None  # lúc bắt đầu nằm
        self.last = None  # lần cuối thấy nằm

    def update(self, now, lying):
        """Gọi mỗi lần chạy model; trả True khi đã nằm đủ need_seconds."""
        if lying:
            if self.since is None:
                self.since = now
            self.last = now
        elif self.since is not None and now - self.last > self.gap:
            self.since = None
        return self.since is not None and now - self.since >= self.need

    def elapsed(self, now):
        """Số giây đã nằm liên tục (0 nếu không nằm) — để vẽ "Đang nằm 3,2 / 10 giây"."""
        return 0.0 if self.since is None else now - self.since

    def reset(self):
        self.since = None
