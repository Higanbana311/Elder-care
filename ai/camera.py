"""Mỗi camera 1 luồng: đọc RTSP, chạy YOLO26-pose mỗi 0,2 s, áp luật ngã, báo trạng thái camera (LLD §2.6)."""
import logging
import os
import subprocess
import tempfile
import threading
import time
from collections import deque
from datetime import datetime, timezone

# Đọc RTSP qua TCP: ổn định hơn UDP qua Wi-Fi. Phải đặt trước khi mở luồng.
os.environ.setdefault('OPENCV_FFMPEG_CAPTURE_OPTIONS', 'rtsp_transport;tcp')
import cv2  # noqa: E402

from fall_rule import FallTimer, is_lying  # noqa: E402

log = logging.getLogger('camera')

STEP = 0.2  # giây giữa 2 lần chạy model
CLIP_SECONDS = 10  # độ dài clip gửi kèm
COOLDOWN = 60  # nghỉ sau mỗi lần báo ngã, tránh báo lặp khi NCT còn nằm
OFFLINE_AFTER = 30  # mất hình quá 30 s thì báo OFFLINE
RETRY_WAIT = 5  # chờ trước khi mở lại luồng
FRAME_WIDTH = 640  # thu nhỏ khung hình: model chạy ở 640, bộ đệm clip nhẹ RAM


class Detector:
    """Model dùng chung cho mọi camera; khóa để 2 luồng không gọi model cùng lúc."""

    def __init__(self, model_path, min_conf):
        from ultralytics import YOLO

        self.model = YOLO(model_path)
        self.min_conf = min_conf
        self.lock = threading.Lock()

    def lying_confidence(self, frame):
        """Độ tin cậy cao nhất trong số người đang nằm; không ai nằm thì 0."""
        with self.lock:
            r = self.model(frame, conf=self.min_conf, verbose=False)[0]
        if r.keypoints is None:
            return 0.0
        best = 0.0
        for box, conf, kpts in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), r.keypoints.data.tolist()):
            if is_lying(box, kpts):
                best = max(best, conf)
        return best


def shrink(frame):
    h, w = frame.shape[:2]
    if w <= FRAME_WIDTH:
        return frame
    new_h = int(h * FRAME_WIDTH / w) // 2 * 2  # H.264 cần cạnh chẵn
    return cv2.resize(frame, (FRAME_WIDTH, new_h))


def encode_mp4(frames, fps):
    """Ghép khung hình thành MP4 H.264 (trình duyệt phát được; mp4v của OpenCV thì không). Cần ffmpeg trong PATH."""
    h, w = frames[0].shape[:2]
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, 'clip.mp4')
        subprocess.run(
            ['ffmpeg', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{w}x{h}', '-r', str(fps),
             '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out],
            input=b''.join(f.tobytes() for f in frames), check=True, capture_output=True, timeout=60,
        )
        with open(out, 'rb') as f:
            return f.read()


class CameraWatcher(threading.Thread):
    def __init__(self, cam, detector, backend, fall_seconds):
        super().__init__(daemon=True, name='cam-' + cam['id'])
        self.cam = cam
        self.detector = detector
        self.backend = backend
        self.stopped = threading.Event()
        self.frames = deque(maxlen=int(CLIP_SECONDS / STEP))  # chỉ giữ khung đã đưa qua model (5 hình/giây)
        self.timer = FallTimer(fall_seconds)
        self.cooldown_until = 0.0
        self.status = None

    def stop(self):
        self.stopped.set()

    def run(self):
        cam_id = self.cam['id']
        last_ok = time.monotonic()
        while not self.stopped.is_set():
            cap = cv2.VideoCapture(self.cam['rtspUrl'], cv2.CAP_FFMPEG,
                                   [cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 10000])
            last_step = 0.0
            while not self.stopped.is_set():
                ok, frame = cap.read()  # đọc mọi khung để luồng không bị dồn trễ
                if not ok:
                    break
                now = time.monotonic()
                last_ok = now
                self.set_status('ONLINE')
                if now - last_step >= STEP:
                    last_step = now
                    self.process(shrink(frame), now)
            cap.release()
            if self.stopped.is_set():
                break
            # Đứt luồng: hình cũ không còn liền mạch với hình sau khi nối lại
            self.frames.clear()
            self.timer.reset()
            if time.monotonic() - last_ok > OFFLINE_AFTER:
                self.set_status('OFFLINE')
            log.info('Camera %s: mất luồng, thử lại sau %d s', cam_id, RETRY_WAIT)  # không log rtspUrl: có mật khẩu
            self.stopped.wait(RETRY_WAIT)

    def process(self, frame, now):
        self.frames.append(frame)
        if now < self.cooldown_until:
            return
        conf = self.detector.lying_confidence(frame)
        if not self.timer.update(now, conf > 0):
            return
        self.timer.reset()
        self.cooldown_until = now + COOLDOWN
        log.warning('Camera %s: phát hiện ngã (độ tin cậy %.2f)', self.cam['id'], conf)
        image = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])[1].tobytes()
        detected_at = datetime.now(timezone.utc).isoformat()
        # Gửi ở luồng riêng: thử lại có thể mất ~15 s, không được chặn việc đọc RTSP
        threading.Thread(target=self.send, args=(detected_at, conf, image, list(self.frames)), daemon=True).start()

    def send(self, detected_at, conf, image, frames):
        clip = None
        try:
            clip = encode_mp4(frames, round(1 / STEP))
        except (OSError, subprocess.SubprocessError) as e:
            log.warning('Camera %s: không tạo được clip, chỉ gửi ảnh (%s)', self.cam['id'], e)
        self.backend.send_detection(self.cam['id'], detected_at, conf, image, clip)

    def set_status(self, status):
        if status == self.status:
            return
        # shortcut: gửi lỗi thì không gửi lại tới lần đổi trạng thái sau; nếu backend hay sập thì thêm gửi lại định kỳ.
        self.status = status
        self.backend.set_status(self.cam['id'], status)
