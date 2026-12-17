// Màu theo design.md §2 (token màu). Chưa dùng font Be Vietnam Pro — thêm khi làm giao diện chi tiết.
import 'package:flutter/material.dart';

const primary = Color(0xFF0B6E79);
const danger = Color(0xFFB3261E);
const textMuted = Color(0xFF5B6570);

// Hằng số CFG-16: SĐT hỗ trợ (số mẫu bản demo)
const supportPhone = '1900 0000';
const appVersion = '0.1.0';

final appTheme = ThemeData(
  colorScheme: ColorScheme.fromSeed(seedColor: primary, primary: primary, error: danger),
  inputDecorationTheme: const InputDecorationTheme(border: OutlineInputBorder()),
  filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(48))),
);

// Chế độ NCT (design.md §2.1, SRS: tương phản ≥ 7:1) — chỉ dùng: chữ đen / nền trắng, nút primaryStrong, SOS và lỗi emergency
const primaryStrong = Color(0xFF08545C);
const emergency = Color(0xFFA8201A);
const elderOk = Color(0xFF1B5E20); // nút "Tôi ổn" khi NCT tự hủy sự cố — đủ đậm cho chữ trắng ≥ 7:1
const textElder = Color(0xFF000000);
final elderTheme = appTheme.copyWith(
  scaffoldBackgroundColor: Colors.white,
  colorScheme: appTheme.colorScheme.copyWith(primary: primaryStrong, error: emergency, surface: Colors.white, onSurface: textElder),
);

/// "2026-12-07" → "07/12/2026"; giờ UTC đổi sang ngày trên máy như CMS ("2027-01-03T20:00:00Z" → "04/01/2027")
String formatDate(String? iso) {
  final d = iso == null ? null : DateTime.tryParse(iso)?.toLocal();
  if (d == null) return '';
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(d.day)}/${two(d.month)}/${d.year}';
}

/// "2026-12-07T03:15:00.000Z" → "07/12/2026 10:15" (giờ trên máy)
String formatDateTime(String? iso) {
  if (iso == null) return '';
  final d = DateTime.parse(iso).toLocal();
  String two(int n) => n.toString().padLeft(2, '0');
  return '${two(d.day)}/${two(d.month)}/${d.year} ${two(d.hour)}:${two(d.minute)}';
}

/// 99000 → "99.000 đ"
String formatMoney(int vnd) {
  final digits = vnd.toString().replaceAllMapped(RegExp(r'\B(?=(\d{3})+(?!\d))'), (m) => '.');
  return '$digits đ';
}

/// Nhãn gói (FSD §2.3): xám "Chưa có gói" · teal Basic · tím Advanced · vàng khi còn ≤ 7 ngày
Widget planChip(Map<String, dynamic>? plan) {
  if (plan == null) return const Chip(label: Text('Chưa có gói'));
  final tier = plan['tier'] == 'ADVANCED' ? 'Advanced' : 'Basic';
  final int daysLeft = plan['daysLeft'];
  final text = daysLeft <= 7 ? '$tier · còn $daysLeft ngày' : '$tier · đến ${formatDate(plan['endDate'])}';
  final color = daysLeft <= 7
      ? const Color(0xFFFFE08A)
      : plan['tier'] == 'ADVANCED'
      ? const Color(0xFFE6DAFB)
      : const Color(0xFFD3ECEE);
  return Chip(label: Text(text), backgroundColor: color);
}

// Nguồn / kết quả sự cố (R02, F18, F19)
const sourceLabels = {
  'CAMERA': 'Camera phát hiện ngã',
  'HEART_RATE': 'Nhịp tim bất thường',
  'SOS': 'Bấm SOS',
  'WEARABLE_FALL': 'Vòng tay phát hiện ngã',
  'MANUAL': 'Nhân viên', // FSD F18: nguồn "Nhân viên" (NV theo dõi tạo)
};
const resultLabels = {
  'NO_ACTION': 'Không cần xử lý',
  'RESCUED': 'Đã cứu hộ',
  'EXTERNAL': 'Gọi xe ngoài',
  'FAMILY_HANDLED': 'Người thân tự xử lý',
};

const roleLabels = {
  'FAMILY': 'Người thân',
  'RESPONDER': 'Nhân viên hiện trường',
  'MONITOR': 'Nhân viên theo dõi',
  'ADMIN': 'Quản trị viên',
};

