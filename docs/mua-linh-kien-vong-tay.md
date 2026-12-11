# Mua linh kiện vòng tay ElderCare

Spec gốc: `docs/sa/techstack.md` (T-09, §3.5, bản CR-05). Vòng tay gồm: vi điều khiển nRF52840 SuperMini, cảm biến nhịp tim/SpO2 MAX30102, gia tốc kế MPU6050 (phát hiện ngã), 1 nút SOS và pin LiPo. Kết nối với điện thoại qua BLE.

> Giá dưới đây là **ước lượng**, chưa kiểm tra giá thực tế ở từng shop.

## 1. Danh sách mua (1 bộ, tiết kiệm)

| Món | SL | Dặn shop | Giá ước lượng |
|---|---|---|---|
| nRF52840 SuperMini (bản clone của nice!nano) | 1 (nên 2) | **Không hàn chân**, loại có cổng USB-C | 120–180k/cái |
| MAX30102 (module đo nhịp tim + SpO2) | 2 | **Không hàn chân** (1 cái dự phòng) | 40–60k/cái |
| MPU6050 GY-521 (gia tốc kế) | 2 | **Không hàn chân** (1 cái dự phòng) | 30–40k/cái |
| Nút nhấn 6×6 mm | 5 | Không cần dặn | ~2k/cái |
| Pin LiPo 3.7 V khoảng 250–300 mAh (502030 / 402035) | 1–2 | **Có mạch bảo vệ (PCM), có dây ra sẵn** | 30–50k/cái |
| Dây silicon 30 AWG (vài màu) | 1 cuộn | Không cần dặn | ~20k |
| Dây USB-C | 1 | **Loại có truyền dữ liệu**, không lấy dây chỉ sạc | ~30k |
| Dây đồng hồ 20–22 mm + hộp nhựa nhỏ (hoặc in 3D vỏ sau) | 1 | Không cần dặn | ~30k |

**Tổng 1 bộ: khoảng 250–350k.**

Nếu chưa có dụng cụ thì mua thêm: mỏ hàn, thiếc, nhựa thông, đồng hồ vạn năng (để đo dòng tiêu thụ, ước lượng pin).

### Muốn thử dễ hơn (thêm khoảng 150–200k)
Mua thêm 1 bộ module **hàn sẵn chân** (SuperMini, MAX30102, GY-521), 1 breadboard mini và 1 bó dây cắm đực–đực. Bộ này cắm lên breadboard thử code mà không phải hàn. Bộ **không hàn chân** để lắp vào vòng, vì chân cắm cao khoảng 8 mm sẽ làm vòng quá dày.

## 2. Mua ở đâu

- **SuperMini:** không thấy shop linh kiện lớn ở VN (như Hshop) bán. Tìm trên **Shopee**: "nRF52840 SuperMini" hoặc "nice nano nRF52840". Hàng thường ship từ Trung Quốc mất **1–2 tuần**, nên **đặt cái này trước tiên**.
- **Các món còn lại:** linh kiện phổ biến, thường có ở Hshop, ICDayRoi, Nshop, Shopee. Nên gom về 1 shop cho đỡ phí ship. Chưa kiểm tra shop nào còn hàng.

### Mua ở Hà Nội
Chưa tìm được shop nào ở Hà Nội đã xác nhận có bán **SuperMini**, nên SuperMini vẫn đặt Shopee. Với các món còn lại:
- **Shopee:** ở bộ lọc **"Nơi bán"**, chọn **Hà Nội**. Shop cùng thành phố thường giao trong 1–2 ngày, hoặc hỏi shop xem có cho qua lấy trực tiếp không.
- **ICDayRoi (icdayroi.com):** có MAX30102 giá **47k, còn hàng** (theo trang web). Chưa xác nhận địa chỉ cửa hàng, nên gọi hỏi có ở Hà Nội không, nếu không thì đặt ship.
- **Linh Kiện Điện Tử ABECO:** số 48 Hoa Bằng Lăng, KĐT Long Việt, xã Quang Minh, Hà Nội, ĐT 0833 236 686 (theo Yellow Pages). Chỗ này hơi xa trung tâm. Thông tin chưa kiểm chứng, **gọi hỏi còn hàng trước khi đi**.
- **Google Maps:** tìm "linh kiện điện tử Arduino" kèm tên quận gần bạn, đọc đánh giá rồi gọi hỏi trước. Đọc nguyên danh sách món ở mục 1 cho shop nghe.

