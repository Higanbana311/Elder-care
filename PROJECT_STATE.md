# PROJECT_STATE — ElderCare

> File điều phối trung tâm (theo `training-skill-software/software-development-skills/WORKFLOW.md`).
> Không xoá lịch sử; chỉ thêm/đổi trạng thái.

- **Dự án:** ElderCare — Theo dõi sức khỏe realtime, cảnh báo & xử lý sự cố cho người cao tuổi (1 app Android 2 chế độ + Web CMS trung tâm theo dõi; gói Free/Premium)
- **Ngày khởi tạo:** 2026-12-02
- **Loại dự án:** Mới (Track A)
- **Giai đoạn hiện tại:** B3
- **Cổng đang chờ:** GATE-CR-2 (duyệt đổi phạm vi CR-02 = duyệt lại GATE-1 + GATE-2), sau đó GATE-3
- **GATE-3 (đóng băng thiết kế):** BẬT
- **GATE-4 (nghiệm thu chức năng):** BẬT

## Trạng thái artifact
Trạng thái: `NOT_STARTED` → `IN_PROGRESS` → `DONE` → `APPROVED` (hoặc `NEEDS_REVISION`)

| Artifact          | Role        | Trạng thái   | Cập nhật   |
|-------------------|-------------|--------------|------------|
| BRD.md            | BA          | DONE v1.0 (CR-02, chờ duyệt) | 2026-12-03 |
| SRS.md            | BA          | DONE v1.0 (CR-02, chờ duyệt) | 2026-12-03 |
| function-map.html | BA          | DONE (SRS v1.0) | 2026-12-03 |
| techstack.md      | SA          | DONE v1.1 (T-02 → Express, chờ duyệt cùng CR-02) | 2026-12-05 |
| HLD.md            | SA          | DONE v1.1 (ADR-19 Express) | 2026-12-05 |
| architecture.html | SA          | DONE (HLD v1.1) | 2026-12-05 |
| FSD.md            | BA          | DONE v1.0 (CR-02) | 2026-12-03 |
| LLD.md            | SA          | DONE v1.1 (§2 Express chia theo lớp) | 2026-12-05 |
| api-spec.md       | SA          | DONE v1.1 (Swagger: swagger-autogen) | 2026-12-05 |
| design.md         | Designer    | DONE v1.0 (CR-02) | 2026-12-03 |
| src (code)        | Dev         | NOT_STARTED  |            |
| test-plan / test-cases / test-report | Tester | NOT_STARTED | |
| pentest-report.md | Security    | NOT_STARTED  |            |
| user-guide.md     | BA          | NOT_STARTED  |            |

## Log phê duyệt (chỉ con người)
| Cổng   | Kết quả | Người duyệt | Ngày | Ghi chú |
|--------|---------|-------------|------|---------|
| GATE-1 | APPROVED | Chủ dự án | 2026-12-02 | BRD v0.2; duyệt lại v0.3 cùng ngày |
| GATE-2 | APPROVED | Chủ dự án | 2026-12-02 | SRS v0.3, techstack v0.1, HLD v0.1 + architecture.html |
| GATE-3 | —       |             |      |         |
| GATE-4 | —       |             |      |         |
| GATE-5 | —       |             |      |         |
| GATE-6 | —       |             |      |         |

