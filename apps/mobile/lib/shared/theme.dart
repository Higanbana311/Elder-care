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
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(48)),
  ),
);

/// "2026-12-07" → "07/12/2026"
String formatDate(String? iso) {
  if (iso == null || iso.length < 10) return '';
  return '${iso.substring(8, 10)}/${iso.substring(5, 7)}/${iso.substring(0, 4)}';
}

const roleLabels = {
  'FAMILY': 'Người thân',
  'RESPONDER': 'Nhân viên hiện trường',
  'MONITOR': 'Nhân viên theo dõi',
  'ADMIN': 'Quản trị viên',
};

/// Thông báo nhỏ ở đáy màn hình trong 3 giây. success = true → nền xanh lá.
void showToast(BuildContext context, String message, {bool success = false}) {
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(
    content: Text(message),
    backgroundColor: success ? const Color(0xFF1B7F3B) : null,
  ));
}
