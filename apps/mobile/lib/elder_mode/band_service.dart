// Kết nối vòng tay trên máy NCT (FR-14, FR-31, FR-32, FR-33, FR-34) — LLD §2.7, GATT §2.8.
// LUỒNG:
// Bước 1: E03 nhận wearableCode từ GET /device/me → setCode(code)
// Bước 2: quét BLE tên = mã vòng (vd "EC-0001"), nối, đọc đặc tính wearableCode để chắc đúng vòng
// Bước 3: bật notify nhịp tim / đang đeo / SpO2 / nút SOS / ngã; đọc pin lúc nối và mỗi 5 phút
// Bước 4: mỗi CFG-04 (1 giây) thêm 1 bản ghi vào đệm (≤ 3600) và gửi tối đa 300 bản cũ nhất POST /device/heart-rate (#46);
//         gửi được thì xóa phần đã gửi (mất mạng lâu → mỗi giây gửi bù 300 bản tới khi hết)
// Bước 5: vòng báo SOS / ngã → triggerSos('SOS' | 'FALL') (gửi luôn, kể cả khi tắt màn hình) → đưa app lên + mở E04
// Mất kết nối → quét lại sau 5 giây. Một dịch vụ nền (thông báo cố định) giữ app sống khi tắt màn hình.
// shortcut: BLE chạy trong isolate chính, dịch vụ nền chỉ giữ tiến trình; người dùng vuốt tắt app thì ngắt — chuyển BLE vào
//           TaskHandler nếu cần chạy cả khi app bị tắt hẳn.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';
import 'package:flutter_foreground_task/flutter_foreground_task.dart';
import 'package:geolocator/geolocator.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import 'e04_help_screen.dart';
import 'sos.dart';

final _hrChar = Guid('2a37'); // Heart Rate Measurement
final _batteryChar = Guid('2a19'); // Battery Level
Guid _ec(int n) => Guid('4ec1000$n-1a2b-4c3d-9e8f-0c1d2e3f4a5b');
final _codeChar = _ec(2);
final _wornChar = _ec(3);
final _spo2Char = _ec(4);
final _sosChar = _ec(5);
final _fallChar = _ec(6);

const _sampleEvery = Duration(seconds: 1); // CFG-04: vòng cũng tính nhịp tim mỗi 1 giây, gửi nhanh hơn không có số mới
const _maxBuffer = 3600; // 1 giờ gửi bù
const _maxBatch = 300; // ~30 KB mỗi lần gửi: dưới giới hạn body 100 KB của backend và HR_MAX_READINGS

// Dịch vụ nền không làm gì: chỉ để Android không dừng app khi tắt màn hình
@pragma('vm:entry-point')
void _startCallback() => FlutterForegroundTask.setTaskHandler(_KeepAlive());

class _KeepAlive extends TaskHandler {
  @override
  Future<void> onStart(DateTime timestamp, TaskStarter starter) async {}

  @override
  void onRepeatEvent(DateTime timestamp) {}

  @override
  Future<void> onDestroy(DateTime timestamp, bool isTimeout) async {}
}

class BandService {
  BandService._();
  static final instance = BandService._();

  String? code; // mã vòng đang theo dõi
  // Dòng 3 của E03: off (mất kết nối) · measuring · notWorn · lowBattery; null = NCT không có vòng
  final status = ValueNotifier<String?>(null);

  BluetoothDevice? _device;
  int? _bpm;
  DateTime? _bpmAt;
  int _spo2 = 0; // 0 = vòng chưa đo được
  bool _worn = false;
  int _battery = 100;

  void _updateStatus() {
    status.value = code == null
        ? null
        : _device == null
        ? 'off'
        : _battery < 20 // CFG-06
        ? 'lowBattery'
        : _worn
        ? 'measuring'
        : 'notWorn';
  }
  final _buffer = <Map<String, dynamic>>[];
  bool _sending = false;
  bool _paused = false; // PLAN_REQUIRED / WEARABLE_NOT_AVAILABLE → ngừng gửi tới lần GET /device/me kế
  bool _connecting = false;
  Timer? _tick;
  Timer? _batteryTimer;

