# Checklist test vòng tay end-to-end (vòng thật + máy thật)

Mục tiêu: chứng minh luồng vòng tay → máy NCT → backend → máy người thân / CMS chạy được trên phần cứng thật
(FR-14, FR-31, FR-32, FR-33, FR-34). Đánh dấu `[x]` khi đạt, ghi lỗi ngay dưới dòng đó.

Ngày test: ______ · Người test: ______ · Bản app: ______ · Commit firmware: ______

## 0. Chuẩn bị

- [ ] Vòng đã nạp firmware với `BAND_CODE` = mã in trên hộp (mặc định `EC-0001`, [band.ino](../firmware/band/band.ino) dòng 15).
      Serial Monitor 115200 lúc bật thấy `fall self-test: PASS`.
- [ ] Pin vòng đầy. Rút cáp USB khi test (chạy bằng pin, để thấy đúng mức pin).
- [ ] Backend + CMS đang chạy trên PC ntduy, 2 máy vào được `https://eldercare.tail123264.ts.net`.
- [ ] Đã chạy `npm run seed` (tài khoản mẫu: xem [seed.js](../backend/scripts/seed.js)).
- [ ] **Máy A (NCT):** Android thật, Bluetooth bật, đã cài bản app mới.
- [ ] **Máy B (người thân):** Android thật hoặc emulator, đăng nhập tài khoản người thân mẫu.
- [ ] NCT mẫu có gói **Advanced** còn hạn (mua ở F15 → nếu không vào được sandbox VNPay thì `npm run fake-ipn <orderId>`).
      Không có Advanced thì vòng không ghép được (#27) và nhịp tim bị từ chối (#46 → `PLAN_REQUIRED`).
- [ ] CMS: đăng nhập Admin, C12 đã có vòng `EC-0001` trong kho (trạng thái trong kho, chưa gán).
      C13: NCT mẫu đã giao cho nhân viên theo dõi.

## 1. Ghép vòng (FR-14)

- [ ] Máy B: F06 → Vòng tay (F13) → quét QR trên hộp (hoặc nhập `EC-0001`) → ghép thành công.
- [ ] C12: vòng chuyển sang đã gán, đúng NCT.
- [ ] Máy A: ghép máy NCT (E01 quét QR → E02 cấp quyền) → vào E03.
- [ ] E02 trên Android 12+: có hỏi quyền **Thiết bị lân cận** (Bluetooth), quyền thông báo, quyền vị trí.

## 2. Kết nối BLE

- [ ] E03 dòng trạng thái vòng: `off` → trong ≤ 40 s chuyển sang **đang đo** (đang đeo) hoặc **chưa đeo**.
- [ ] Thanh thông báo máy A có "ElderCare đang bảo vệ" (dịch vụ nền).
- [ ] Đặt cạnh một vòng khác / đổi `BAND_CODE` sai: app **không** nối nhầm (app đọc đặc tính mã vòng rồi mới nhận).
- [ ] Tắt màn hình máy A 5 phút → mở lại: vẫn đang kết nối, nhịp tim vẫn lên F14.
- [ ] Tắt Bluetooth máy A → bật lại: app tự nối lại, không phải mở lại app.

## 3. Nhịp tim, SpO2, đang đeo (FR-31)

App gửi mỗi 3 s (CFG-04). Ngưỡng bất thường ở backend: dưới 45 hoặc trên 130 bpm, xét trong 2 phút, cần ≥ 6 bản ghi
([constants.js](../backend/src/config/constants.js)).

- [ ] Đeo vòng, ngồi yên 1 phút → F14 (máy B) và C04/C05 (CMS) có điểm mới, nhịp tim hợp lý (so với đồng hồ / máy đo SpO2 kẹp ngón).
      Ghi lại: vòng ___ bpm / máy đo ___ bpm · SpO2 vòng ___ / máy đo ___
- [ ] Tháo vòng ra → E03 và F13 báo **chưa đeo** trong vài giây; F14 không vẽ nhịp tim sai (không có số rác).
- [ ] Đeo lại → quay về **đang đo**.
- [ ] Nhịp tim cao: chạy bộ tại chỗ 2–3 phút rồi đeo đo ngay → nếu vượt 130 bpm đủ 2 phút thì có cảnh báo bất thường.
      Khó đạt thì bỏ qua, luồng cảnh báo đã thử với dữ liệu giả.
- [ ] Gửi bù: tắt Wi-Fi/4G máy A 3 phút → bật lại → F14 có đủ điểm trong 3 phút đó (không bị lỗ).

## 4. Nút SOS trên vòng (FR-32)

- [ ] Giữ nút **3 s** → máy A tự bật app lên E04 (kể cả khi đang tắt màn hình).
- [ ] Máy B đổ chuông như báo thức.
- [ ] CMS C06 có sự cố mới `cause=SOS`, mở C07 thấy đúng NCT, có vị trí GPS.
- [ ] Bấm nhanh < 3 s → **không** báo. Giữ 10 s → chỉ báo **1 lần** (phải thả ra mới bấm lại được).

## 5. Phát hiện ngã (FR-34)

Thuật toán ([fall.h](../firmware/band/fall.h)): rơi (< 0,4 g) → va chạm (> 2,5 g) trong 1 s → nằm yên 2 s. Chỉ báo khi
đang đeo hoặc vừa đeo trong 10 s trước (D-60), sau mỗi lần báo nghỉ 30 s. Cần gói Advanced (không có thì app bỏ qua FALL).

Cách thử dễ nhất: dán mạch lên bìa cứng, áp ngón tay lên cảm biến nhịp tim tới khi Serial báo `worn 1`, bỏ tay ra rồi
**trong 10 s** thả rơi 40–50 cm xuống gối gấp đôi, để yên 3 s. Hoặc người test trẻ đeo vòng và
khuỵu/ngã xuống nệm dày. **Không** cho người lớn tuổi ngã thật.

- [ ] Ngã xuống nệm, nằm yên 3 s → sự cố `cause=FALL` trên C06, máy B đổ chuông.
      Đạt ___ / 5 lần ngã.
- [ ] Cử động thường **không** báo nhầm: đi bộ 2 phút, vẫy tay, vỗ tay mạnh, ngồi phịch xuống ghế, đặt tay lên bàn.
      Số lần báo nhầm: ___
- [ ] Ngã rồi đứng dậy ngay (cử động trong 2 s) → không báo.
- [ ] Vòng không đeo (tháo ra > 10 s) thả rơi xuống gối → **không** báo, Serial in `FALL bo qua: vong khong deo` (D-60).
- [ ] Nếu bắt không đủ / báo nhầm nhiều: chỉnh `FREEFALL_G`, `IMPACT_G` trong `fall.h`, chạy lại self-test, nạp lại, test lại mục này.
      Cảm biến thật là MPU6500 (WHO_AM_I 0x70) nên ngưỡng có thể khác MPU6050.

## 6. Mất kết nối, pin yếu (FR-33)

Backend coi là mất kết nối khi **2 phút** không có dữ liệu, job quét mỗi 60 s → chờ tối đa ~3 phút.

- [ ] Tắt vòng (hoặc mang vòng ra xa > 20 m) → E03 về `off` ngay; sau ≤ 3 phút máy B nhận push **mất kết nối**,
      F13 hiện "Mất kết nối". Push chỉ đến **1 lần**, không lặp.
- [ ] Mang vòng lại gần → app tự nối lại, F13 về "Đã kết nối". Tắt lần nữa → lại có push (cờ đã được đặt lại).
- [ ] Pin yếu: để vòng chạy tới < 20 % (hoặc test bằng pin gần cạn) → E03 hiện **pin yếu**.

## 7. Gỡ vòng (FR-14)

- [ ] Máy B: F13 → Gỡ vòng → vòng về kho ở C12, E03 máy A không còn dòng vòng tay, app ngắt BLE.

## Kết quả

| Mục | Đạt / Lỗi | Ghi chú |
|-----|-----------|---------|
| 1 Ghép | | |
| 2 BLE | | |
| 3 Nhịp tim | | |
| 4 SOS | | |
| 5 Ngã | | |
| 6 Mất kết nối | | |
| 7 Gỡ | | |

Xong thì cập nhật dòng `firmware/band` và `src (code)` trong [PROJECT_STATE.md](../PROJECT_STATE.md).
