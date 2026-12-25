// Ảnh màn hình thật của từng bài (chụp từ app và CMS chạy với dữ liệu mẫu). Ảnh nằm ở thư mục anh/.
// so: [số dòng trong bảng nút, vị trí ngang %, vị trí dọc %]
module.exports = {
  'danh-sach-thuoc': [
    {"anh": "f06_duoi", "chu": "Trang Người già, kéo xuống mục “Khác”", "so": [[1, 50.0, 80.3]]},
    {"anh": "f24", "chu": "Danh sách thuốc", "so": [[3, 78.6, 92.6], [4, 50.0, 47.6], [5, 79.3, 30.3], [6, 87.1, 8.9]]},
    {"anh": "f24_ngung", "chu": "Bấm “Ngừng thuốc” thì app hỏi lại", "so": []},
  ],
  'form-thuoc': [
    {"anh": "f25_trong", "chu": "Thêm thuốc: form trống", "so": [[1, 20.6, 36.2], [3, 50.0, 45.0], [4, 50.0, 72.2]]},
    {"anh": "f25_gio", "chu": "Bấm “+ Thêm giờ” mở đồng hồ", "so": []},
    {"anh": "f25_sua", "chu": "Sửa thuốc: form điền sẵn", "so": [[2, 25.0, 36.2], [5, 50.0, 72.2]]},
    {"anh": "f25_loi", "chu": "Bỏ trống rồi bấm Lưu: chữ đỏ dưới từng ô", "so": []},
  ],
  'job': [
    {"anh": "e05", "chu": "Việc 1: tới giờ, máy người già tự nhắc", "so": [[1, 50.0, 33.0]]},
    {"anh": "f20", "chu": "Việc 2: người thân nhận tin bỏ liều", "so": [[2, 50.0, 48.9]]},
  ],
  'thuoc-hom-nay': [
    {"anh": "e03", "chu": "Màn chính của người già", "so": [[2, 50.0, 84.6]]},
    {"anh": "e05", "chu": "Tới giờ: màn này tự bật lên", "so": [[4, 50.0, 41.7], [5, 50.0, 90.9]]},
    {"anh": "e05_xong", "chu": "Bấm xong: liều chuyển sang “Đã uống”", "so": []},
  ],
  'lich-su-uong': [
    {"anh": "f26", "chu": "Lịch sử uống: đỏ là bỏ liều, xanh là đã uống", "so": [[2, 32.5, 14.5], [3, 67.5, 14.5], [4, 50.0, 14.5]]},
    {"anh": "f20", "chu": "Chạm tin “chưa uống” cũng mở màn này", "so": []},
  ],
  'cms-thuoc': [
    {"anh": "c21", "chu": "Trang Uống thuốc trên web CMS", "so": [[1, 9.3, 53.6], [2, 26.3, 35.0], [4, 38.9, 23.2], [5, 65.2, 23.2]]},
    {"anh": "c21_loc", "chu": "Sau khi lọc “Bỏ liều”", "so": []},
  ],
  'mo-app': [
    {"anh": "f04", "chu": "Máy người thân: mở app vào màn này", "so": []},
    {"anh": "e03", "chu": "Máy người già: mở app vào màn này", "so": []},
    {"anh": "e02", "chu": "Xin quyền trên máy người già", "so": [[2, 75.8, 57.9]]},
  ],
  'ho-so': [
    {"anh": "f04", "chu": "Danh sách người già", "so": [[1, 50.0, 34.5], [2, 83.4, 84.0]]},
    {"anh": "f05", "chu": "Form thêm người già", "so": [[2, 50.0, 93.5]]},
    {"anh": "f05_loi", "chu": "Bỏ trống rồi bấm Lưu: ô sai viền đỏ", "so": []},
    {"anh": "f06", "chu": "Trang Người già", "so": [[3, 50.0, 28.6], [4, 90.4, 8.9]]},
  ],
  'y-te': [
    {"anh": "f08", "chu": "Hồ sơ y tế", "so": [[2, 75.9, 92.6], [3, 50.0, 66.8]]},
    {"anh": "f09", "chu": "Form thêm lần khám", "so": [[2, 50.0, 93.5]]},
    {"anh": "c05", "chu": "Nhân viên xem cùng dữ liệu đó trên web CMS", "so": []},
  ],
  'gan-may': [
    {"anh": "f07", "chu": "Máy người thân: hiện mã QR và đếm ngược", "so": [[3, 50.0, 50.4]]},
    {"anh": "e01_loi", "chu": "Máy người già quét. Ảnh này mã đã dùng rồi nên báo lỗi", "so": [[2, 50.0, 14.2]]},
    {"anh": "e02", "chu": "Quét được thì sang màn Xin quyền", "so": []},
    {"anh": "f06_may", "chu": "Gắn máy khác hoặc gỡ máy", "so": [[1, 50.0, 87.9], [4, 50.0, 93.9]]},
  ],
  'vong-tay': [
    {"anh": "f13_chua", "chu": "Chưa ghép vòng", "so": [[1, 50.0, 39.0], [2, 50.0, 44.2]]},
    {"anh": "f13_nhap", "chu": "Nhập mã in trên hộp vòng", "so": [[2, 70.5, 41.7]]},
    {"anh": "f13_co", "chu": "Đã ghép và đang có dữ liệu", "so": [[3, 50.0, 55.2]]},
  ],
  'nhip-tim': [
    {"anh": "f14", "chu": "Số trực tiếp và biểu đồ", "so": [[1, 79.6, 22.0], [2, 49.5, 44.3]]},
    {"anh": "c05", "chu": "Trang Chi tiết người già trên CMS cũng có biểu đồ này", "so": []},
  ],
  'mat-ket-noi': [
    {"anh": "f06_truoc", "chu": "Trang Người già hiện “Cần kiểm tra”", "so": [[1, 50.0, 48.8]]},
    {"anh": "f20", "chu": "Người thân nhận đúng một tin", "so": [[1, 50.0, 26.2]]},
    {"anh": "c04", "chu": "Nhân viên thấy chữ đỏ “Mất kết nối” trên CMS", "so": []},
  ],
  'nga': [
    {"anh": "e04", "chu": "Máy người già sau khi gửi (ảnh này gửi bằng nút SOS)", "so": []},
    {"anh": "c04", "chu": "Trung tâm thấy dòng đỏ, có nút Xử lý", "so": []},
  ],
};

