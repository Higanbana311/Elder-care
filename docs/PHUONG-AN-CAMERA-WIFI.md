# Phương án camera Wi-Fi — camera Imou qua cloud của hãng

> Viết lại 2026-12-17 theo code (`backend/src/services/imou.service.js`, `imouLive.service.js`, `cameras.service.js`,
> `apps/mobile/lib/family_mode/f11_camera_form_screen.dart`). Thiết kế: HLD ADR-30, api-spec #23–#26, LLD §1.6, §4.7.

## 1. Vì sao có phương án này

Góp ý của GV: **"người nhà chỉ cần quét QR và cho phép"**. Camera RTSP buộc người nhà biết địa chỉ `rtsp://user:pass@IP/…` và
camera phải cùng mạng với máy chủ (PC nhóm). Camera Wi-Fi **Imou** đã kết nối cloud của hãng nên camera ở nhà nào, mạng nào
cũng được — ElderCare chỉ cần gắn camera vào **tài khoản nhà phát triển ElderCare** trên **Imou Open Platform**.

Camera RTSP vẫn giữ (loại "Camera khác (RTSP)") cho camera hãng khác.

## 2. Người nhà làm gì (F11)

1. F10 → **Thêm camera** → chọn **Camera Imou**.
2. Bấm **quét mã dưới đáy camera** → app điền **số serial** (S/N) và **mã thiết bị (Safety Code)**; nhập tay cũng được.
3. Nhập tên, vị trí phòng → **Lưu**. Camera hiện chip **"Chờ duyệt"** cho tới khi Admin duyệt ở C12 (push `CAMERA_APPROVED` /
   `CAMERA_REJECTED`).

Lỗi hay gặp (hiện dưới đúng ô):

| Ô | Câu lỗi | Cách sửa |
|---|---------|----------|
| serial | Không tìm thấy camera Imou có số serial này | Kiểm lại S/N trên tem |
| serial | Camera đang thuộc tài khoản Imou Life khác… | Xóa camera trong app Imou Life rồi thêm lại |
| serial | Số serial đã gắn với camera khác | Camera đã có trong ElderCare (của NCT nào đó) |
| deviceCode | Mã thiết bị không đúng hoặc camera chưa kết nối Internet | Kiểm Safety Code; bật camera, nối Wi-Fi |
| provider | Máy chủ chưa cấu hình camera Imou | Backend thiếu `IMOU_APP_ID` / `IMOU_APP_SECRET` |

Safety Code **chỉ dùng lúc gắn, không lưu**. Serial không đổi được khi sửa (muốn đổi: xóa và thêm lại). Xóa camera → backend gỡ
camera khỏi tài khoản ElderCare để người nhà gắn lại vào Imou Life được.

## 3. Backend làm gì

| Việc | Hàm | API Imou Open Platform |
|------|-----|------------------------|
| Lấy token tài khoản nhà phát triển (nhớ tới 5 phút trước khi hết hạn) | `imou.token()` | `accessToken` |
| Gắn camera (F11 lưu) | `imou.bind(serial, code)` | `v2/device.bindstate.get` → `bindDevice` |
| Gỡ camera (F11 xóa, xóa hồ sơ NCT) | `imou.unbind(serial)` | `unBindDevice` |
| Camera có online không (job 60 s, lúc lưu, lúc mở xem) | `imou.isOnline(serial)` | `deviceOnline` |
| Link HLS xem trực tiếp (luồng phụ H.264, link `http`) | `imou.liveUrl(serial)` | `bindDeviceLive` / `getLiveStreamInfo` |

Mọi lời gọi ký HMAC-SHA256 (khóa = `sha256(appSecret)`), gửi tới `https://openapi-<IMOU_DATACENTER>.easy4ip.com/openapi/<method>`.

- **Trạng thái:** `jobs/deviceMonitor.js` mỗi 60 giây gọi `cameras.refreshImouStatus()` → đổi ONLINE / OFFLINE (OFFLINE thì push
  `DEVICE_OFFLINE` người thân). Camera Imou **không** cần dịch vụ AI để báo trạng thái.
- **Xem trực tiếp (FR-41):** #26 trả `hlsUrl = <PUBLIC_URL>/live/imou/cam_<id>/index.m3u8?token=…`. Backend tải playlist của cloud,
  đổi địa chỉ từng đoạn thành `…/seg?u=<base64url>&token=…` và chuyển tiếp đoạn video; chỉ chuyển tới máy chủ
  `*.imoulife.com` / `*.easy4ipcloud.com` (chặn SSRF). Link cloud hết hạn → tự lấy lại, thử lại 1 lần. **Không cần MediaMTX.**
- **Phát hiện ngã (FR-30):** #77 trả `rtspUrl` = link HLS của cloud cho camera Imou đã duyệt; dịch vụ AI đọc bằng OpenCV như RTSP.
  Chỉ nên **một máy** trong nhóm chạy AI (tránh trùng ảnh / clip bằng chứng).

## 4. Cấu hình

`backend/.env` (không commit — khóa demo xin riêng người phụ trách phần camera):

```
IMOU_APP_ID=
IMOU_APP_SECRET=
IMOU_DATACENTER=sg
```

Bỏ trống → chỉ dùng được camera RTSP (thêm camera Imou báo lỗi ô `provider`).

## 5. Đánh đổi

- Phụ thuộc cloud Imou và khóa Imou Open Platform của nhóm (bản demo).
- Lần đầu đọc link HLS, cloud mất 10–15 giây để bật luồng (`imou.warmUp` gọi trước).
- Camera phải được gỡ khỏi Imou Life trước khi thêm vào ElderCare (một camera chỉ thuộc một tài khoản).
