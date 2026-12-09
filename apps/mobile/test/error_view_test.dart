// ErrorView (FSD §2.2): nút theo error.code.
import 'package:eldercare/shared/api_client.dart';
import 'package:eldercare/shared/error_view.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

Future<void> show(WidgetTester tester, ApiError error, {String? elderId}) =>
    tester.pumpWidget(MaterialApp(home: Scaffold(body: ErrorView(error, onRetry: () {}, elderId: elderId))));

void main() {
  testWidgets('NOT_FOUND / FORBIDDEN → Về trang chủ', (tester) async {
    await show(tester, ApiError('NOT_FOUND', 'Không tìm thấy dữ liệu', null));
    expect(find.text('Về trang chủ'), findsOneWidget);
    await show(tester, ApiError('FORBIDDEN', 'Bạn không có quyền', null));
    expect(find.text('Về trang chủ'), findsOneWidget);
  });

  testWidgets('PLAN_REQUIRED có elderId → Xem gói dịch vụ; không có elderId → Thử lại', (tester) async {
    await show(tester, ApiError('PLAN_REQUIRED', 'Cần gói Advanced', null), elderId: 'e1');
    expect(find.text('Xem gói dịch vụ'), findsOneWidget);
    await show(tester, ApiError('PLAN_REQUIRED', 'Cần gói Advanced', null));
    expect(find.text('Thử lại'), findsOneWidget);
  });

  testWidgets('mất mạng → Thử lại', (tester) async {
    await show(tester, ApiError('NETWORK', 'Không có kết nối mạng. Vui lòng thử lại.', null));
    expect(find.text('Thử lại'), findsOneWidget);
    expect(find.text('Về trang chủ'), findsNothing);
  });
}
