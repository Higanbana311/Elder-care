# BRIEF chung — bộ 6 tài liệu SWP391 cho dự án ElderCare

Mục tiêu: làm 6 tài liệu theo đúng 6 file mẫu SWP391 (FPT University) cho dự án **ElderCare**. Quan trọng nhất: **diagram phải giống phong cách mẫu, sạch, không vẽ ẩu.**

## Nguồn nội dung (đọc, không sửa)
- `D:/duAnCaNhan/ElderCare/PROJECT_STATE.md` — tóm tắt dự án, quyết định đã chốt.
- `docs/ba/BRD.md`, `docs/ba/SRS.md` (FR-01..FR-70, 49 FR, NFR, CFG, BR), `docs/ba/FSD.md` (64 màn: E01–E09 App Người già, F01–F32 App Người thân, D01–D10 App Bác sĩ, C01–C13 Web CMS; ma trận FR↔SCR↔API↔dữ liệu), `docs/ba/function-map.html`
- `docs/sa/techstack.md`, `docs/sa/HLD.md` (14 module NestJS + AI service), `docs/sa/LLD.md` (37 collection MongoDB, sequence, mã lỗi), `docs/sa/api-spec.md`, `docs/design/design.md`
- Mẫu gốc: `docs/templates-swp391/Template*.docx|xlsx` (không sửa file mẫu).
- Hình mẫu để bắt chước phong cách: `docs/swp391/kit/ref/` — `ref_usecase.png`, `ref_screenflow.png`, `ref_erd.png`, `ref_package.png`, `ref_package_sds.png`, `ref_class.png`, `ref_sequence.png`, `ref_mockup_login.png`, `ref_mockup_list.png`, `ref_mockup_detail.png`. **Mở (Read) các hình liên quan trước khi vẽ.**

(Mọi đường dẫn tương đối tính từ `D:/duAnCaNhan/ElderCare/`.)

## Bộ công cụ chung (KHÔNG sửa; cần thêm thì viết trong script của mình)
- `docs/swp391/kit/drawkit.py` — vẽ use case / screen flow / package / class / sequence / ERD kiểu draw.io + MySQL Workbench → SVG + PNG. Đọc docstring đầu file và hàm `__main__` để xem cách dùng.
- `docs/swp391/kit/mockkit.py` — mockup màn hình wireframe giống mẫu → PNG.
- `docs/swp391/kit/docxkit.py` — dựng .docx từ chính file mẫu (giữ logo, style, header/footer; bảng viền đơn + tiêu đề nền FFE8E1; bảng Functional Description nhân bản từ mẫu; `merge_into` ghép fragment).
- Chạy Python luôn bằng: `python -I -X utf8 <script>` (có python-docx, openpyxl, pymupdf; LibreOffice ở `C:/Program Files/LibreOffice/program/soffice.exe` để xuất PDF kiểm tra trang).
- Ở đầu script: `import sys; sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")`.

## Quy ước nội dung
- Nội dung viết **tiếng Việt**; giữ nguyên **tiêu đề mục cố định và nhãn bảng của mẫu bằng tiếng Anh** (vd "I. Overview", "1.1 Actors", "UC ID and Name:", "Field Name | Field Type | Description").
- Bỏ hết đoạn hướng dẫn trong ngoặc vuông `[...]` và dữ liệu mẫu (GAMS, Cafeteria, Patron…) — thay bằng nội dung ElderCare thật.
- Tên dự án: **ElderCare – Hệ thống chăm sóc sức khỏe và phát hiện ngã cho người cao tuổi**. Version 1.0. Ngày bìa: "– Hanoi, December 2026 –". Ngày trong bảng: 02/12/2026.
- **Không bịa tên người**: cột In charge / Created By / Assignee ghi vai trò (BA, SA, Designer, Dev, Tester). **Không bịa URL**: chỗ cần link chưa có ghi `<<link>>`.
- CSDL là **MongoDB**: "Table" = collection; chỗ mẫu ghi "SQL Commands" thì giữ tiêu đề và viết truy vấn MongoDB/Mongoose tương ứng.
- **Mã Use Case thống nhất toàn bộ**: `UC-xx` với xx = số FR trong SRS (FR-07 → UC-07), tên UC = tên FR (dạng động từ + đối tượng, tiếng Việt). Mã màn hình dùng đúng mã FSD (E01, F05, D07, C02…). Actor dùng đúng tên trong SRS.
- Chỉ dùng thông tin có trong tài liệu nguồn; không thêm tính năng mới.

## Quy tắc DIAGRAM (bắt buộc)
1. Phong cách đúng hình mẫu tương ứng: đen trắng, nét mảnh, chữ Helvetica/Arial 12–14px, mũi tên kiểu draw.io; use case = hình elip trong khung hệ thống, actor người que bên ngoài, `<<extends>>`/`<<includes>>` nét đứt có nhãn nền trắng; screen flow = hộp chữ nhật, popup = elip, màn có tab = hộp lớn chứa hộp con, đường gấp khúc vuông góc; package = hình thư mục có tab, phụ thuộc nét đứt; class = 3 ngăn có bóng; sequence = hộp lifeline có bóng, actor người que, nét đứt dọc, thanh activation, thông điệp đánh số "1 : …", trả về nét đứt; ERD = bảng kiểu MySQL Workbench (đầu xanh, icon chìa khoá/thoi), quan hệ chân chim nét đứt.
2. **Vòng kiểm tra bắt buộc cho MỖI hình**: render → mở PNG bằng Read → soát và sửa → render lại, đến khi sạch. Danh sách soát:
   - không hình nào chồng lên hình/chữ khác; không đường nào cắt ngang qua hình hoặc chữ; hạn chế tối đa đường cắt nhau;
   - chữ nằm gọn trong hình, không tràn, không bị cắt; nhãn trên đường không đè lên hình;
   - chiều mũi tên và loại mũi tên đúng UML (association actor→UC liền, extends từ UC mở rộng → UC gốc, include từ UC gốc → UC được include, generalization tam giác rỗng…);
   - căn lưới thẳng hàng, kích thước hình đồng đều, khoảng trắng cân đối, canvas cắt sát nội dung (không thừa mảng trắng lớn);
   - đọc rõ khi chèn vào Word rộng 16 cm: canvas rộng tối đa ~1600px; một use case diagram tối đa ~20–25 use case (tách theo actor/app nếu nhiều hơn); ERD tách theo nhóm nghiệp vụ nếu quá nhiều collection.
3. Mỗi hình lưu cả `.svg` và `.png` (drawkit tự làm) trong thư mục được giao.

## Đầu ra & phối hợp
- Script dựng của bạn: `docs/swp391/build/build_<tên>.py`, chạy lại được nhiều lần (idempotent), tự tạo toàn bộ hình + file đầu ra.
- Chỉ ghi vào file/thư mục được giao trong đề bài của bạn. Không sửa file của agent khác, không sửa `docs/ba`, `docs/sa`, `docs/design`, file mẫu, và `kit/*.py`.
- Fragment .docx: tạo bằng `K.open_template(<mẫu>)` rồi `K.clear_body(doc)` và chỉ thêm phần được giao (bắt đầu đúng heading được chỉ định) — người điều phối sẽ ghép theo thứ tự.
- Trước khi kết thúc: xuất fragment/tài liệu sang PDF bằng LibreOffice, rasterize vài trang có bảng + hình bằng pymupdf, xem bằng Read để chắc chắn bảng không vỡ, hình không mờ/méo.
- Báo cáo cuối (ngắn): danh sách file đã tạo, số lượng hình, chỗ còn thiếu/giả định, lỗi phát hiện trong kit (nếu có).
