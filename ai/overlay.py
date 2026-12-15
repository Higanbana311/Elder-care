"""Vẽ cách AI nhận diện lên khung hình (để demo và làm ảnh / clip bằng chứng dễ hiểu).

- Bộ xương 17 điểm khớp do YOLO26-pose trả về (vẽ bằng hàm có sẵn của Ultralytics).
- Khung từng người: xanh = đứng / ngồi, vàng = đang nằm (đang đếm), đỏ = đã báo ngã.
- Dải trên cùng: trạng thái của luật ngã ("Đang nằm 3,2 / 10 giây"...), giờ, ngưỡng đang dùng.
Chữ tiếng Việt vẽ bằng Pillow (OpenCV không có dấu).
"""
from datetime import datetime

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GREEN = (46, 160, 67)
YELLOW = (230, 170, 0)
RED = (215, 38, 38)
GRAY = (110, 110, 110)


def _font(size):
    for name in ('arialbd.ttf', 'C:/Windows/Fonts/arialbd.ttf', 'DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


FONT = _font(15)
FONT_BIG = _font(18)


def status_of(lying_seconds, need_seconds, has_person, reported):
    """(chữ, màu) của dải trạng thái."""
    if reported:
        return 'PHÁT HIỆN NGÃ – đã gửi sự cố lên trung tâm', RED
    if lying_seconds > 0:
        return f'Đang nằm {lying_seconds:.1f} / {need_seconds:.0f} giây'.replace('.', ','), YELLOW
    if has_person:
        return 'Bình thường – không có ai nằm', GREEN
    return 'Không thấy người', GRAY


def draw(frame, result, people, status, color, min_conf, need_seconds):
    """frame: ảnh BGR; result: kết quả Ultralytics; people: [(box, conf, lying)]. Trả ảnh BGR mới."""
    img = frame.copy()
    if result is not None and result.keypoints is not None:
        img = result.plot(img=img, boxes=False, labels=False, conf=False, kpt_radius=4)  # chỉ bộ xương
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(pil)
    for (x1, y1, x2, y2), conf, lying in people:
        c = (RED if color == RED else YELLOW) if lying else GREEN
        d.rectangle((x1, y1, x2, y2), outline=c, width=3)
        label = f'{"Nằm" if lying else "Đứng / ngồi"} {conf:.2f}'
        w = d.textlength(label, font=FONT) + 10
        top = max(0, y1 - 22)
        d.rectangle((x1, top, x1 + w, top + 22), fill=c)
        d.text((x1 + 5, top + 3), label, font=FONT, fill='white')
    width = pil.width
    d.rectangle((0, 0, width, 34), fill=color)
    d.text((10, 7), status, font=FONT_BIG, fill='white')
    info = f'YOLO26-pose · ngã = nằm ≥ {need_seconds:.0f} s, tin cậy ≥ {min_conf:.1f} · {datetime.now():%H:%M:%S}'
    d.rectangle((0, pil.height - 24, width, pil.height), fill=(0, 0, 0))
    d.text((10, pil.height - 20), info, font=FONT, fill='white')
    return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)
