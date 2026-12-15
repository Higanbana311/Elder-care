"""Dịch vụ AI phát hiện ngã qua camera (FR-30). Chạy: .venv\\Scripts\\python main.py

Mỗi 60 s hỏi backend danh sách camera cần phân tích (#77), mở / đóng luồng cho từng camera.
Phát hiện ngã → POST /internal/detections (#78). Camera đọc được / mất luồng → PUT /internal/cameras/:id/status (#79).
"""
import logging
import os
import subprocess
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()  # nạp ai/.env trước khi import camera (camera.py đọc AI_DRAW lúc import)

from camera import CameraWatcher, Detector  # noqa: E402
BACKEND_URL = os.environ.get('BACKEND_URL', 'http://localhost:3000/api/v1').rstrip('/')
AI_SERVICE_TOKEN = os.environ['AI_SERVICE_TOKEN']  # trùng với backend/.env
MODEL = os.environ.get('MODEL', 'yolo26n-pose.pt')  # lần đầu chạy Ultralytics tự tải về
FALL_CONFIDENCE = float(os.environ.get('FALL_CONFIDENCE', '0.6'))  # CFG-07
FALL_SECONDS = float(os.environ.get('FALL_SECONDS', '10'))  # CFG-07
REFRESH = 60  # giây giữa 2 lần lấy danh sách camera
# AI_SHOW=1: mở cửa sổ xem trực tiếp hình đã vẽ khung người và trạng thái luật ngã (demo trên máy chạy AI)
SHOW = os.environ.get('AI_SHOW', '0') == '1'

log = logging.getLogger('ai')


class Backend:
    def __init__(self, url, token):
        self.url = url
        self.http = requests.Session()
        self.http.headers['X-Service-Token'] = token

    def cameras(self):
        r = self.http.get(self.url + '/internal/cameras', timeout=10)
        r.raise_for_status()
        return r.json()['data']

    def set_status(self, cam_id, status):
        try:
            self.http.put(f'{self.url}/internal/cameras/{cam_id}/status', json={'status': status}, timeout=10).raise_for_status()
            log.info('Camera %s: %s', cam_id, status)
        except requests.RequestException as e:
            log.warning('Camera %s: không báo được trạng thái %s (%s)', cam_id, status, e)

    def send_detection(self, cam_id, detected_at, conf, image, clip):
        """Thử 3 lần, mỗi lần cách 5 s (LLD §2.6)."""
        files = {'image': ('fall.jpg', image, 'image/jpeg')}
        if clip:
            files['clip'] = ('fall.mp4', clip, 'video/mp4')
        data = {'cameraId': cam_id, 'detectedAt': detected_at, 'confidence': f'{conf:.2f}'}
        for attempt in range(1, 4):
            try:
                r = self.http.post(self.url + '/internal/detections', data=data, files=files, timeout=60)
                r.raise_for_status()
                log.info('Camera %s: đã gửi, sự cố %s', cam_id, r.json()['data']['incidentId'])
                return
            except requests.RequestException as e:
                log.warning('Camera %s: gửi lần %d lỗi (%s)', cam_id, attempt, e)
                if attempt < 3:
                    time.sleep(5)
        log.error('Camera %s: bỏ phát hiện lúc %s sau 3 lần gửi lỗi', cam_id, detected_at)


def wait(seconds, watchers):
    """Chờ tới lần lấy danh sách camera sau; AI_SHOW=1 thì vừa chờ vừa hiện cửa sổ của từng camera."""
    if not SHOW:
        time.sleep(seconds)
        return
    import cv2

    end = time.monotonic() + seconds
    while time.monotonic() < end:
        for w in list(watchers.values()):
            if w.latest is not None:
                cv2.imshow(f"ElderCare AI - {w.cam.get('name') or w.cam['id']}", w.latest)
        cv2.waitKey(50)  # OpenCV chỉ vẽ cửa sổ trong waitKey


def quiet_ffmpeg():
    """Tắt log lỗi của ffmpeg ("[tcp @ ...] Failed to resolve hostname...") — camera mất luồng đã có log riêng.

    OpenCV chỉ đọc OPENCV_FFMPEG_LOGLEVEL có sẵn lúc tiến trình khởi động (đặt bằng os.environ sau đó không ăn trên Windows),
    nên đặt biến rồi chạy lại chính main.py một lần. True = đã chạy bản con, bản cha thoát.
    """
    if 'OPENCV_FFMPEG_LOGLEVEL' in os.environ:
        return False
    env = {**os.environ, 'OPENCV_FFMPEG_LOGLEVEL': '-8'}
    try:
        sys.exit(subprocess.call([sys.executable, *sys.argv], env=env))
    except KeyboardInterrupt:  # Ctrl+C tới cả bản con; bản cha chỉ thoát êm
        sys.exit(0)


def main():
    sys.stderr.reconfigure(encoding='utf-8')  # Windows ghi log ra file / ống dẫn bằng cp1252 làm vỡ chữ Việt
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    backend = Backend(BACKEND_URL, AI_SERVICE_TOKEN)
    detector = Detector(MODEL, FALL_CONFIDENCE)
    log.info('Đã nạp model %s, ngã = nằm ≥ %.0f s với độ tin cậy ≥ %.2f', MODEL, FALL_SECONDS, FALL_CONFIDENCE)
    watchers = {}
    while True:
        try:
            wanted = {c['id']: c for c in backend.cameras()}
        except requests.RequestException as e:
            log.warning('Không lấy được danh sách camera (%s)', e)
            wait(REFRESH, watchers)
            continue
        # Camera bị tắt / hết gói / đổi địa chỉ → dừng luồng cũ
        for cam_id, w in list(watchers.items()):
            if cam_id not in wanted or wanted[cam_id]['rtspUrl'] != w.cam['rtspUrl']:
                w.stop()
                del watchers[cam_id]
                if SHOW:
                    import cv2

                    cv2.destroyAllWindows()
                log.info('Camera %s: ngừng phân tích', cam_id)
        for cam_id, cam in wanted.items():
            if cam_id not in watchers:
                watchers[cam_id] = CameraWatcher(cam, detector, backend, FALL_SECONDS)
                watchers[cam_id].start()
                log.info('Camera %s: bắt đầu phân tích', cam_id)
        wait(REFRESH, watchers)


if __name__ == '__main__':
    quiet_ffmpeg()
    main()
