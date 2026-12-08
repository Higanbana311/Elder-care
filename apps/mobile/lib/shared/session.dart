// Phiên trên máy, lưu trong bộ nhớ an toàn (flutter_secure_storage):
//   - token: đăng nhập của người thân / NV hiện trường; `me` chỉ giữ trong RAM
//   - deviceKey: khóa thiết bị khi máy này đã gắn làm máy NCT (FR-12)
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class Session {
  final _store = const FlutterSecureStorage();
  String? token;
  Map<String, dynamic>? me;
  String? deviceKey;

  Future<void> load() async {
    token = await _store.read(key: 'token');
    deviceKey = await _store.read(key: 'deviceKey');
  }

  Future<void> save(String newToken, [Map<String, dynamic>? newMe]) async {
    token = newToken;
    if (newMe != null) me = newMe;
    await _store.write(key: 'token', value: newToken);
  }

  Future<void> clear() async {
    token = null;
    me = null;
    await _store.delete(key: 'token');
  }

  Future<void> saveDeviceKey(String key) async {
    deviceKey = key;
    await _store.write(key: 'deviceKey', value: key);
  }

  Future<void> clearDeviceKey() async {
    deviceKey = null;
    await _store.delete(key: 'deviceKey');
  }
}

final session = Session();