  // Gọi mỗi lần E03 nhận GET /device/me (mở màn, mỗi 60 giây)
  Future<void> setCode(String? newCode) async {
    _paused = false;
    if (newCode == code) {
      if (code != null && _device == null) _connect();
      return;
    }
    await stop();
    code = newCode;
    _updateStatus();
    if (code == null) return;
    _tick = Timer.periodic(_sampleEvery, (_) => _sample());
    _connect();
  }

  Future<void> stop() async {
    _tick?.cancel();
    _batteryTimer?.cancel();
    _tick = _batteryTimer = null;
    code = null;
    _buffer.clear();
    await _device?.disconnect();
    _device = null;
    _updateStatus();
    if (await FlutterForegroundTask.isRunningService) await FlutterForegroundTask.stopService();
  }

  // Quét tên = mã vòng tới khi thấy (mỗi lượt 30 giây, nghỉ 10 giây). Bluetooth tắt → chờ bật.
  Future<void> _connect() async {
    if (_connecting || code == null) return;
    _connecting = true;
    final target = code!;
    try {
      while (code == target && _device == null) {
        await FlutterBluePlus.adapterState.where((s) => s == BluetoothAdapterState.on).first;
        final found = Completer<BluetoothDevice?>();
        final sub = FlutterBluePlus.onScanResults.listen((results) {
          if (results.isNotEmpty && !found.isCompleted) found.complete(results.first.device);
        });
        await FlutterBluePlus.startScan(withNames: [target], timeout: const Duration(seconds: 30));
        final device = await found.future.timeout(const Duration(seconds: 31), onTimeout: () => null);
        await sub.cancel();
        await FlutterBluePlus.stopScan();
        if (device != null && code == target && await _setup(device, target)) return;
        await Future.delayed(const Duration(seconds: 10));
      }
    } catch (e) {
      debugPrint('Vòng tay: lỗi kết nối $e');
      Future.delayed(const Duration(seconds: 10), _connect);
    } finally {
      _connecting = false;
    }
  }

  // Nối + bật notify. Sai vòng (mã đọc được khác) → ngắt, quét tiếp.
  Future<bool> _setup(BluetoothDevice device, String target) async {
    // flutter_blue_plus 2.x bắt khai giấy phép: đồ án môn học (giáo dục) → nonprofit. Dùng thương mại phải mua bản commercial.
    await device.connect(license: License.nonprofit, timeout: const Duration(seconds: 15));
    final chars = {
      for (final s in await device.discoverServices())
        for (final c in s.characteristics) c.uuid: c,
    };
    final codeValue = chars[_codeChar] == null ? '' : String.fromCharCodes(await chars[_codeChar]!.read());
    if (codeValue != target) {
      await device.disconnect();
      return false;
    }

    void listen(Guid uuid, void Function(List<int> v) onValue) {
      final c = chars[uuid];
      if (c == null) return;
      device.cancelWhenDisconnected(c.onValueReceived.listen((v) {
        if (v.isNotEmpty) onValue(v);
      }));
      c.setNotifyValue(true);
    }

    // Nhịp tim chuẩn SIG: byte 0 cờ, bit 0 = 1 → giá trị 16 bit
    listen(_hrChar, (v) {
      _bpm = (v[0] & 1) == 0 ? v[1] : v[1] | (v[2] << 8);
      _bpmAt = DateTime.now();
    });
    listen(_wornChar, (v) {
      _worn = v[0] == 1;
      _updateStatus();
    });
    listen(_spo2Char, (v) => _spo2 = v[0]);
    listen(_sosChar, (v) => v[0] == 1 ? _alert('SOS') : null);
    listen(_fallChar, (v) => v[0] == 1 ? _alert('FALL') : null);
    if (chars[_wornChar] != null) _worn = (await chars[_wornChar]!.read()).firstOrNull == 1;

    Future<void> readBattery() async {
      final c = chars[_batteryChar];
      if (c != null && device.isConnected) _battery = (await c.read()).firstOrNull ?? _battery;
      _updateStatus();
    }

    await readBattery();
    _batteryTimer?.cancel();
    _batteryTimer = Timer.periodic(const Duration(minutes: 5), (_) => readBattery().catchError((_) {}));

    device.cancelWhenDisconnected(
      device.connectionState.listen((s) {
        if (s != BluetoothConnectionState.disconnected) return;
        _device = null;
        _updateStatus();
        _batteryTimer?.cancel();
        Future.delayed(const Duration(seconds: 5), _connect);
      }),
      delayed: true,
    );
    _device = device;
    _updateStatus();
    await _startForeground(); // quyền Bluetooth đã có (vừa nối xong) → Android 14 cho chạy loại connectedDevice
    return true;
  }