/// Thông báo nhỏ ở đáy màn hình trong 3 giây. success = true → nền xanh lá.
void showToast(BuildContext context, String message, {bool success = false}) {
  ScaffoldMessenger.of(context)
      .showSnackBar(SnackBar(content: Text(message), backgroundColor: success ? const Color(0xFF1B7F3B) : null));
}

const genderLabels = {'MALE': 'Nam', 'FEMALE': 'Nữ', 'OTHER': 'Khác'};

const bloodTypes = ['A', 'B', 'AB', 'O'];

/// Tiền sử bản thân theo bảng "Tiền sử bệnh" của Giấy khám sức khỏe Mẫu số 03 — trùng CONDITIONS ở backend
const conditionLabels = {
  'INJURY_5Y': 'Bệnh hoặc bị thương trong 5 năm qua',
  'NEURO': 'Bệnh thần kinh, chấn thương đầu',
  'EYE': 'Bệnh mắt, giảm thị lực',
  'EAR': 'Bệnh tai, giảm nghe, mất thăng bằng',
  'HEART': 'Bệnh tim, nhồi máu cơ tim',
  'PACEMAKER': 'Đã can thiệp tim (stent, máy tạo nhịp, thay van)',
  'HYPERTENSION': 'Tăng huyết áp',
  'DYSPNEA': 'Khó thở',
  'LUNG': 'Bệnh phổi, hen, viêm phế quản mạn',
  'KIDNEY': 'Bệnh thận, lọc máu',
  'ALCOHOL_ADDICTION': 'Nghiện rượu, bia',
  'DIABETES': 'Đái tháo đường',
  'MENTAL': 'Bệnh tâm thần',
  'UNCONSCIOUS': 'Mất ý thức, rối loạn ý thức',
  'FAINTING': 'Ngất, chóng mặt',
  'DIGESTIVE': 'Bệnh tiêu hóa',
  'SLEEP': 'Rối loạn giấc ngủ, ngưng thở khi ngủ',
  'STROKE': 'Tai biến mạch máu não, liệt',
  'SPINE': 'Bệnh, tổn thương cột sống',
  'ALCOHOL': 'Uống rượu thường xuyên',
  'DRUGS': 'Dùng chất gây nghiện',
};

/// Nhóm bệnh để người thân dễ tìm ở F05 (mỗi mã nằm đúng 1 nhóm)
const conditionGroups = {
  'Tim mạch, huyết áp': ['HYPERTENSION', 'HEART', 'PACEMAKER', 'STROKE'],
  'Hô hấp, giấc ngủ': ['DYSPNEA', 'LUNG', 'SLEEP'],
  'Thần kinh, tâm thần': ['NEURO', 'MENTAL', 'UNCONSCIOUS', 'FAINTING'],
  'Mắt, tai': ['EYE', 'EAR'],
  'Nội tiết, thận, tiêu hóa': ['DIABETES', 'KIDNEY', 'DIGESTIVE'],
  'Cơ xương, chấn thương': ['SPINE', 'INJURY_5Y'],
  'Rượu bia, chất gây nghiện': ['ALCOHOL', 'ALCOHOL_ADDICTION', 'DRUGS'],
};

/// Mọi bệnh đã khai (danh sách + bệnh khác), vd ['Tăng huyết áp', 'Thoái hóa khớp gối']
List<String> conditionNames(Map elder) => [
  for (final code in (elder['conditions'] as List?) ?? []) conditionLabels[code] ?? '$code',
  if (elder['otherCondition'] != null) elder['otherCondition'],
];

/// "Nhóm máu O · Tăng huyết áp, Đái tháo đường"; chưa khai gì → ''
String healthLine(Map elder) {
  final names = conditionNames(elder);
  return [
    if (elder['bloodType'] != null) 'Nhóm máu ${elder['bloodType']}',
    if (names.isNotEmpty) names.join(', '),
  ].join(' · ');
}

/// "vừa xong" · "5 phút trước" · "3 giờ trước" · "2 ngày trước" (FSD F06 "hoạt động … trước")
String timeAgo(String? iso) {
  if (iso == null) return 'chưa có';
  final d = DateTime.now().difference(DateTime.parse(iso));
  if (d.inMinutes < 1) return 'vừa xong';
  if (d.inHours < 1) return '${d.inMinutes} phút trước';
  if (d.inDays < 1) return '${d.inHours} giờ trước';
  return '${d.inDays} ngày trước';
}
