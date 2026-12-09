// Chặn chụp / quay màn hình (FLAG_SECURE) ở màn có dữ liệu nhạy cảm — FSD §2: F08, F09, F12, F14, F19.
// Dùng: class _XState extends State<X> with SecureScreen { ... }
// Đếm số màn đang mở: F08 → F09 rồi quay lại F08 thì vẫn còn chặn. Phía Android: MainActivity.kt (kênh "eldercare/secure").
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';

const _channel = MethodChannel('eldercare/secure');
int _openCount = 0;

void _change(int delta) {
  final wasOn = _openCount > 0;
  _openCount += delta;
  if (wasOn != _openCount > 0) _channel.invokeMethod('set', _openCount > 0).catchError((_) => null); // test: không có Android
}

mixin SecureScreen<T extends StatefulWidget> on State<T> {
  @override
  void initState() {
    super.initState();
    _change(1);
  }

  @override
  void dispose() {
    _change(-1);
    super.dispose();
  }
}