  // Mỗi CFG-04: thêm 1 bản ghi (đeo, pin luôn có) rồi gửi cả đệm, để người thân thấy "Chưa đeo" / "Đang đo" (F14).
  // bpm chỉ gửi khi đang đeo và vòng vừa đo trong 30 giây; còn lại gửi null, không bao giờ gửi lại số cũ.
  Future<void> _sample() async {
    if (_device == null) return;
    final fresh = _bpmAt != null && DateTime.now().difference(_bpmAt!) <= const Duration(seconds: 30);
    _buffer.add({
      'bpm': _worn && fresh ? _bpm : null,
      'spo2': _spo2 == 0 ? null : _spo2,
      'worn': _worn,
      'battery': _battery,
      'time': DateTime.now().toUtc().toIso8601String(),
    });
    if (_buffer.length > _maxBuffer) _buffer.removeRange(0, _buffer.length - _maxBuffer);
    if (_paused || _sending) return;

    _sending = true;
    final batch = _buffer.take(_maxBatch).toList();
    try {
      await callApi('POST', '/device/heart-rate', {'readings': batch});
      _buffer.removeRange(0, batch.length);
    } on ApiError catch (e) {
      if (e.code != 'NETWORK') {
        _buffer.clear(); // hết gói / vòng bị gỡ / dữ liệu quá cũ: bỏ đệm (LLD §2.7)
        if (e.code == 'PLAN_REQUIRED' || e.code == 'WEARABLE_NOT_AVAILABLE') _paused = true;
      }
    } finally {
      _sending = false;
    }
  }

  // Nút SOS trên vòng / vòng phát hiện ngã: gửi trước, rồi đưa app lên và mở E04 (nếu chưa mở)
  Future<void> _alert(String cause) async {
    if (!await triggerSos(cause)) return; // FALL khi không có Advanced → bỏ
    FlutterForegroundTask.launchApp();
    if (!HelpScreen.isOpen) navigatorKey.currentState?.push(MaterialPageRoute(builder: (_) => const HelpScreen()));
  }

  // Dịch vụ nền: thông báo cố định "ElderCare đang bảo vệ". Có quyền vị trí thì thêm loại location để lấy GPS lúc tắt màn hình.
  Future<void> _startForeground() async {
    if (await FlutterForegroundTask.isRunningService) return;
    FlutterForegroundTask.init(
      androidNotificationOptions: AndroidNotificationOptions(
        channelId: 'band_service',
        channelName: 'Kết nối vòng tay',
        channelDescription: 'Giữ kết nối vòng tay khi tắt màn hình',
        onlyAlertOnce: true,
      ),
      iosNotificationOptions: const IOSNotificationOptions(showNotification: false),
      foregroundTaskOptions: ForegroundTaskOptions(eventAction: ForegroundTaskEventAction.nothing(), allowWakeLock: true),
    );
    if (await FlutterForegroundTask.checkNotificationPermission() != NotificationPermission.granted) {
      await FlutterForegroundTask.requestNotificationPermission();
    }
    final location = await Geolocator.checkPermission();
    final hasLocation = location == LocationPermission.always || location == LocationPermission.whileInUse;
    final result = await FlutterForegroundTask.startService(
      serviceTypes: [ForegroundServiceTypes.connectedDevice, if (hasLocation) ForegroundServiceTypes.location],
      notificationTitle: 'ElderCare đang bảo vệ',
      notificationText: 'Đang kết nối vòng tay',
      callback: _startCallback,
    );
    if (result is ServiceRequestFailure) debugPrint('Không chạy được dịch vụ nền: ${result.error}');
  }
}
