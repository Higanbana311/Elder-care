"""Kiểm luật ngã, không cần GPU / camera. Chạy: .venv\\Scripts\\python test_fall_rule.py"""
from fall_rule import FallTimer, is_lying


def person(shoulder, hip, conf=0.9):
    """17 điểm khớp, chỉ đặt vai (5, 6) và hông (11, 12); các điểm khác mờ."""
    k = [(0, 0, 0.0)] * 17
    k[5] = k[6] = (*shoulder, conf)
    k[11] = k[12] = (*hip, conf)
    return k


# Đứng: vai ngay trên hông, khung cao hơn rộng
assert not is_lying((100, 0, 160, 200), person((130, 40), (130, 110)))
# Nằm: vai và hông ngang nhau, khung rộng hơn cao
assert is_lying((0, 100, 200, 160), person((40, 130), (110, 135)))
# Khung rộng (vd ngồi dang tay) nhưng thân thẳng đứng → không nằm
assert not is_lying((0, 0, 200, 150), person((100, 30), (100, 100)))
# Không thấy rõ vai / hông → không đoán
assert not is_lying((0, 100, 200, 160), person((40, 130), (110, 135), conf=0.1))

# Nằm đủ 10 s mới báo
t = FallTimer(10)
assert not t.update(0, True)
assert not t.update(9.8, True)
assert t.update(10, True)
# Mất dấu 0,6 s (bị che) vẫn tính liên tục
t = FallTimer(10)
for i in range(50):  # mỗi 0,2 s như dịch vụ thật; 5,0–5,6 s không thấy nằm
    now = i * 0.2
    t.update(now, not 5.0 <= now <= 5.6)
assert t.update(10, True)
# Đứng dậy quá 1 s thì đếm lại từ đầu
t = FallTimer(10)
t.update(0, True)
t.update(5, True)
t.update(6.5, False)
assert not t.update(7, True)
assert not t.update(16.9, True)
assert t.update(17, True)

print('OK')
