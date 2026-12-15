# MediaMTX — xem camera trực tiếp (FR-41)

Chuyển luồng RTSP của camera IP sang HLS để app (F12) và CMS (C05, C07) xem được. Backend quyết định ai được xem:

> **Camera Imou không cần MediaMTX** (2026-12-16): backend chuyển tiếp thẳng HLS của cloud Imou (`imouLive.service`), chỉ cần
> khoá `IMOU_*` trong `backend/.env`. MediaMTX chỉ còn cần cho camera loại "Camera khác (RTSP)".

- `POST /api/v1/cameras/:id/live` (#26) cấp token xem 5 phút.
- MediaMTX hỏi `POST /api/v1/internal/live-auth` (#80) mỗi lần có người đọc luồng.

## Chạy

```powershell
docker run -d --name mediamtx --restart unless-stopped `
  -p 127.0.0.1:8888:8888 -p 127.0.0.1:9997:9997 `
  -v ${PWD}/mediamtx/mediamtx.yml:/mediamtx.yml `
  bluenviron/mediamtx:1
```

Rồi đặt trong `backend/.env`:

```
MEDIAMTX_API=http://localhost:9997
MEDIAMTX_HLS=http://localhost:8888
```

### Không có Docker (Windows)

Tải `mediamtx_<phiên bản>_windows_amd64.zip` ở https://github.com/bluenviron/mediamtx/releases, giải nén (chỉ cần
`mediamtx.exe`), rồi chạy từ thư mục gốc dự án:

```powershell
& "<thư mục giải nén>\mediamtx.exe" mediamtx\mediamtx.local.yml
```

`mediamtx.local.yml` giống `mediamtx.yml` nhưng hỏi token ở `127.0.0.1:3000` (không qua `host.docker.internal`) và chỉ nghe ở
`127.0.0.1`. Camera khai địa chỉ RTSP thật của nó (vd `rtsp://admin:<mã>@192.168.0.116:554/cam/realmonitor?channel=1&subtype=1`
với Imou): MediaMTX chạy trên chính máy nên kéo thẳng từ camera, không cần MediaMTX trung gian. Máy chạy MediaMTX phải
cùng mạng Wi-Fi với camera.

Chỉ mở 8888 / 9997 cho `127.0.0.1`: người xem đi qua backend (`<PUBLIC_URL>/live/...`), backend chuyển tiếp sang 8888.
Khởi động lại backend sau khi MediaMTX chạy (backend khai lại đường của mọi camera lúc khởi động).

## Thử khi chưa có camera thật

Một MediaMTX thứ hai đóng vai camera, ffmpeg phát hình thử vào đó:

```powershell
docker run -d --name fakecam -p 8555:8554 bluenviron/mediamtx:1
ffmpeg -re -f lavfi -i testsrc=size=640x360:rate=15 -c:v libx264 -preset ultrafast -tune zerolatency -g 30 -rtsp_transport tcp -f rtsp rtsp://localhost:8555/cam
```

Thêm camera ở F11 với địa chỉ `rtsp://host.docker.internal:8555/cam`. Camera chỉ xem được khi `ONLINE`; chưa có dịch vụ AI
báo trạng thái thì gọi `PUT /api/v1/internal/cameras/<id>/status` `{ "status": "ONLINE" }` (header `X-Service-Token`).
