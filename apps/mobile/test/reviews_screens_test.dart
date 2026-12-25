// Đánh giá sau sự cố: F33 (chấm sao), khối đánh giá ở F19, R05 (đánh giá của tôi), mở R05 từ R03 và từ thông báo.
// Backend được giả bằng cách chặn request của dio.
import 'package:dio/dio.dart';
import 'package:eldercare/family_mode/f19_incident_screen.dart';
import 'package:eldercare/family_mode/f33_review_screen.dart';
import 'package:eldercare/responder_mode/r03_history_screen.dart';
import 'package:eldercare/responder_mode/r05_my_reviews_screen.dart';
import 'package:eldercare/shared/api_client.dart';
import 'package:eldercare/shared/push.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

final asked = <String>[]; // "GET /đường-dẫn" màn hình đã gọi
Object? sentBody; // nội dung của lần POST cuối

// answer(yêu cầu) trả phần "data"; trả ApiError → giả backend báo lỗi đó
void fakeBackend(Object? Function(String request) answer) {
  asked.clear();
  sentBody = null;
  dio.interceptors.clear();
  dio.interceptors.add(
    InterceptorsWrapper(
      onRequest: (options, handler) {
        final request = '${options.method} ${options.path}';
        asked.add(request);
        if (options.method == 'POST') sentBody = options.data;
        final data = answer(request);
        if (data is! ApiError) {
          return handler.resolve(Response(requestOptions: options, statusCode: 200, data: {'data': data}));
        }
        final body = {
          'error': {'code': data.code, 'message': data.message, 'details': data.details},
        };
        final res = Response(requestOptions: options, statusCode: 409, data: body);
        handler.reject(DioException(requestOptions: options, response: res, type: DioExceptionType.badResponse));
      },
    ),
  );
}

Map<String, dynamic> incident(String status, String? result) => {
  'id': 'i1',
  'status': status,
  'result': result,
  'source': 'SOS',
  'sources': ['SOS'],
  'familyResponse': null,
  'createdAt': '2026-12-20T03:00:00.000Z',
  'closedAt': status == 'CLOSED' ? '2026-12-20T04:00:00.000Z' : null,
  'missions': <dynamic>[],
  'media': <dynamic>[],
  'heartRateSeries': <dynamic>[],
  'elder': {'fullName': 'Bà Mai'},
};

Map<String, dynamic> review(int rating, String? comment) => {
  'id': 'r$rating',
  'incidentId': 'i1',
  'rating': rating,
  'comment': comment,
  'elderName': 'Bà Mai',
  'responderName': 'Trần Văn Cứu',
  'createdAt': '2026-12-20T05:00:00.000Z',
};

final reviewButton = find.widgetWithText(FilledButton, 'Đánh giá');

