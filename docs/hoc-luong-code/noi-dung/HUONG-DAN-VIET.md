# Cách viết nội dung cho trang học luồng

Mỗi màn hình là một file `noi-dung/<MÃ MÀN>.json`. Script `cap-nhat-dong-code.js` ghép tất cả vào `index.html` và tự dò số dòng code.

- Kiểm một file (không ghi gì): `node docs/hoc-luong-code/cap-nhat-dong-code.js --kiem docs/hoc-luong-code/noi-dung/F06.json`
- Ghép tất cả vào trang: `node docs/hoc-luong-code/cap-nhat-dong-code.js`

Xem mẫu đầy đủ: `F04.json`, `F05.json`.

## Người đọc

Sinh viên gần như không biết code, phải tự giải thích code cho giảng viên. Viết tiếng Việt đời thường, câu ngắn. Từ khó lần đầu xuất hiện thì bọc trong
`<span class=term data-tip='giải thích ngắn'>từ</span>` (dùng nháy đơn bên trong chuỗi JSON). Được dùng `<b>`.

## Ví dụ quán ăn — 5 trạm (`tr`)

| tr | Trạm | Gồm |
|----|------|-----|
| 0 | 📱 Màn hình (khách gọi món) | file màn hình trong `apps/mobile/lib/` |
| 1 | 🛵 callApi (người mang phiếu) | `apps/mobile/lib/shared/api_client.dart` |
| 2 | 🛎️ Lễ tân | `backend/src/app.js`, `backend/src/routes/*` |
| 3 | 👨‍🍳 Bếp | `backend/src/controllers/*`, `backend/src/services/*`, `backend/src/utils/*` |
| 4 | 🧊 Tủ kho | dòng đọc / ghi MongoDB, `backend/src/models/*` |

## Cấu trúc file

```json
{
  "thuTu": 3, "nhom": "Người thân" | "Máy người già", "id": "F06", "name": "F06 · Chi tiết người già",
  "img": "anh/F06.jpg",                    // bỏ đi nếu không có ảnh, khi đó dùng "mock"
  "mock": { "title": "…", "rows": ["dòng chữ", "[Nút bấm]"], "note": "vì sao là bản vẽ lại" },
  "gioiThieu": { "lamGi": "…", "moTu": "mở từ đâu", "file": "apps/mobile/lib/…", "api": ["GET /elders/:id — …"] },
  "actions": [
    {
      "label": "Bấm Gỡ máy", "spot": { "x": 18, "y": 57, "w": 18, "h": 5 },   // ô vàng trên ảnh, % theo ảnh; bỏ nếu không có
      "bad": true,                         // chỉ có ở luồng lỗi
      "goto": "F07",                       // nếu luồng kết thúc bằng việc mở màn khác đã có trong trang
      "end": "Tóm tắt cả luồng khi tới bước cuối (1–3 câu)",
      "steps": [
        { "tr": 0, "huong": "di" | "ve" | "loi", "file": "đường dẫn từ gốc repo", "tim": "đoạn chữ có ở ĐÚNG 1 dòng trong file",
          "title": "tiêu đề ngắn", "say": "1–3 câu: chuyện gì xảy ra ở bước này, vì sao",
          "vi": "dịch đúng dòng code đó ra tiếng Việt", "phieu": "(không bắt buộc) dữ liệu đang được mang đi, viết bằng chữ thường" }
      ]
    }
  ]
}
```

## Ô vàng (`spot`)

Ảnh là bản chụp 1080 × 2424. Lấy khung `[x1,y1][x2,y2]` của nút: `x = (x1+x2)/2/1080*100`, `y = (y1+y2)/2/2424*100`, `w = (x2-x1)/1080*100`, `h = (y2-y1)/2424*100`.

## Quy tắc

- Mỗi bước đúng 1 dòng code. `say` và `vi` phải đúng với dòng đó và các dòng quanh nó. Đọc code thật, không đoán.
- Luồng chính đi đủ đường: màn hình → callApi → app.js → route → controller → service → kho → về. Các luồng sau được rút gọn đoạn đường chung.
- Mỗi màn: 1 luồng mở màn / luồng chính, các nút quan trọng, ít nhất 1 luồng lỗi nếu màn có gửi dữ liệu.
- "di" = đang đi tới kho, "ve" = kết quả đang về, "loi" = đường lỗi.
