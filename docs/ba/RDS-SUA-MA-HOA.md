# RDS trên Google Docs: các câu cần sửa sau khi bỏ mã hóa (D-67)

Mở RDS, bấm Ctrl+H, dán cột **Tìm** và cột **Thay bằng**, rồi **Thay thế tất cả**. Làm từ trên xuống dưới. Các câu nói về **địa chỉ RTSP camera** giữ nguyên vì camera vẫn mã hóa.

Đối chiếu với bản RDS tải ngày 2026-12-25.

| # | Chỗ | Số lần | Tìm | Thay bằng |
|---|---|---|---|---|
| 1 | Use case Edit Elderly Profile | 1 | `The system validates the input and stores sensitive fields encrypted.` | `The system validates and saves the input.` |
| 2 | Non-UI functions, dòng Security | 1 | `AES-256-GCM for camera RTSP addresses, medical record content, the elderly ID number and health history fields (UC05-BR3, UC12-BR3)` | `AES-256-GCM for camera RTSP addresses only (UC12-BR3); medical records, ID numbers and health history are protected by per-elderly access control` |
| 3 | Database, bảng elders | 1 | `health history (encrypted)` | `health history` |
| 4 | Database, bảng elders (Fields) | 1 | `bloodType, idNumberEnc, conditions` | `bloodType, idNumber, conditions` |
| 5 | UC05-BR3 và phụ lục Constraints | 2 | `ID number and health history fields are stored encrypted.` | `ID number and health history fields are visible only to the owning Family Member and the staff in charge.` |
| 6 | Màn F06 | 1 | `ID number and history fields are stored encrypted (UC05-BR3).` | `ID number and history fields are visible only to the owning Family Member and the staff in charge (UC05-BR3).` |
| 7 | Màn F06, ô CCCD | 1 | `Citizen ID / passport; stored encrypted.` | `Citizen ID / passport.` |
| 8 | Màn F06, câu lệnh DB | 1 | `idNumberEnc: encrypt(idNumber), conditions: encrypt(codes), familyHistory: encrypt(fh),` | `idNumber, conditions: codes, familyHistory: fh,` |
| 9 | Màn F06, câu lệnh DB | 1 | `treatment: encrypt(tr),` | `treatment: tr,` |
| 10 | Màn F16, mô tả | 1 | `Contents are stored encrypted; the assigned Monitoring Staff can only view them` | `The assigned Monitoring Staff can only view them` |
| 11 | Màn F16, bảng elders | 1 | `Ownership check and health declaration fields (decrypted).` | `Ownership check and health declaration fields.` |
| 12 | Màn F16, bảng medical_records | 1 | `Records of the elderly; exam decrypted; file opened` | `Records of the elderly; file opened` |
| 13 | Màn F16, câu lệnh DB | 1 | `// exam: decrypt(); file.publicId` | `// file.publicId` |
| 14 | Thêm / sửa hồ sơ y tế | 1 | `(exam encrypted, file {` | `(exam, file {` |
| 15 | Thêm / sửa hồ sơ y tế, câu lệnh DB | 2 | `exam: encrypt(text)` | `exam` |
| 16 | Màn của nhân viên hiện trường | 1 | `Elderly data and medical notes (decrypted in the service).` | `Elderly data and medical notes.` |
| 17 | Màn của nhân viên theo dõi | 1 | `Examination records (decrypted).` | `Examination records.` |
| 18 | Limitations | 1 | `the application adds AES-256-GCM for RTSP addresses, medical records, ID numbers and health history` | `the application adds AES-256-GCM for camera RTSP addresses only` |
| 19 | NFR-13 | 1 | `Encrypted at rest: camera RTSP addresses, medical record content, elderly ID number and health history (UC05-BR3, UC12-BR3)` | `Encrypted at rest: camera RTSP addresses (UC12-BR3); medical records, ID numbers and health history are stored as plain fields, protected by access control and MongoDB Atlas disk encryption` |