## Hàng đợi thay đổi & sự cố
| Mã | Loại | Sev/Ưu tiên | Mô tả | Trạng thái | Cổng chờ | Cập nhật |
|----|------|-------------|-------|------------|----------|----------|
| CR-01 | Change Request | Cao | Gộp actor 13 → 10 để thu hẹp phạm vi (D-16 người thân ngang quyền, bỏ người thân chính & chuyển quyền; D-17 một vai trò Bác sĩ, giữ Admin gán, bỏ bác sĩ khám/QT-13/CFG-27; D-18 một vai trò Admin, bỏ SUPER_ADMIN/OPERATOR). Nguồn: bản RDS Google Docs do Vinh Hoàng sửa | Tài liệu đã cập nhật, chờ duyệt | GATE-CR-1 | 2026-12-03 |
| CR-02 | Change Request | Rất cao | Đổi phạm vi theo góp ý GV (D-19..D-38): bỏ bác sĩ/cơ sở y tế/đặt lịch khám/bệnh án/nhắc thuốc; 1 app Android 2 chế độ (NCT không đăng nhập / người thân); gói Free (ngã qua điện thoại + camera + SOS, báo người thân) và Premium (vòng tay nRF52840, trung tâm theo dõi chịu trách nhiệm xử lý sự cố, hồ sơ sức khỏe, báo cáo tuần, chăm sóc tại nhà) qua VNPay/MoMo; CMS 3 vai trò Admin / Nhân viên theo dõi / Chuyên viên y tế. Thay thế CR-01 ở phần bác sĩ/admin | Tài liệu v1.0 đã viết lại, chờ duyệt | GATE-CR-2 | 2026-12-03 |
| CR-03 | Change Request | Rất cao | Đồng bộ phạm vi theo RDS Google Docs của nhóm: 12 actor (thêm Response Staff dùng app Android, Guest, Cloudinary, IP Camera, FCM; bỏ Chuyên viên y tế, Bộ hẹn giờ), phạm vi = 6 sơ đồ UC + ERD mới (Profile, Medical_record, camera thuộc NCT); gói Basic/Advanced đều trả phí; không OTP khi đăng ký (bỏ VerifyOTP), TOTP cho Admin; FCM giữ cho push; bỏ "Tôi ổn", ngã qua điện thoại, báo cáo tuần, chăm sóc tại nhà, trực/leo thang | Đang chốt quyết định, review ERD | GATE-CR-1 | 2026-12-06 |

