// Nhắc uống thuốc: E05 (nút "Đã uống"), E03 (tự mở E05, SOS ưu tiên), F24 / F25 (danh sách, form). Backend được giả lập.
import 'dart:convert';

import 'package:dio/dio.dart';
import 'package:eldercare/elder_mode/e03_elder_home.dart';
import 'package:eldercare/elder_mode/e05_medications_today_screen.dart';
import 'package:eldercare/family_mode/f24_medications_screen.dart';
import 'package:eldercare/family_mode/f25_medication_form_screen.dart';
import 'package:eldercare/shared/api_client.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

// Trả lời callApi() bằng dữ liệu của test: answer(method, path, body) → (mã HTTP, nội dung)
class FakeBackend implements HttpClientAdapter {
  FakeBackend(this.answer);
  final (int, Object) Function(String method, String path, dynamic body) answer;
  final calls = <String>[];

  @override
  Future<ResponseBody> fetch(RequestOptions options, Stream<Uint8List>? stream, Future<void>? cancel) async {
    calls.add('${options.method} ${options.path}');
    final (status, content) = answer(options.method, options.path, options.data);
    return ResponseBody.fromString(jsonEncode(content), status, headers: {
      'content-type': ['application/json'],
    });
  }

  @override
  void close({bool force = false}) {}
}

Map<String, dynamic> dose(String status, {String id = 'l1', String time = '08:00'}) => {
  'logId': status == 'UPCOMING' ? null : id,
  'medicationId': 'm1',
  'name': 'Amlodipin 5 mg',
  'dose': '1 viên',
  'note': 'Uống sau ăn',
  'time': time,
  'status': status,
};

