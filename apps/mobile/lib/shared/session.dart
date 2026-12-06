// Phiên đăng nhập: token lưu trong bộ nhớ an toàn (flutter_secure_storage), `me` chỉ giữ trong RAM.
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class Session {
  final _store = const FlutterSecureStorage();
  String? token;
  Map<String, dynamic>? me;

  Future<void> load() async => token = await _store.read(key: 'token');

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
}

final session = Session();
