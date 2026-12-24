// F30, F31, F32: vẽ được trên điện thoại nhỏ, gửi tin, đóng thì ẩn ô nhập, lỗi hiện dưới đúng ô.
// Máy chủ giả: mỗi lần app gọi API thì trả lại dữ liệu trong `replies`, không cần backend thật.
import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:eldercare/family_mode/f30_support_tickets_screen.dart';
import 'package:eldercare/family_mode/f32_support_ticket_screen.dart';
import 'package:eldercare/shared/api_client.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

// "GET /elders" → (mã HTTP, nội dung trả về)
final replies = <String, (int, Object)>{};
final sent = <String, dynamic>{}; // body app đã gửi

class FakeServer implements HttpClientAdapter {
  @override
  Future<ResponseBody> fetch(RequestOptions options, Stream<Uint8List>? body, Future<void>? cancel) async {
    final key = '${options.method} ${options.path}';
    sent[key] = options.data;
    final (status, json) = replies[key]!;
    return ResponseBody.fromString(jsonEncode(json), status, headers: {
      'content-type': ['application/json'],
    });
  }

  @override
  void close({bool force = false}) {}
}

Map<String, dynamic> ticket({String status = 'NEW', List<String> replies = const []}) => {
  'id': 't1',
  'category': 'TECHNICAL',
  'title': 'Vòng tay mất kết nối',
  'status': status,
  'elderName': 'Nguyễn Thị Hoa',
  'familyName': 'Người thân mẫu',
  'handledByName': status == 'NEW' ? null : 'Nhân viên theo dõi',
  'lastMessageAt': '2026-12-23T03:00:00.000Z',
  'createdAt': '2026-12-23T03:00:00.000Z',
  'messages': [
    {'senderName': 'Người thân mẫu', 'senderRole': 'FAMILY', 'content': 'Từ sáng nay', 'at': '2026-12-23T03:00:00.000Z'},
    for (final text in replies)
      {'senderName': 'Nhân viên theo dõi', 'senderRole': 'MONITOR', 'content': text, 'at': '2026-12-23T04:00:00.000Z'},
  ],
};

void main() {
  setUp(() {
    replies.clear();
    sent.clear();
    dio.httpClientAdapter = FakeServer();
  });

  Future<void> pumpPhone(WidgetTester tester, Widget screen) async {
    tester.view.physicalSize = const Size(360 * 3, 740 * 3); // điện thoại nhỏ
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(home: screen));
    await tester.pumpAndSettle();
  }

  testWidgets('F30 trống → tạo ở F31 (sai thì báo dưới ô) → mở F32', (tester) async {
    replies['GET /support-tickets?size=50'] = (200, {'data': {'items': []}});
    replies['GET /elders'] = (200, {'data': [{'id': 'e1', 'fullName': 'Nguyễn Thị Hoa'}]});
    replies['POST /support-tickets'] = (
      400,
      {'error': {'code': 'VALIDATION_ERROR', 'message': 'Sai', 'details': [{'field': 'title', 'message': 'Tiêu đề từ 5–100 ký tự'}]}},
    );
    await pumpPhone(tester, const SupportTicketsScreen());
    expect(find.text('Chưa có yêu cầu nào'), findsOneWidget);

    await tester.tap(find.text('Tạo yêu cầu'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Loại yêu cầu'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Thanh toán').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Gửi yêu cầu'));
    await tester.pumpAndSettle();
    expect(find.text('Tiêu đề từ 5–100 ký tự'), findsOneWidget);

    replies['POST /support-tickets'] = (201, {'data': ticket()});
    replies['GET /support-tickets/t1'] = (200, {'data': ticket()});
    await tester.enterText(find.widgetWithText(TextField, 'Tiêu đề'), 'Vòng tay mất kết nối');
    await tester.enterText(find.widgetWithText(TextField, 'Nội dung'), 'Từ sáng nay');
    await tester.tap(find.text('Gửi yêu cầu'));
    await tester.pumpAndSettle();
    expect(sent['POST /support-tickets'], {
      'elderId': null,
      'category': 'PAYMENT',
      'title': 'Vòng tay mất kết nối',
      'content': 'Từ sáng nay',
    });
    expect(find.byType(SupportTicketScreen), findsOneWidget);
    expect(find.text('Từ sáng nay'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('F30 có dữ liệu → chạm thẻ mở F32', (tester) async {
    replies['GET /support-tickets?size=50'] = (200, {'data': {'items': [ticket(status: 'IN_PROGRESS')]}});
    replies['GET /support-tickets/t1'] = (200, {'data': ticket(status: 'IN_PROGRESS')});
    await pumpPhone(tester, const SupportTicketsScreen());
    expect(find.text('Đang xử lý'), findsOneWidget);
    await tester.tap(find.text('Vòng tay mất kết nối'));
    await tester.pumpAndSettle();
    expect(find.text('Nhân viên xử lý: Nhân viên theo dõi'), findsOneWidget);
  });

  testWidgets('F32 gửi tin rồi đóng → ẩn ô nhập tin', (tester) async {
    replies['GET /support-tickets/t1'] = (200, {'data': ticket(status: 'IN_PROGRESS')});
    replies['POST /support-tickets/t1/messages'] = (200, {'data': ticket(status: 'IN_PROGRESS', replies: ['Đã nhận tin'])});
    replies['POST /support-tickets/t1/close'] = (200, {'data': ticket(status: 'CLOSED')});
    await pumpPhone(tester, const SupportTicketScreen(ticketId: 't1'));

    await tester.enterText(find.byType(TextField), 'Còn ai không');
    await tester.tap(find.byTooltip('Gửi'));
    await tester.pumpAndSettle();
    expect(sent['POST /support-tickets/t1/messages'], {'content': 'Còn ai không'});
    expect(find.text('Đã nhận tin'), findsOneWidget);
    expect(find.text('Còn ai không'), findsNothing); // ô nhập đã được xóa trắng

    await tester.tap(find.text('Đóng'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(TextButton, 'Đóng yêu cầu'));
    await tester.pumpAndSettle();
    expect(find.byType(TextField), findsNothing);
    expect(find.text('Đã đóng'), findsOneWidget);
  });

  testWidgets('F32 trung tâm vừa đóng → báo lỗi, tải lại, ẩn ô nhập tin', (tester) async {
    replies['GET /support-tickets/t1'] = (200, {'data': ticket(status: 'IN_PROGRESS')});
    replies['POST /support-tickets/t1/messages'] = (409, {'error': {'code': 'TICKET_CLOSED', 'message': 'Yêu cầu đã đóng'}});
    await pumpPhone(tester, const SupportTicketScreen(ticketId: 't1'));
    replies['GET /support-tickets/t1'] = (200, {'data': ticket(status: 'CLOSED')});
    await tester.enterText(find.byType(TextField), 'Hỏi thêm');
    await tester.tap(find.byTooltip('Gửi'));
    await tester.pumpAndSettle();
    expect(find.text('Yêu cầu đã đóng'), findsOneWidget);
    expect(find.byType(TextField), findsNothing);
  });
}
