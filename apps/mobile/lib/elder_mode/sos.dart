// Gửi SOS chạy độc lập với màn hình (FR-32, FR-34). Nút SOS ở E03 và vòng tay (sosButton / fallAlert) cùng gọi triggerSos().
// Tách khỏi E04 vì khi app chạy nền Flutter không dựng màn mới: nếu gửi trong initState của E04 thì SOS từ vòng tay
// lúc tắt màn hình sẽ chờ tới khi người dùng mở máy. E04 chỉ nghe sosState để hiện chữ / đọc giọng nói.
import 'package:flutter/foundation.dart';
import 'package:geolocator/geolocator.dart';

import '../shared/api_client.dart';

// null (không có SOS) · sending · sent · fallSent · noPlan · failed (server từ chối, không phải mất mạng)
final sosState = ValueNotifier<String?>(null);
Future<bool>? _running;

// Trả true khi nên mở E04. Đang gửi dở thì không gửi lần nữa (bấm SOS khi vòng vừa báo ngã).
// FALL mà NCT không có Advanced → PLAN_REQUIRED → bỏ, không mở E04 (QT-11).
Future<bool> triggerSos(String cause) => _running ??= _send(cause).whenComplete(() => _running = null);

// GPS chờ tối đa 10 giây; không có quyền / không lấy được → gửi không vị trí (FR-32)
Future<Map<String, dynamic>?> _location() async {
  try {
    final permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return null;
    final p = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 10)),
    );
    return {'lat': p.latitude, 'lng': p.longitude, 'accuracyM': p.accuracy, 'at': p.timestamp.toUtc().toIso8601String()};
  } catch (_) {
    return null;
  }
}

// LUỒNG: lấy GPS → POST /device/sos (#45) → mất mạng thì thử lại mỗi 10 giây cho tới khi gửi được
Future<bool> _send(String cause) async {
  sosState.value = 'sending';
  final location = await _location();
  while (true) {
    try {
      final data = await callApi('POST', '/device/sos', {'location': location, 'cause': cause});
      sosState.value = data['noPlan'] == true ? 'noPlan' : (cause == 'FALL' ? 'fallSent' : 'sent');
      return true;
    } on ApiError catch (e) {
      if (e.code == 'NETWORK') {
        await Future.delayed(const Duration(seconds: 10));
        continue;
      }
      if (e.code == 'PLAN_REQUIRED') {
        sosState.value = null;
        return false;
      }
      debugPrint('SOS bị từ chối: ${e.code}');
      sosState.value = 'failed';
      return true;
    }
  }
}
