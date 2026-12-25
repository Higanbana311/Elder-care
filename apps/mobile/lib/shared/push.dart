// Push FCM (FR-55, FSD §2.5). Bật khi build kèm 4 giá trị của Firebase project (Project settings → app Android):
//   flutter run --dart-define=FIREBASE_API_KEY=… --dart-define=FIREBASE_APP_ID=… \
//               --dart-define=FIREBASE_SENDER_ID=… --dart-define=FIREBASE_PROJECT_ID=…
// Không có các giá trị này → app vẫn chạy, chỉ không nhận push (màn tự hỏi lại server định kỳ).
// Tin push chỉ có data {type, id}; app gọi API để lấy chi tiết (QT-15).
import 'dart:async';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../elder_mode/e04_help_screen.dart';
import '../elder_mode/e05_medications_today_screen.dart';
import '../family_mode/f06_elder_screen.dart';
import '../family_mode/f10_cameras_screen.dart';
import '../family_mode/f19_incident_screen.dart';
import '../family_mode/f26_medication_logs_screen.dart';
import '../family_mode/f32_support_ticket_screen.dart';
import '../responder_mode/r02_mission_screen.dart';
import '../responder_mode/r04_wearable_check_screen.dart';
import '../responder_mode/r05_my_reviews_screen.dart';
import 'api_client.dart';
import 'error_view.dart';
import 'session.dart';

const _apiKey = String.fromEnvironment('FIREBASE_API_KEY');
const _appId = String.fromEnvironment('FIREBASE_APP_ID');
const _senderId = String.fromEnvironment('FIREBASE_SENDER_ID');
const _projectId = String.fromEnvironment('FIREBASE_PROJECT_ID');
bool get pushEnabled => _apiKey.isNotEmpty;

// Gắn vào MaterialApp để mở màn khi chạm thông báo (không cần BuildContext)
final navigatorKey = GlobalKey<NavigatorState>();

// Màn đang mở nghe luồng này để làm mới khi có push lúc app đang mở (onMessage)
final pushEvents = StreamController<Map<String, dynamic>>.broadcast();

// Màn đang mở tự tải lại khi có push (FSD §2.5 "App đang mở … làm mới màn đang xem"). Dùng: with RefreshOnPush, màn có load().
mixin RefreshOnPush<T extends StatefulWidget> on State<T> {
  StreamSubscription? _pushSub;

  Future<void> load();

  @override
  void initState() {
    super.initState();
    _pushSub = pushEvents.stream.listen((_) => load());
  }

  @override
  void dispose() {
    _pushSub?.cancel();
    super.dispose();
  }
}

// Gọi 1 lần trong main()
Future<void> initPush() async {
  if (!pushEnabled) return;
  await Firebase.initializeApp(
    options: const FirebaseOptions(apiKey: _apiKey, appId: _appId, messagingSenderId: _senderId, projectId: _projectId),
  );
  await FirebaseMessaging.instance.requestPermission(); // Android 13+ hỏi quyền hiện thông báo
  FirebaseMessaging.onMessage.listen((m) {
    pushEvents.add(m.data);
    if (_alarmTypes.contains(m.data['type'])) showSosAlarm(m.data, m.notification?.body);
  });
  FirebaseMessaging.onMessageOpenedApp.listen((m) => openFromPush(m.data));
  // getToken / onTokenRefresh bị đánh dấu cũ ở firebase_messaging 17 nhưng vẫn chạy; API mới (register / onRegistered) trả
  // Firebase Installation ID — chưa chắc firebase-admin 13 ở backend gửi được tới ID đó, nên giữ registration token.
  // ignore: deprecated_member_use
  FirebaseMessaging.instance.onTokenRefresh.listen((_) => registerPushToken());
  final first = await FirebaseMessaging.instance.getInitialMessage(); // app đang tắt, mở bằng cách chạm thông báo
  if (first != null) Future.delayed(const Duration(seconds: 2), () => openFromPush(first.data));
}

// App đang mở mà nhận SOS → kêu chuông báo thức + rung + hộp đỏ che màn tới khi bấm "Xem ngay".
// App tắt / chạy nền thì Android tự hiện thông báo kênh "sos" (chuông + rung, MainActivity.kt).
const _alarmTypes = {'SOS_NO_PLAN', 'INCIDENT_NEW'};
const _alarm = MethodChannel('eldercare/alarm');
bool _alarmShowing = false;