void main() {
  final spoken = <String>[]; // các câu máy đã đọc

  setUp(() {
    spoken.clear();
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    messenger.setMockMethodCallHandler(const MethodChannel('eldercare/secure'), (call) async => null);
    messenger.setMockMethodCallHandler(const MethodChannel('flutter_tts'), (call) async {
      if (call.method == 'speak') spoken.add('${call.arguments is Map ? call.arguments['text'] : call.arguments}');
      return 1;
    });
    // Quyền: 0 = từ chối → E03 hiện banner "Điện thoại chưa đủ quyền" (trường hợp chật nhất)
    messenger.setMockMethodCallHandler(const MethodChannel('flutter.baseflow.com/permissions/methods'), (call) async => 0);
  });

  Future<void> pumpPhone(WidgetTester tester, Widget screen) async {
    tester.view.physicalSize = const Size(360 * 3, 640 * 3); // điện thoại nhỏ
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(home: screen));
    for (var i = 0; i < 10; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
  }

  Map<String, dynamic> deviceMe({Object? incident}) => {
    'data': {
      'elder': {'id': 'e1', 'fullName': 'Nguyễn Thị Hoa'},
      'plan': null,
      'wearableCode': null,
      'wearable': null,
      'openIncident': incident,
    },
  };

  testWidgets('E05: đọc nhắc 1 lần, bấm "Đã uống" thì gọi #100 và hết nút', (tester) async {
    var status = 'PENDING';
    final backend = FakeBackend((method, path, _) {
      if (method == 'POST') status = 'TAKEN';
      return (200, {'data': method == 'POST' ? {} : [dose(status), dose('UPCOMING', time: '20:00')]});
    });
    dio.httpClientAdapter = backend;
    await pumpPhone(tester, const MedicationsTodayScreen());
    expect(find.text('Đã uống'), findsOneWidget);
    expect(find.textContaining('Chưa tới giờ', skipOffstage: false), findsOneWidget);
    expect(spoken, ['Đến giờ uống thuốc. Amlodipin 5 mg, 1 viên']);

    await tester.pump(const Duration(seconds: 30)); // tự tải lại, không đọc lại
    await tester.pump(const Duration(milliseconds: 100));
    expect(spoken, hasLength(1));

    await tester.tap(find.text('Đã uống'));
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /device/medication-logs/l1/taken'));
    expect(find.widgetWithText(FilledButton, 'Đã uống'), findsNothing);
    expect(find.textContaining('· Đã uống'), findsOneWidget);
    expect(spoken.last, 'Đã ghi nhận');
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('E05: liều vừa quá giờ → hiện câu lỗi và "Đã quá giờ"', (tester) async {
    var status = 'PENDING';
    dio.httpClientAdapter = FakeBackend((method, path, _) {
      if (method == 'GET') return (200, {'data': [dose(status)]});
      status = 'MISSED';
      return (409, {'error': {'code': 'MEDICATION_LOG_CLOSED', 'message': 'Đã quá giờ xác nhận liều này'}});
    });
    await pumpPhone(tester, const MedicationsTodayScreen());
    await tester.tap(find.text('Đã uống'));
    await tester.pumpAndSettle();
    expect(find.text('Đã quá giờ xác nhận liều này'), findsOneWidget);
    expect(find.textContaining('· Đã quá giờ'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('E03: có liều đến giờ → tự mở E05 đúng 1 lần; không tràn trên máy nhỏ', (tester) async {
    dio.httpClientAdapter = FakeBackend((_, path, _) => (200, path == '/device/me' ? deviceMe() : {'data': [dose('PENDING')]}));
    await pumpPhone(tester, const ElderHome());
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(MedicationsTodayScreen), findsOneWidget);
    await tester.tap(find.text('Về màn hình chính'));
    for (var i = 0; i < 10; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.byType(MedicationsTodayScreen), findsNothing);
    expect(find.text('Điện thoại chưa đủ quyền', skipOffstage: false), findsOneWidget);
    expect(find.text('Thuốc hôm nay', skipOffstage: false), findsOneWidget);
    expect(tester.takeException(), isNull); // tràn màn hình sẽ thành lỗi ở đây

    await tester.pump(const Duration(seconds: 61)); // lượt hỏi sau: không mở lại
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(MedicationsTodayScreen), findsNothing);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('E03: đang có sự cố → KHÔNG tự mở E05; sự cố đóng rồi mới nhắc', (tester) async {
    Object? incident = {'id': 'i1', 'status': 'NEW', 'mission': null};
    dio.httpClientAdapter = FakeBackend((_, path, _) => (200, path == '/device/me' ? deviceMe(incident: incident) : {'data': [dose('PENDING')]}));
    await pumpPhone(tester, const ElderHome());
    expect(find.text('Tôi ổn'), findsOneWidget);
    expect(find.byType(MedicationsTodayScreen), findsNothing);
    incident = null;
    await tester.pump(const Duration(seconds: 61));
    await tester.pump(const Duration(seconds: 1));
    expect(find.byType(MedicationsTodayScreen), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('E03: API thuốc lỗi → nút SOS vẫn bình thường, không hiện lỗi', (tester) async {
    dio.httpClientAdapter = FakeBackend(
      (_, path, _) => path == '/device/me' ? (200, deviceMe()) : (500, {'error': {'code': 'INTERNAL_ERROR', 'message': 'Hỏng'}}),
    );
    await pumpPhone(tester, const ElderHome());
    expect(find.text('SOS'), findsOneWidget);
    expect(find.text('Hỏng'), findsNothing);
    expect(find.text('Thuốc hôm nay'), findsNothing);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets('F24: thuốc đang uống có nút ngừng, thuốc đã ngừng thì không; ngừng gọi #97', (tester) async {
    Map<String, dynamic> med(String id, String name, bool active) => {
      'id': id, 'name': name, 'dose': '1 viên', 'note': null, 'times': ['08:00', '20:00'], 'startDate': '2026-01-10', 'endDate': null, 'active': active,
    };
    final backend = FakeBackend((_, _, _) => (200, {'data': [med('m1', 'Amlodipin', true), med('m2', 'Metformin', false)]}));
    dio.httpClientAdapter = backend;
    await pumpPhone(tester, const MedicationsScreen(elderId: 'e1'));
    expect(find.text('Đã ngừng'), findsOneWidget);
    expect(find.text('Ngừng thuốc'), findsOneWidget);
    await tester.tap(find.text('Ngừng thuốc'));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(TextButton, 'Ngừng thuốc').last);
    await tester.pumpAndSettle();
    expect(backend.calls, contains('POST /medications/m1/stop'));
    expect(tester.takeException(), isNull);
  });

  testWidgets('F24: thuốc qua ngày kết thúc → "Đã hết ngày uống"; còn hạn hoặc đã ngừng thì không', (tester) async {
    Map<String, dynamic> med(String id, String? endDate, bool active) => {
      'id': id, 'name': id, 'dose': '1 viên', 'note': null, 'times': ['08:00'], 'startDate': '2026-01-10', 'endDate': endDate, 'active': active,
    };
    final today = DateTime.now().toIso8601String().substring(0, 10); // uống tới hết hôm nay → còn hạn
    dio.httpClientAdapter = FakeBackend(
      (_, _, _) => (200, {'data': [med('Hết hạn', '2026-01-20', true), med('Hôm nay cuối', today, true), med('Đã bỏ', '2026-01-20', false)]}),
    );
    await pumpPhone(tester, const MedicationsScreen(elderId: 'e1'));
    expect(find.text('Đã hết ngày uống', skipOffstage: false), findsOneWidget);
    expect(find.text('Đã ngừng', skipOffstage: false), findsOneWidget);
  });

  testWidgets('F25: sửa thì điền sẵn, gửi PUT; lỗi máy chủ hiện dưới đúng ô', (tester) async {
    dynamic sent;
    dio.httpClientAdapter = FakeBackend((_, _, body) {
      sent = body;
      return (400, {
        'error': {
          'code': 'VALIDATION_ERROR',
          'message': 'Dữ liệu không hợp lệ',
          'details': [{'field': 'times', 'message': 'Chọn từ 1 đến 6 giờ uống'}],
        },
      });
    });
    await pumpPhone(
      tester,
      const MedicationFormScreen(
        elderId: 'e1',
        medication: {'id': 'm1', 'name': 'Amlodipin', 'dose': '1 viên', 'note': null, 'times': ['08:00'], 'startDate': '2026-01-10', 'endDate': '2026-02-10', 'active': true},
      ),
    );
    expect(find.text('10/02/2026'), findsOneWidget);
    await tester.tap(find.byTooltip('Bỏ giờ 08:00'));
    await tester.tap(find.byTooltip('Bỏ ngày kết thúc'));
    await tester.pump();
    expect(find.text('Uống lâu dài'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Lưu'), 200, scrollable: find.byType(Scrollable).first);
    await tester.tap(find.text('Lưu'));
    await tester.pumpAndSettle();
    expect(sent, {'name': 'Amlodipin', 'dose': '1 viên', 'times': [], 'startDate': '2026-01-10', 'endDate': null, 'note': ''});
    expect(find.text('Chọn từ 1 đến 6 giờ uống', skipOffstage: false), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