### Nếu không chờ được SuperMini
Hshop có **Seeed XIAO nRF52840** (khoảng 345k, có sẵn trong nước). Board này cũng có BLE và mạch sạc pin, nhỏ hơn SuperMini, firmware gần như giữ nguyên (cùng lõi Arduino Adafruit nRF52).
Đổi lại: phải đổi chân nối nút bấm (XIAO không có chân P0.22) và **sửa spec T-09, §3.5 trong techstack.md** trước khi viết firmware.

## 3. Tin nhắn mẫu gửi shop

> Shop ơi em lấy: 2 MAX30102, 2 GY-521 MPU6050, 5 nút nhấn 6x6, tất cả **để chân rời, không hàn**. Thêm 1 pin LiPo 3.7V khoảng 300mAh **có mạch bảo vệ và dây ra sẵn**, 1 cuộn dây silicon 30AWG, 1 dây USB-C **có truyền dữ liệu**.

(Shopee, mua SuperMini:) chọn loại **nRF52840 SuperMini có USB-C**, không lấy loại có chân đã hàn.

## 4. Cách đấu dây (khoảng 12 mối hàn)

| Từ SuperMini | Tới |
|---|---|
| SDA, SCL (chân I2C) | SDA, SCL của **cả** MAX30102 (`0x57`) và GY-521 (`0x68`), 2 cảm biến dùng chung |
| 3V3 | VCC/VIN của 2 cảm biến |
| GND | GND của 2 cảm biến và 1 chân nút |
| P0.22 | Chân còn lại của nút (dùng điện trở kéo lên có sẵn trong chip, không cần điện trở ngoài) |
| B+ / B− | Dây đỏ (+) / dây đen (−) của pin |

Thứ tự làm:
1. Hàn dây dài khoảng 5–10 cm, để mọi thứ nằm trên bàn.
2. Nạp firmware, thử cho tới khi đo được nhịp tim, SpO2, bắt được cú ngã và nhận nút SOS.
3. Chạy ổn rồi mới cuộn gọn dây, nhét vào vỏ và dán keo.

## 5. Lưu ý quan trọng

- **Pin:** không hàn vào thân pin LiPo (nóng có thể phồng hoặc cháy pin). Cắt bỏ đầu cắm JST rồi hàn dây vào B+/B−. **Kiểm tra đúng cực (đỏ là +)**, cắm ngược là hỏng board ngay.
- **MAX30102 module màu tím:** một số loại kéo đường I2C lên 1.8 V nên có thể không nhận cảm biến. Thử trước khi lắp vào vỏ.
- **SuperMini:** chân VCC cấp điện cho cảm biến có thể được bật/tắt bằng chân P0.13. Nếu cảm biến không lên điện thì kiểm tra chỗ này.
- **Dây USB-C:** dây chỉ sạc sẽ không nạp được firmware.
- **Mua dư:** cảm biến rẻ và dễ hỏng khi hàn. Nếu ngân sách cho phép, mua dư 1 SuperMini vì hỏng thì phải chờ ship lại 1–2 tuần.

## 6. Câu hỏi nên hỏi người bán / người có kinh nghiệm

- Shop có bán nRF52840 SuperMini không, có sẵn hàng hay phải đặt?
- Module MAX30102 của shop là loại nào (tím hay đen), chạy được với 3.3 V không?
- Pin có mạch bảo vệ không, đầu dây là JST 1.25 hay 2.0?
- Shop có nhận hàn chân không, giá bao nhiêu?

## Nguồn

- Hshop – Seeed XIAO nRF52840: https://hshop.vn/products/mach-seeed-studio-xiao-nrf52840-supports-arduino-circuitpython-bluetooth-5-0-with-onboard-antenna
- CircuitPython – SuperMini nRF52840 (bản clone nice!nano): https://circuitpython.org/board/supermini_nrf52840
- Robotshop – MAX30102 module: https://www.robotshop.com/products/max30102-oximeter-and-heart-rate-sensor-module
- ICDayRoi – MAX30102: https://icdayroi.com/cam-bien-nhip-tim-va-oxy-trong-mau-max30102
- Yellow Pages – ABECO: https://yellowpages.vn/pdetail/1187791533/cảm-biến.html