Future<void> showSosAlarm(Map<String, dynamic> data, String? body) async {
  final context = navigatorKey.currentContext;
  if (context == null || _alarmShowing) return;
  _alarmShowing = true;
  _alarm.invokeMethod('start');
  await showDialog(
    context: context,
    barrierDismissible: false,
    builder: (ctx) => AlertDialog(
      backgroundColor: Colors.red.shade700,
      icon: const Icon(Icons.warning_amber_rounded, color: Colors.white, size: 72),
      title: const Text('SOS KHẨN CẤP', style: TextStyle(color: Colors.white, fontSize: 28, fontWeight: FontWeight.bold)),
      content: Text(
        body ?? 'Có sự cố khẩn cấp. Mở để xem ngay.',
        textAlign: TextAlign.center,
        style: const TextStyle(color: Colors.white, fontSize: 18),
      ),
      actions: [
        SizedBox(
          width: double.infinity,
          child: FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.white, foregroundColor: Colors.red.shade700),
            onPressed: () => Navigator.pop(ctx),
            child: const Text('Xem ngay', style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          ),
        ),
      ],
    ),
  );
  await _alarm.invokeMethod('stop');
  _alarmShowing = false;
  openFromPush(data);
}

// Token của máy này — gửi kèm khi đăng xuất (#5) để server gỡ, máy thôi nhận push của tài khoản cũ
Future<String?> pushToken() async {
  if (!pushEnabled) return null;
  try {
    // ignore: deprecated_member_use
    return await FirebaseMessaging.instance.getToken();
  } catch (_) {
    return null;
  }
}

// Gửi push token lên server: máy NCT → #44, người thân / NV hiện trường → #9. Gọi sau khi đăng nhập / gắn máy.
Future<void> registerPushToken() async {
  if (!pushEnabled) return;
  try {
    // ignore: deprecated_member_use
    final token = await FirebaseMessaging.instance.getToken();
    if (token == null) return;
    final path = session.deviceKey != null ? '/device/push-token' : '/me/push-token';
    await callApi('PUT', path, {'fcmToken': token});
  } catch (e) {
    debugPrint('Không gửi được push token: $e'); // lần mở app sau gửi lại
  }
}

// Chạm thông báo (hoặc một dòng ở F20) → mở màn theo FSD §2.5
void openFromPush(Map<String, dynamic> data) {
  final nav = navigatorKey.currentState;
  final id = data['id'] as String?;
  if (nav == null || id == null) return;
  final type = data['type'];

  if (session.deviceKey != null) {
    // Máy NCT: điều người → E04; sự cố đóng → E04 tự về E03 khi hỏi lại server
    if (type == 'INCIDENT_DISPATCHED' && !HelpScreen.isOpen) nav.push(MaterialPageRoute(builder: (_) => const HelpScreen()));
    // Đến giờ uống thuốc → E05
    if (type == 'MEDICATION_DUE' && !MedicationsTodayScreen.isOpen) nav.push(MaterialPageRoute(builder: (_) => const MedicationsTodayScreen()));
    return;
  }
  switch (type) {
    case 'MISSION_ASSIGNED':
      nav.push(MaterialPageRoute(builder: (_) => MissionScreen(missionId: id)));
    case 'WEARABLE_CHECK_ASSIGNED':
      nav.push(MaterialPageRoute(builder: (_) => WearableCheckScreen(reportId: id))); // id = lần báo
    case 'SOS_NO_PLAN' || 'DEVICE_OFFLINE' || 'WEARABLE_LOW_BATTERY' || 'WEARABLE_CHECK_DONE':
      nav.push(MaterialPageRoute(builder: (_) => ElderScreen(elderId: id)));
    case 'CAMERA_APPROVED' || 'CAMERA_REJECTED':
      nav.push(MaterialPageRoute(builder: (_) => CamerasScreen(elderId: id))); // id = elderId → F10 (thấy lý do từ chối)
    case 'MEDICATION_MISSED':
      nav.push(MaterialPageRoute(builder: (_) => MedicationLogsScreen(elderId: id))); // id = elderId → F26
    case 'SUBSCRIPTION_ACTIVE':
      openPackages(nav, id); // id = elderId → F15
    case 'INCIDENT_NEW' || 'INCIDENT_DISPATCHED' || 'INCIDENT_CLOSED':
      nav.push(MaterialPageRoute(builder: (_) => IncidentScreen(incidentId: id)));
    case 'SUPPORT_REPLIED' || 'SUPPORT_CLOSED':
      nav.push(MaterialPageRoute(builder: (_) => SupportTicketScreen(ticketId: id))); // id = ticketId → F32
    case 'REVIEW_RECEIVED':
      nav.push(MaterialPageRoute(builder: (_) => const MyReviewsScreen())); // R05 tự tải mọi đánh giá của mình
    case 'MISSION_CANCELLED' || 'WEARABLE_CHECK_CANCELLED':
      nav.popUntil((route) => route.isFirst); // về R01 (màn chính của NV hiện trường), R01 tự tải lại
  }
}