## Nhật ký (append-only)
- 2026-12-02 — Khởi tạo dự án (Track A). BA viết `docs/ba/BRD.md` v0.1, chờ chủ dự án trả lời câu hỏi mở Q1–Q8 và duyệt GATE-1.
- 2026-12-02 — Chủ dự án trả lời câu hỏi mở (D-01..D-08). BA cập nhật BRD v0.2: camera IP RTSP, chỉ Android, báo động chuông trong app lặp 5 phút/lần gửi cả bác sĩ, bác sĩ do Admin tạo & gán, không SMS, demo đồ án, làm đủ 34 BR. Chờ duyệt GATE-1.
- 2026-12-02 — GATE-1 APPROVED (BRD v0.2). Sang B2: BA viết SRS + function-map.
- 2026-12-02 — BA viết `docs/ba/SRS.md` v0.1 (FR-01..FR-69: 39 FR, NFR-01..17, CFG-01..18) + `docs/ba/function-map.html`. Câu hỏi mở OQ-01 (kênh OTP), OQ-02 (nơi đặt máy AI) chuyển SA chốt ở techstack/HLD. Chờ SA làm techstack + HLD để trình GATE-2.
- 2026-12-02 — Chủ dự án đổi phạm vi sau GATE-1 (D-09..D-15): tách 3 app Người già (tối giản) / Người thân / Bác sĩ; App Người già ghép bằng QR; thêm thiết bị đeo nhịp tim chuẩn Bluetooth Heart Rate (bất thường → báo động chỉ người thân); thêm đặt lịch khám theo cơ sở y tế → tại nhà/tại cơ sở → bác sĩ → khung giờ rảnh (tự xác nhận). BA cập nhật BRD v0.3, SRS v0.2 (FR-01..FR-70, CFG-01..27), function-map v0.2. Chờ duyệt lại GATE-1.
- 2026-12-02 — GATE-1 APPROVED lại (BRD v0.3), chủ dự án chấp nhận các quy tắc BA tự đặt trong SRS v0.2. SA bắt đầu techstack.
- 2026-12-02 — Chủ dự án chốt kiến trúc & công nghệ (T-01..T-08): modular monolith + dịch vụ AI riêng; Node.js 24 LTS + TypeScript 5.9 + NestJS 11; MongoDB 8.0 (replica set 1 node) + Mongoose 8; Python 3.12 + PyTorch 2.9 cu128 + YOLO26-pose + OpenCV 4; MediaMTX 1.x; Flutter 3.50 (3 app + gói core, minSdk 26/targetSdk 36); React 19 + Vite 8 + Ant Design 5; chạy toàn bộ trên PC RTX 5060 Ti bằng Docker Compose, ra Internet qua Tailscale Funnel; bỏ OTP ở bản demo. BA cập nhật SRS v0.3 (FR-01/03/61, NFR-11/15, đóng OQ-01, OQ-02). SA viết `docs/sa/techstack.md` v0.1. Còn HLD + architecture.html để trình GATE-2.
- 2026-12-02 — SA viết `docs/sa/HLD.md` v0.1 (modular monolith NestJS 14 module + dịch vụ AI Python giao tiếp REST nội bộ; hẹn giờ bằng collection jobs; đếm ngược 'Tôi ổn' ở server, luật nhịp tim trên máy NCT; đặt lịch giữ khung giờ nguyên tử trong transaction; xem trực tiếp qua MediaMTX HLS có xác thực; ADR-01..10) + `docs/sa/architecture.html`. Đủ bộ GATE-2 (SRS v0.3, techstack v0.1, HLD v0.1), chờ chủ dự án duyệt.
- 2026-12-02 — GATE-2 APPROVED (SRS v0.3, techstack v0.1, HLD v0.1). Version công nghệ thành ràng buộc; đổi sau cổng này = Change Request. Sang B3.
- 2026-12-02 — SA viết `docs/sa/LLD.md` v0.1 (37 collection MongoDB, trường 🔒 mã hóa AES-256-GCM, phân rã 14 module, sequence ghép QR / xác nhận đồng thời / job runner / gửi bù offline / xem trực tiếp, bảng mã lỗi) + `docs/sa/api-spec.md` v0.1 (154 dòng endpoint, envelope `{data}`/`{error:{code,message,details}}`, hợp đồng push FCM). Còn lại của B3: BA viết FSD, designer viết design.md, dev dựng scaffold; đối chiếu chéo trước GATE-3.
- 2026-12-02 — BA viết `docs/ba/FSD.md` v0.1: 64 màn hình (App Người già E01–E09, App Người thân F01–F32, App Bác sĩ D01–D10, CMS C01–C13), quy ước UI chung (4 trạng thái, hiển thị theo error.code, push → màn hình), báo cáo FR-66, ma trận FR ↔ SCR ↔ API ↔ dữ liệu phủ 49/49 FR; đối chiếu tự động: mọi endpoint FSD dùng đều có trong api-spec. api-spec cập nhật nhỏ (change-password cho admin, trỏ danh mục NOTI.category sang FSD). Còn của B3: design.md, scaffold, đối chiếu FSD ↔ design.
- 2026-12-02 — Designer viết `docs/design/design.md` v0.1: nguyên tắc (teal tin cậy, đỏ chỉ cho khẩn cấp, xanh lá cho Tôi ổn/Đã uống), design token (màu với tỷ lệ tương phản WCAG đã tính — App Người già ≥ 7:1, app khác ≥ 4.5:1; Be Vietnam Pro; 24sp/96dp cho NCT), 9 user flow có nhánh lỗi, wireframe ASCII cho màn chính + mẫu bố cục cho màn còn lại, component đủ trạng thái, accessibility, truy vết 64 màn → FR. Đối chiếu FSD ↔ design: khớp mã màn, FSD trỏ sang design.md. Còn của B3: scaffold mã nguồn, rồi trình GATE-3.
- 2026-12-02 — Designer dựng bản Figma theo design.md v0.1: biến màu/kích thước + text style Be Vietnam Pro, 10 component có variant gắn biến, 9 màn chính (E04, E05, E06, F05, F09, F15, F23, D07, C02). Link ghi ở đầu design.md. Còn của B3: scaffold mã nguồn, rồi trình GATE-3.
- 2026-12-03 — CR-01: chủ dự án chốt gộp actor 13 → 10 để thu hẹp phạm vi (theo bản RDS Google Docs do Vinh Hoàng sửa). D-16: mọi người thân ngang quyền, bỏ người thân chính + chuyển quyền (bỏ endpoint #27, #127; `PRIMARY_MUST_TRANSFER` → `LAST_RELATIVE`). D-17: một vai trò Bác sĩ, giữ Admin gán bác sĩ phụ trách; bỏ bác sĩ khám, QT-13, CFG-27 — bác sĩ không phụ trách chỉ thấy thông tin lịch hẹn. D-18: một vai trò Admin, bỏ SUPER_ADMIN/OPERATOR (`LAST_SUPER_ADMIN` → `LAST_ADMIN`). Cập nhật BRD v0.4, SRS v0.4, function-map, HLD v0.2, LLD v0.2, api-spec v0.2, FSD v0.2, design.md v0.2, techstack/architecture.html (sửa chữ). Chưa sửa: Figma, bộ sinh RDS/SDS `docs/swp391`. Chờ duyệt GATE-CR-1.
- 2026-12-03 — CR-01 áp lên bộ SWP391 (`docs/swp391`): sửa 8 script dựng (overview, requirements, design E/D/C + F, db_pkg, sds_a, sds_b, final_release, xlsx) + assemble; dựng lại diagram (uc_*, erd_*, sds_cls_*/sds_seq_* liên quan), mockup (F05, F10, D05, C04, C12, C13…), parts và 6 file `out/`. RDS lên Version 1.1 (Record of Changes V1.1), SDS thêm dòng thay đổi 03/12/2026; Issues Report thêm CR-01, AI Usage thêm 1 dòng. Đầu ra không còn vai trò cũ ngoài ghi chú thay đổi / dòng "đã bỏ". Bản RDS Google Docs do Vinh sửa tay KHÔNG bị đụng tới. Chưa sửa: Figma.
- 2026-12-03 — CR-02: theo góp ý giáo viên, chủ dự án đổi phạm vi (D-19..D-38, chốt qua 6 đợt hỏi đáp). Viết lại toàn bộ tài liệu thành v1.0: BRD (BR-01..39), SRS (54 FR, QT-01..36, CFG-01..31), function-map, FSD (52 màn E01–E07 / F01–F29 / C01–C16), techstack (T-09 vòng tay nRF52840, T-10 Socket.IO, T-11 VNPay/MoMo), HLD (15 module, ADR-11..18), architecture.html, LLD (35 collection), api-spec (151 dòng), design.md; đối chiếu chéo xong (R-01..R-25). Chờ chủ dự án duyệt GATE-CR-2. Cần chủ dự án xác nhận: NFR-17 mã hóa chỉ số khi lưu chỉ đáp ứng bằng mã hóa ổ đĩa (RT-03). 
- 2026-12-03 — CR-02 áp lên bộ SWP391 (`docs/swp391`): viết lại 9 script dựng + assemble; shared JSON (54 UC, 52 màn, 35 collection); diagram mới (7 use case, 5 screen flow, 7 ERD, 2 package, 16 class + 32 sequence), mockup E01–E07 / F01–F29 / C01–C16 (đã xóa D*, E08–E09, F30–F32 và sơ đồ module cũ); RDS **Version 2.0** (221 trang), SDS (111 trang), Final Release (31 trang, PDF cập nhật), 3 file Excel (CR-02 Open, CR-01 Closed). Figma đã được cập nhật (16 màn mới, xóa 9 frame cũ) trước khi chủ dự án báo không cần — khôi phục được qua Version history nếu muốn.
- 2026-12-05 — Chủ dự án đổi T-02: backend **Express 5 + JavaScript chia theo lớp** (`routes/ middlewares/ controllers/ services/ models/ jobs/ socket/ utils/`) thay NestJS 11 + TypeScript — lý do: nhóm sinh viên phải tự giải thích code trước hội đồng; giữ **Swagger tự sinh** (`swagger-autogen` + `swagger-ui-express`, `/api/docs`). Cập nhật techstack v1.1 (T-01, T-02, bảng §3.1, cấu trúc `backend/src`, RT-18 thiếu kiểu tĩnh), HLD v1.1 (ADR-19, Guard → middleware), LLD v1.1 (§2 cây thư mục + 6 quy tắc, §2.2 middleware, §6 `express-validator`/`express-rate-limit`), api-spec v1.1 (công cụ Swagger), architecture.html. Data model, API, sequence không đổi. Chưa sửa: bộ SWP391 `docs/swp391` (sơ đồ package/class/sequence và RDS/SDS còn ghi NestJS).
- 2026-12-06 — RDS đồng bộ theo bản Google Docs của nhóm (đổi phần 1: Context Diagram, 2 Business Process, 12 actor tiếng Anh gồm Response Staff/Guest/Cloudinary/IP Camera/FCM, bỏ Chuyên viên y tế & Bộ hẹn giờ, 6 sơ đồ UC theo actor; thêm ERD khái niệm ở 2.5) rồi thay ERD khái niệm bằng bản mới nhất (thêm Profile qua Has_Profile, Medical_Record qua Has_Record). `docs/swp391/out/ElderCare2_RDS_Document.docx` (+ .pdf) giờ là bản này; bản dựng cũ giữ ở `ElderCare2_RDS_Document_v2.0-local-backup.docx`. Chạy lại build script RDS sẽ ghi đè mất thay đổi. Chưa sửa: BRD/SRS/FSD/LLD/api-spec/design và SDS (vẫn theo CR-02), Record of Changes chưa có dòng mới, chưa tải bản cuối lên Drive.
