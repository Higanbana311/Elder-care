// Gọi backend. Mọi màn hình dùng hàm callApi() ở file này.
// Backend trả { "data": ... } khi thành công, { "error": { code, message, details } } khi lỗi (api-spec §1.3).
import 'package:dio/dio.dart';

import 'session.dart';

// Emulator Android: 10.0.2.2 chính là localhost của máy tính.
// Chạy trên máy thật: flutter run --dart-define=API_URL=http://<IP máy tính>:3000/api/v1
const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:3000/api/v1');

final dio = Dio(
  BaseOptions(
    baseUrl: apiUrl,
    connectTimeout: const Duration(seconds: 10),
    receiveTimeout: const Duration(seconds: 15),
  ),
);

// Lỗi trả về từ backend
class ApiError implements Exception {
  ApiError(this.code, this.message, this.details);

  final String code; // vd: AUTH_INVALID
  final String message; // câu hiển thị cho người dùng
  final dynamic details; // VALIDATION_ERROR: [{ field, message }]

  // Lấy câu lỗi của một ô nhập, vd fieldError('phone')
  String? fieldError(String field) {
    if (details is! List) return null;
    for (final item in details) {
      if (item['field'] == field) return item['message'];
    }
    return null;
  }

  @override
  String toString() => message;
}

// Phiên bị thu hồi / hết hạn khi đang dùng (FSD §2.2: AUTH_TOKEN_INVALID → toast, xóa phiên, về F01). main.dart gán hàm này.
void Function(String message)? onSessionExpired;

// method: 'GET', 'POST', 'PUT'... Trả về phần "data" (null nếu không có).
// timeout: chờ lâu hơn mặc định, dùng khi gửi tệp mà backend tải xong mới trả lời.
Future<dynamic> callApi(String method, String path, [Object? body, Duration? timeout]) async {
  final headers = <String, String>{};
  if (session.token != null) {
    headers['Authorization'] = 'Bearer ${session.token}';
  }
  // Máy NCT xác thực bằng khóa thiết bị (api-spec §1.2, chỉ /device/*)
  if (session.deviceKey != null && path.startsWith('/device/')) {
    headers['X-Device-Key'] = session.deviceKey!;
  }

  try {
    final res = await dio.request(
      path,
      data: body,
      options: Options(method: method, headers: headers, sendTimeout: timeout, receiveTimeout: timeout),
    );
    if (res.data is Map) return res.data['data'];
    return null;
  } on DioException catch (e) {
    final body = e.response?.data;
    if (body is Map && body['error'] is Map) {
      final err = body['error'];
      if (err['code'] == 'AUTH_TOKEN_INVALID') onSessionExpired?.call(err['message']);
      throw ApiError(err['code'], err['message'], err['details']);
    }
    // Không có phản hồi từ server → mất mạng hoặc server tắt
    throw ApiError('NETWORK', 'Không có kết nối mạng. Vui lòng thử lại.', null);
  }
}