// Ảnh nhỏ gắn cạnh từng bước: "id bài · tên bước" (đoạn đầu) → ảnh
module.exports.buoc = {
  'danh-sach-thuoc': [['F06: chạm dòng', 'f06_duoi'], ['Vẽ danh sách', 'f24'], ['Hỏi lại cho chắc', 'f24_ngung']],
  'form-thuoc': [['Mở form trống', 'f25_trong'], ['Bấm “+ Thêm giờ”', 'f25_gio'], ['Báo “Đã lưu”', 'f24'], ['Điền sẵn dữ liệu cũ', 'f25_sua'], ['Chữ đỏ dưới đúng ô', 'f25_loi']],
  job: [['Gửi thông báo tới máy', 'e05'], ['Lưu thông báo rồi mới gửi', 'f20'], ['Chạm thông báo', 'f26']],
  'thuoc-hom-nay': [['E03 nhận thông báo', 'e03'], ['Đọc thành tiếng', 'e05'], ['Màn vẽ lại', 'e05_xong']],
  'lich-su-uong': [['Đổi mã trạng thái', 'f26']],
  'cms-thuoc': [['Đổi ô lọc', 'c21_loc'], ['Bấm số để gọi', 'c21']],
  'mo-app': [['Có khóa thiết bị', 'e03'], ['Bốn quyền', 'e02']],
  'ho-so': [['Hỏi máy chủ danh sách', 'f04'], ['F05: gom các ô', 'f05'], ['App: báo "Đã thêm"', 'f06'], ['F05 hiện chữ đỏ', 'f05_loi']],
  'y-te': [['F06: chạm dòng', 'f06_duoi'], ['F08: bấm', 'f08'], ['F09: chụp ảnh', 'f09'], ['C05: CMS', 'c05']],
  'gan-may': [['F06: chạm ô', 'f06_may'], ['Vẽ mã QR', 'f07'], ['F06: "Gỡ máy"', 'f06_may'], ['E01 đọc câu lỗi', 'e01_loi']],
  'vong-tay': [['F06: chạm ô', 'f06_truoc'], ['F13: "Quét mã vòng"', 'f13_chua'], ['F13: POST', 'f13_nhap'], ['F13 hỏi lại', 'f13_co']],
  'nhip-tim': [['F06: chạm ô', 'f06'], ['F14: hẹn giờ', 'f14'], ['C05 trên CMS', 'c05']],
  'mat-ket-noi': [['Lưu thông báo cho người thân', 'f20'], ['F06 hiện', 'f06_truoc']],
  nga: [['Mở E04', 'e04']],
};
