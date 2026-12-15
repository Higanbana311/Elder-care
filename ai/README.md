# Dịch vụ AI — phát hiện ngã qua camera (FR-30)

Đọc luồng RTSP của camera, dùng **YOLO26-pose** (model có sẵn, không train) tìm người và 17 điểm khớp,
rồi áp luật: **thân nằm ngang + khung người rộng hơn cao, độ tin cậy ≥ 0,6, liên tục ≥ 10 giây** (CFG-07) → báo ngã.

| File | Việc |
|------|------|
| `main.py` | Mỗi 60 s lấy danh sách camera từ backend (#77), mở / đóng luồng cho từng camera; gọi API nội bộ |
| `camera.py` | 1 luồng / camera: đọc RTSP, chạy model mỗi 0,2 s, giữ 10 s hình gần nhất, cắt clip MP4, báo ONLINE / OFFLINE (#79) |
| `fall_rule.py` | Luật "nằm" và bộ đếm thời gian nằm — phần duy nhất cần hiểu để giải thích cách phát hiện |
| `overlay.py` | Vẽ khung người, bộ xương 17 khớp và trạng thái luật ngã lên ảnh / clip bằng chứng và cửa sổ demo |
| `test_fall_rule.py` | Kiểm luật, không cần GPU / camera |

Phát hiện ngã → `POST /internal/detections` (#78) kèm ảnh JPG + clip 10 s, thử lại 3 lần mỗi 5 s; sau đó nghỉ 60 s ở camera đó
(NCT còn nằm thì không báo lặp; backend gộp vào sự cố đang mở).

## Cài

Cần Python 3.12, **ffmpeg** trong PATH (để ghép clip H.264), GPU NVIDIA (không có thì chạy CPU, chậm hơn).

```powershell
cd ai
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env   # điền AI_SERVICE_TOKEN giống backend/.env
```

## Chạy

```powershell
.venv\Scripts\python test_fall_rule.py   # in OK
.venv\Scripts\python main.py
```

Backend phải đang chạy. Chỉ camera **bật giám sát** của NCT **có gói còn hiệu lực** mới được phân tích (QT-11).

## Xem cách AI nhận diện (demo)

Ảnh và clip gửi kèm sự cố (C06, C07) đã được **vẽ sẵn** bộ xương 17 khớp và khung từng người:
khung **xanh** = đứng / ngồi, **vàng** = đang nằm (dải trên ghi "Đang nằm 3,2 / 10 giây"), **đỏ** = đã báo ngã.
Hình vẽ lấy đúng kết quả model và bộ đếm dùng để quyết định báo ngã. Muốn gửi ảnh trần thì đặt `AI_DRAW=0`.

Mở cửa sổ xem trực tiếp trên máy chạy AI (cùng một lần đọc camera, không chạy model thêm):

```powershell
$env:AI_SHOW = '1'; .venv\Scripts\python main.py
```

## Thử khi chưa có camera thật

Dùng camera giả như `mediamtx/README.md`, nhưng phát một ảnh có người nằm thay cho hình thử. Ví dụ xoay ảnh mẫu của Ultralytics 90°
cho người trong ảnh thành nằm ngang:

```powershell
docker run -d --name fakecam -p 8555:8554 bluenviron/mediamtx:1
$img = .venv\Scripts\python -c "import ultralytics, os; print(os.path.join(os.path.dirname(ultralytics.__file__), 'assets', 'zidane.jpg'))"
ffmpeg -re -loop 1 -i $img -vf "transpose=1,scale=640:-2,fps=15" -c:v libx264 -preset ultrafast -tune zerolatency -g 30 -rtsp_transport tcp -f rtsp rtsp://localhost:8555/cam
```

Camera thêm ở F11 với địa chỉ `rtsp://localhost:8555/cam` (dịch vụ AI chạy trên máy, không trong Docker). Sau ~10 giây log báo
"phát hiện ngã", C06 trên CMS hiện sự cố mới có ảnh và clip.

## Giới hạn đã biết

- Luật chỉ nhìn tư thế: người **nằm ngủ trên sàn / sofa trong tầm camera** đủ 10 giây cũng bị báo. Camera nên đặt không nhìn thẳng giường.
- Camera đặt trên trần nhìn thẳng xuống thì thân người không "ngang" trong ảnh → luật không đúng. Đặt camera ở góc tường, cao 2–2,5 m.
- Clip là 10 s **trước lúc báo** (LLD §2.6), cũng là lúc NCT bắt đầu nằm: động tác ngã chỉ lọt vào vài khung đầu, có khi không có.
  Muốn thấy rõ lúc ngã thì tăng `CLIP_SECONDS` trong `camera.py` lên 15 (clip vẫn dưới giới hạn 20 MB).
- Clip 5 hình / giây (chỉ giữ khung đã đưa qua model) để tiết kiệm RAM.
