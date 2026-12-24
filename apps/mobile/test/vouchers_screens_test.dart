// F29 (chọn mã giảm giá) và ô mã giảm giá ở F16. Backend được giả bằng cách chặn request của dio.
import 'package:dio/dio.dart';
import 'package:eldercare/family_mode/f16_subscribe_screen.dart';
import 'package:eldercare/family_mode/f29_vouchers_screen.dart';
import 'package:eldercare/shared/api_client.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

dynamic sentBody; // nội dung F16 gửi lên #33

// GET /vouchers/available → trả vouchers · POST tạo đơn (#33) → báo VOUCHER_INVALID
void fakeBackend(List<Map<String, dynamic>> vouchers) {
  sentBody = null;
  dio.interceptors.clear();
  dio.interceptors.add(
    InterceptorsWrapper(
      onRequest: (options, handler) {
        if (options.path == '/vouchers/available?packageId=goi1') {
          return handler.resolve(Response(requestOptions: options, statusCode: 200, data: {'data': vouchers}));
        }
        sentBody = options.data;
        final body = {
          'error': {'code': 'VOUCHER_INVALID', 'message': 'Mã giảm giá không dùng được cho đơn này', 'details': null},
        };
        final res = Response(requestOptions: options, statusCode: 409, data: body);
        handler.reject(DioException(requestOptions: options, response: res, type: DioExceptionType.badResponse));
      },
    ),
  );
}

const giam10 = {
  'code': 'GIAM10',
  'description': 'Giảm 10% dịp Tết',
  'discount': 9900,
  'finalAmount': 89100,
  'endDate': '2027-01-31T03:00:00.000Z',
};

const f16 = MaterialApp(
  home: SubscribeScreen(
    elderId: 'nct1',
    elderName: 'Lê Thị Tư',
    package: {'id': 'goi1', 'name': 'Basic 1 tháng', 'tier': 'BASIC', 'durationDays': 30, 'price': 99000},
    startDate: '2026-12-24T03:00:00.000Z',
  ),
);

void main() {
  // Màn hình cao để thấy hết F16, khỏi phải cuộn
  void tallScreen(WidgetTester tester) {
    tester.view.physicalSize = const Size(1200, 3600);
    addTearDown(tester.view.reset);
  }

  Future<void> chooseGiam10(WidgetTester tester) async {
    await tester.tap(find.text('Chọn mã giảm giá'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('GIAM10 · giảm 9.900 đ'));
    await tester.pumpAndSettle();
  }

  testWidgets('F16 → F29: chọn mã thì hiện giá gốc, giảm, phải trả; bỏ mã thì về giá gốc', (tester) async {
    tallScreen(tester);
    fakeBackend([giam10]);
    await tester.pumpWidget(f16);
    expect(find.text('Thanh toán 99.000 đ'), findsOneWidget);

    await chooseGiam10(tester);
    expect(find.text('Mã giảm giá: GIAM10'), findsOneWidget);
    expect(find.text('Giá gốc: 99.000 đ'), findsOneWidget);
    expect(find.text('Giảm: -9.900 đ'), findsOneWidget);
    expect(find.text('Phải trả: 89.100 đ'), findsOneWidget);
    expect(find.text('Thanh toán 89.100 đ'), findsOneWidget);

    await tester.tap(find.byTooltip('Bỏ mã'));
    await tester.pumpAndSettle();
    expect(find.text('Thanh toán 99.000 đ'), findsOneWidget);
    expect(find.text('Chọn mã giảm giá'), findsOneWidget);
  });

  testWidgets('F16: gửi voucherCode, không gửi số tiền; mã bị từ chối thì bỏ mã, về giá gốc', (tester) async {
    tallScreen(tester);
    fakeBackend([giam10]);
    await tester.pumpWidget(f16);
    await chooseGiam10(tester);
    await tester.tap(find.text('Đồng ý Điều khoản dịch vụ'));
    await tester.tap(find.textContaining('Cho phép nhân viên trung tâm'));
    await tester.pump();
    await tester.tap(find.text('Thanh toán 89.100 đ'));
    await tester.pumpAndSettle();

    expect(sentBody, {
      'packageId': 'goi1',
      'provider': 'VNPAY',
      'acceptTerms': true,
      'acceptCamera': true,
      'voucherCode': 'GIAM10',
    });
    expect(find.text('Mã giảm giá không dùng được cho đơn này'), findsOneWidget);
    expect(find.text('Thanh toán 99.000 đ'), findsOneWidget);
  });

  testWidgets('F29: không có mã nào → câu báo trống', (tester) async {
    fakeBackend([]);
    await tester.pumpWidget(const MaterialApp(home: VouchersScreen(packageId: 'goi1')));
    await tester.pumpAndSettle();
    expect(find.text('Chưa có mã giảm giá nào dùng được cho gói này'), findsOneWidget);
  });
}
