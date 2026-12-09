// Hiển thị lỗi theo error.code cho app (FSD §2.2) và mục cần gói Advanced (FSD §2.3) — dùng chung các màn.
import 'package:flutter/material.dart';

import '../family_mode/f15_packages_screen.dart';
import 'api_client.dart';

// Mở F15 của một NCT khi chỉ có id (push SUBSCRIPTION_ACTIVE, lỗi PLAN_REQUIRED) — lấy tên qua #12
Future<void> openPackages(NavigatorState nav, String elderId) async {
  try {
    final elder = await callApi('GET', '/elders/$elderId');
    nav.push(MaterialPageRoute(builder: (_) => PackagesScreen(elderId: elderId, elderName: elder['fullName'])));
  } on ApiError catch (e) {
    debugPrint('Không mở được Gói dịch vụ: ${e.code}'); // mất mạng: người dùng mở lại từ F06
  }
}

// Khối lỗi khi tải màn: FORBIDDEN / NOT_FOUND → "Về trang chủ"; PLAN_REQUIRED → "Xem gói dịch vụ"; lỗi khác → "Thử lại"
class ErrorView extends StatelessWidget {
  const ErrorView(this.error, {super.key, required this.onRetry, this.elderId});

  final ApiError error;
  final VoidCallback onRetry;
  final String? elderId; // có thì PLAN_REQUIRED mở được F15 của NCT đó

  @override
  Widget build(BuildContext context) {
    final nav = Navigator.of(context);
    final id = elderId;
    final Widget action = switch (error.code) {
      'FORBIDDEN' || 'NOT_FOUND' => FilledButton(
        onPressed: () => nav.popUntil((route) => route.isFirst),
        child: const Text('Về trang chủ'),
      ),
      'PLAN_REQUIRED' when id != null => FilledButton(
        onPressed: () => openPackages(nav, id),
        child: const Text('Xem gói dịch vụ'),
      ),
      _ => TextButton(onPressed: onRetry, child: const Text('Thử lại')),
    };
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [Text(error.message, textAlign: TextAlign.center), const SizedBox(height: 16), action],
        ),
      ),
    );
  }
}

// PLAN_REQUIRED khi bấm một hành động → dialog + nút chính "Xem gói dịch vụ" (FSD §2.2)
Future<void> showPlanRequired(BuildContext context, String elderId, String message) {
  final nav = Navigator.of(context);
  return showDialog(
    context: context,
    builder: (dialogContext) => AlertDialog(
      content: Text(message),
      actions: [
        TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Đóng')),
        FilledButton(
          onPressed: () {
            Navigator.pop(dialogContext);
            openPackages(nav, elderId);
          },
          child: const Text('Xem gói dịch vụ'),
        ),
      ],
    ),
  );
}

// Mục cần Advanced trên NCT chưa có Advanced (FSD §2.3): bottom sheet, không gọi API
void showAdvancedRequired(BuildContext context, VoidCallback openPackagesScreen) {
  showModalBottomSheet(
    context: context,
    builder: (sheetContext) => Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.lock_outline, size: 40),
          const SizedBox(height: 12),
          const Text('Cần gói Advanced để dùng vòng tay đo nhịp tim', textAlign: TextAlign.center, style: TextStyle(fontSize: 18)),
          const SizedBox(height: 20),
          FilledButton(
            onPressed: () {
              Navigator.pop(sheetContext);
              openPackagesScreen();
            },
            child: const Text('Xem gói dịch vụ'),
          ),
        ],
      ),
    ),
  );
}
