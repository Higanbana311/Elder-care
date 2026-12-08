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

/// "2026-12-07" → "07/12/2026"
String formatDate(String? iso) {
  if (iso == null || iso.length < 10) return '';
  return '${iso.substring(8, 10)}/${iso.substring(5, 7)}/${iso.substring(0, 4)}';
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
  'MANUAL': 'Trung tâm tạo',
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