void main() {
  tearDown(() => dio.interceptors.clear());

  testWidgets('F19 → F33 → chấm 4 sao → về F19 thấy số sao, hết nút Đánh giá', (tester) async {
    Map<String, dynamic>? saved;
    fakeBackend((request) {
      if (request == 'GET /incidents/i1') return incident('CLOSED', 'RESCUED');
      if (request == 'POST /incidents/i1/review') return saved = review(4, 'Đến nhanh');
      return saved;
    });
    await tester.pumpWidget(const MaterialApp(home: IncidentScreen(incidentId: 'i1')));
    await tester.pumpAndSettle();
    await tester.tap(reviewButton);
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('4 sao'));
    await tester.enterText(find.byType(TextField), ' Đến nhanh ');
    await tester.tap(find.text('Gửi đánh giá'));
    await tester.pumpAndSettle();

    expect(sentBody, {'rating': 4, 'comment': 'Đến nhanh'}); // không gửi responderId, missionId
    expect(find.byType(ReviewScreen), findsNothing);
    expect(find.text('★★★★☆'), findsOneWidget);
    expect(find.text('Đến nhanh'), findsOneWidget);
    expect(reviewButton, findsNothing);
  });

  testWidgets('F19: sự cố còn mở hoặc không phải cứu hộ → không hỏi #122, không có nút', (tester) async {
    for (final (status, result) in [('IN_PROGRESS', null), ('CLOSED', 'FAMILY_HANDLED'), ('CLOSED', 'EXTERNAL')]) {
      fakeBackend((_) => incident(status, result));
      await tester.pumpWidget(MaterialApp(home: IncidentScreen(key: UniqueKey(), incidentId: 'i1')));
      await tester.pumpAndSettle();
      expect(asked, ['GET /incidents/i1']);
      expect(reviewButton, findsNothing);
    }
    await tester.pumpWidget(const SizedBox()); // đóng màn để dừng đồng hồ 10 giây
  });

  testWidgets('F19: #122 lỗi → ẩn khối đánh giá, màn vẫn dùng được', (tester) async {
    fakeBackend((r) => r.endsWith('/review') ? ApiError('INTERNAL_ERROR', 'Hỏng', null) : incident('CLOSED', 'RESCUED'));
    await tester.pumpWidget(const MaterialApp(home: IncidentScreen(incidentId: 'i1')));
    await tester.pumpAndSettle();
    expect(asked, contains('GET /incidents/i1/review'));
    expect(reviewButton, findsNothing);
    expect(find.text('Diễn biến'), findsOneWidget);
  });

  testWidgets('F33: chưa chọn sao → báo lỗi, không gọi máy chủ', (tester) async {
    fakeBackend((_) => null);
    await tester.pumpWidget(const MaterialApp(home: ReviewScreen(incidentId: 'i1')));
    await tester.tap(find.text('Gửi đánh giá'));
    await tester.pump();
    expect(find.text('Vui lòng chọn số sao'), findsOneWidget);
    expect(asked, isEmpty);
  });

  testWidgets('F33: lỗi từng ô hiện dưới ô đó; lỗi khác → ở lại màn, gửi lại được', (tester) async {
    var error = ApiError('VALIDATION_ERROR', 'Dữ liệu không hợp lệ', [
      {'field': 'comment', 'message': 'Nhận xét tối đa 500 ký tự'},
    ]);
    fakeBackend((_) => error);
    await tester.pumpWidget(const MaterialApp(home: ReviewScreen(incidentId: 'i1')));
    await tester.tap(find.byTooltip('5 sao'));
    await tester.tap(find.text('Gửi đánh giá'));
    await tester.pumpAndSettle();
    expect(find.text('Nhận xét tối đa 500 ký tự'), findsOneWidget);

    error = ApiError('NETWORK', 'Không có kết nối mạng', null);
    await tester.tap(find.text('Gửi đánh giá'));
    await tester.pumpAndSettle();
    expect(find.text('Không có kết nối mạng'), findsOneWidget);
    expect(find.text('Gửi đánh giá'), findsOneWidget);
  });

  testWidgets('F33: đã đánh giá từ trước → báo và quay về F19', (tester) async {
    fakeBackend((_) => ApiError('REVIEW_EXISTS', 'Bạn đã đánh giá sự cố này', null));
    final nav = GlobalKey<NavigatorState>();
    await tester.pumpWidget(MaterialApp(navigatorKey: nav, home: const Scaffold(body: Text('F19'))));
    nav.currentState!.push(MaterialPageRoute(builder: (_) => const ReviewScreen(incidentId: 'i1')));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('5 sao'));
    await tester.tap(find.text('Gửi đánh giá'));
    await tester.pumpAndSettle();
    expect(find.byType(ReviewScreen), findsNothing);
    expect(find.text('Bạn đã đánh giá sự cố này'), findsOneWidget);
  });

  testWidgets('R03 → R05: điểm trung bình, số lượt, từng nhận xét; có push thì tải lại', (tester) async {
    var items = [review(5, 'Tận tình'), review(4, null)];
    fakeBackend(
      (r) => r.contains('/responder/reviews')
          ? {'items': items, 'total': items.length, 'average': 4.5}
          : {'items': <dynamic>[], 'total': 0},
    );
    await tester.pumpWidget(const MaterialApp(home: HistoryScreen()));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Đánh giá'));
    await tester.pumpAndSettle();
    expect(find.text('4.5 / 5'), findsOneWidget);
    expect(find.text('Điểm trung bình của 2 lượt đánh giá'), findsOneWidget);
    for (final text in ['★★★★★', '★★★★☆', 'Tận tình']) {
      expect(find.text(text), findsOneWidget);
    }

    items = [review(3, 'Hơi chậm'), ...items];
    pushEvents.add({'type': 'REVIEW_RECEIVED', 'id': 'r3'});
    await tester.pumpAndSettle();
    expect(find.text('Hơi chậm'), findsOneWidget);
  });

  testWidgets('Chạm thông báo REVIEW_RECEIVED → mở R05; trống → "Chưa có đánh giá nào"', (tester) async {
    fakeBackend((_) => {'items': <dynamic>[], 'total': 0, 'average': null});
    await tester.pumpWidget(MaterialApp(navigatorKey: navigatorKey, home: const Text('R01')));
    openFromPush({'type': 'REVIEW_RECEIVED', 'id': 'r1'});
    await tester.pumpAndSettle();
    expect(find.byType(MyReviewsScreen), findsOneWidget);
    expect(find.text('Chưa có đánh giá nào'), findsOneWidget);
  });

  testWidgets('R05: tải lỗi → khung lỗi, "Thử lại" thì tải được', (tester) async {
    var broken = true;
    fakeBackend((_) => broken ? ApiError('INTERNAL_ERROR', 'Máy chủ gặp lỗi', null) : {'items': <dynamic>[], 'total': 0, 'average': null});
    await tester.pumpWidget(const MaterialApp(home: MyReviewsScreen()));
    await tester.pumpAndSettle();
    expect(find.text('Máy chủ gặp lỗi'), findsOneWidget);
    broken = false;
    await tester.tap(find.text('Thử lại'));
    await tester.pumpAndSettle();
    expect(find.text('Chưa có đánh giá nào'), findsOneWidget);
  });
}
