// Đổi mã màn (F25, E05…) thành tên màn khi hiện trên trang. Tên file trong code vẫn giữ mã.
const TEN = {
  E01: 'màn Quét mã QR', E02: 'màn Xin quyền', E03: 'màn chính của người già', E04: 'màn Gọi trợ giúp', E05: 'màn Thuốc hôm nay',
  F01: 'màn Đăng nhập', F03: 'màn Tài khoản', F04: 'màn Danh sách người già', F05: 'màn Thêm / sửa người già', F06: 'trang Người già',
  F07: 'màn Hiện mã QR', F08: 'màn Hồ sơ y tế', F09: 'màn Thêm / sửa lần khám', F10: 'màn Camera', F11: 'màn Thêm camera',
  F13: 'màn Vòng tay', F14: 'màn Nhịp tim', F20: 'màn Thông báo', F22: 'màn Cài đặt thông báo',
  F24: 'màn Danh sách thuốc', F25: 'màn Thêm / sửa thuốc', F26: 'màn Lịch sử uống thuốc',
  R01: 'màn Nhiệm vụ', C04: 'trang Bảng theo dõi', C05: 'trang Chi tiết người già', C07: 'trang Xử lý sự cố', C12: 'trang Thiết bị', C21: 'trang Uống thuốc',
};
const hoa = (s) => s[0].toUpperCase() + s.slice(1);

// "Màn F08 …" / "F08: …" / "… mở F08" → tên màn, viết hoa khi đứng đầu câu
function ten(s) {
  return s.replace(/((?:màn hình|màn|trang|form) )?\b([EFRC]\d\d)\b/gi, (ca, truoc, ma, viTri) => {
    const t = TEN[ma];
    if (!t) return ca;
    const phiaTruoc = s.slice(0, viTri).replace(/<[^>]+>/g, '');
    const dauCau = phiaTruoc.trim() === '' || /[.!?]\s*$/.test(phiaTruoc);
    return dauCau ? hoa(t) : t;
  });
}
module.exports = { TEN, ten };
