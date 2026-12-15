# Vỏ vòng tay để demo

Vỏ in 3D đựng tạm mạch vòng tay (SuperMini, GY-521, MAX30102, nút SOS, pin 702025). Đeo bằng dây dán velcro rộng 20 mm luồn qua hai tai.

| File | Là gì |
|---|---|
| `base.stl` | đế vỏ, 78 × 28 × 17,6 mm (kể cả hai tai) |
| `lid.stl` | nắp, ép khít vào đế |
| `vo-vong-tay.blend` | file Blender có cả linh kiện mẫu |
| `build_case.py` | script dựng lại vỏ: `blender --background --python build_case.py -- <thư mục ra>`; sửa kích thước ở đầu file |

**In:** PLA, layer 0,2 mm, infill 20 %, không cần support. Đế in đáy úp xuống bàn. Nắp in mặt chữ úp xuống bàn.

**Lắp:**
1. MAX30102 nằm ở góc có lỗ đáy, mặt có chip cảm biến úp xuống, chip nằm đúng trên lỗ.
2. Pin nằm sát đầu có khe USB-C; SuperMini dán băng keo xốp lên trên pin, cổng USB-C quay ra khe.
3. GY-521 dán băng keo xốp phía trên MAX30102.
4. Nút SOS dán keo nến dưới nắp, núm nút lòi qua lỗ tròn.
5. Ép nắp vào. Chật thì chà nhám gờ nắp, lỏng thì dán thêm một vòng băng keo.
