// F27 (lịch sử giao dịch) và F28 (chi tiết). Backend được giả bằng cách chặn request của dio.
import 'package:dio/dio.dart';
import 'package:eldercare/family_mode/f27_payments_screen.dart';
import 'package:eldercare/family_mode/f28_payment_detail_screen.dart';
import 'package:eldercare/shared/api_client.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

final asked = <String>[]; // các đường dẫn màn hình đã gọi

Map<String, dynamic> payment(int n, String status) => {
  'id': 'p$n',
  'orderId': 'ORDER$n',
  'elderName': 'Lê Thị Tư',
  'packageName': 'Gói số $n',
  'tier': 'BASIC',
  'durationDays': 30,
  'provider': 'VNPAY',
  'status': status,
  'originalAmount': 99000,
  'discount': 9000,
  'amount': 90000,
  'voucherCode': 'GIAM10',
  'createdAt': '2026-12-20T03:00:00.000Z',
  'paidAt': null,
};

// answer(path) trả phần "data"; trả null → giả backend báo lỗi
void fakeBackend(Object? Function(String path) answer) {
  asked.clear();
  dio.interceptors.clear();
  dio.interceptors.add(
    InterceptorsWrapper(
      onRequest: (options, handler) {
        asked.add(options.path);
        final data = answer(options.path);
        if (data != null) {
          handler.resolve(Response(requestOptions: options, statusCode: 200, data: {'data': data}));
        } else {
          final body = {
            'error': {'code': 'INTERNAL', 'message': 'Máy chủ gặp lỗi', 'details': null},
          };
          final res = Response(requestOptions: options, statusCode: 403, data: body);
          handler.reject(DioException(requestOptions: options, response: res, type: DioExceptionType.badResponse));
        }
      },
    ),
  );
}

void main() {
  testWidgets('F27: hiện đơn, chọn trạng thái thì gọi API kèm status', (tester) async {
    fakeBackend(
      (path) => path.contains('status=EXPIRED')
          ? {'items': <dynamic>[], 'total': 0}
          : {
              'items': [payment(1, 'PAID'), payment(2, 'PENDING')],
              'total': 2,
            },
    );
    await tester.pumpWidget(const MaterialApp(home: PaymentsScreen()));
    await tester.pumpAndSettle();
    expect(find.text('Gói số 1'), findsOneWidget);
    expect(find.text('90.000 đ'), findsNWidgets(2));
    expect(find.text('Đã thanh toán'), findsNWidgets(2)); // 1 ở hàng lọc + 1 ở đơn

    await tester.ensureVisible(find.widgetWithText(ChoiceChip, 'Hết hạn'));
    await tester.tap(find.widgetWithText(ChoiceChip, 'Hết hạn'));
    await tester.pumpAndSettle();
    expect(asked.last, '/payments?page=1&size=20&status=EXPIRED');
    expect(find.text('Không có giao dịch ở trạng thái này'), findsOneWidget);
  });

  testWidgets('F27: cuộn tới cuối thì tải trang 2, hết đơn thì không gọi nữa', (tester) async {
    fakeBackend((path) {
      final first = path.contains('page=1') ? 1 : 21;
      final last = path.contains('page=1') ? 20 : 25;
      return {
        'items': [for (var n = first; n <= last; n++) payment(n, 'PAID')],
        'total': 25,
      };
    });
    await tester.pumpWidget(const MaterialApp(home: PaymentsScreen()));
    await tester.pumpAndSettle();
    expect(asked.length, 1);

    final list = find.byType(ListView);
    for (var i = 0; i < 6; i++) {
      await tester.drag(list, const Offset(0, -1500));
      await tester.pumpAndSettle();
    }
    expect(asked, ['/payments?page=1&size=20', '/payments?page=2&size=20']);
    expect(find.text('Gói số 25'), findsOneWidget);
  });

  testWidgets('F27: tải lỗi → khung lỗi, "Thử lại" thì tải được', (tester) async {
    var broken = true;
    fakeBackend((_) => broken ? null : {'items': <dynamic>[], 'total': 0});
    await tester.pumpWidget(const MaterialApp(home: PaymentsScreen()));
    await tester.pumpAndSettle();
    expect(find.text('Máy chủ gặp lỗi'), findsOneWidget);
    broken = false;
    await tester.tap(find.text('Thử lại'));
    await tester.pumpAndSettle();
    expect(find.text('Chưa có giao dịch nào'), findsOneWidget);
  });

  testWidgets('F28: hiện mã đơn, giá gốc, giảm, phải trả, trạng thái', (tester) async {
    fakeBackend((_) => payment(1, 'EXPIRED'));
    await tester.pumpWidget(const MaterialApp(home: PaymentDetailScreen(paymentId: 'p1')));
    await tester.pumpAndSettle();
    expect(asked, ['/payments/p1']);
    for (final text in ['Hết hạn', 'ORDER1', 'VNPay', '99.000 đ', '-9.000 đ', 'GIAM10', 'Lê Thị Tư']) {
      expect(find.text(text), findsOneWidget);
    }
    expect(find.text('90.000 đ'), findsNWidgets(2)); // số lớn ở trên + dòng "Phải trả"
  });
}
