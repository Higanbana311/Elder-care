// SCR-F23 — Lịch sử đăng nhập (Phần 1). API #114 GET /me/login-history?page=&size=
//
// Mở từ: F03 (Tài khoản) → mục "Tiện ích" → "Lịch sử đăng nhập". Dùng cho người thân và nhân viên hiện trường.
//
// Luồng chính:
//   Bước 1: Mở màn → tải trang 1 (20 lần đăng nhập gần nhất, mới nhất trước).
//   Bước 2: Lỗi → khung lỗi + nút "Thử lại". Chưa có lần nào → câu "Chưa có lịch sử đăng nhập".
//   Bước 3: Mỗi dòng: thành công (xanh) / không thành công (đỏ), app hay Web CMS, thời gian, địa chỉ IP.
//           Còn nữa → nút "Xem thêm" tải trang tiếp theo. Kéo xuống để tải lại từ đầu.
//   Thấy lần "không thành công" lạ → nên đổi mật khẩu ở F03.
//   Lịch sử tự xóa sau 90 ngày (backend LOGIN_HISTORY_DAYS).
import 'package:flutter/material.dart';

import 'api_client.dart';
import 'error_view.dart';
import 'push.dart';
import 'theme.dart';

class LoginHistoryScreen extends StatefulWidget {
  const LoginHistoryScreen({super.key});

  @override
  State<LoginHistoryScreen> createState() => _LoginHistoryScreenState();
}

// "with RefreshOnPush": có push mới thì tự gọi load() (khuôn chung của các danh sách)
class _LoginHistoryScreenState extends State<LoginHistoryScreen> with RefreshOnPush {
  static const pageSize = 20;

  // ---------- Trạng thái của màn hình ----------
  List<dynamic>? items; // các lần đăng nhập đã tải. null = chưa tải xong
  int total = 0; // tổng số dòng backend có
  int page = 1; // trang đã tải tới
  ApiError? error; // lỗi khi tải trang 1
  bool loadingMore = false; // đang tải trang tiếp theo

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  // Bước 1: tải lại từ trang 1. Chạy khi mở màn, "Thử lại", kéo xuống, có push.
  @override
  Future<void> load() async {
    try {
      final data = await callApi('GET', '/me/login-history?page=1&size=$pageSize');
      if (mounted) {
        setState(() {
          items = data['items'];
          total = data['total'];
          page = 1;
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      if (mounted) setState(() => error = apiError);
    }
  }

  // Bước 3: nút "Xem thêm" → tải trang tiếp theo, nối vào cuối danh sách
  Future<void> loadMore() async {
    setState(() => loadingMore = true);
    try {
      final data = await callApi('GET', '/me/login-history?page=${page + 1}&size=$pageSize');
      if (mounted) {
        setState(() {
          items = [...items!, ...data['items']];
          total = data['total'];
          page += 1;
        });
      }
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message);
    }
    if (mounted) setState(() => loadingMore = false);
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final items = this.items;
    return Scaffold(
      appBar: AppBar(title: const Text('Lịch sử đăng nhập')),
      body: items == null
          ? Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load))
          : RefreshIndicator(
              onRefresh: load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  const Text(
                    'Các lần đăng nhập vào tài khoản của bạn trong 90 ngày gần nhất. Thấy lần lạ thì nên đổi mật khẩu.',
                    style: TextStyle(color: textMuted),
                  ),
                  const SizedBox(height: 12),
                  if (items.isEmpty)
                    const Padding(
                      padding: EdgeInsets.only(top: 48),
                      child: Center(child: Text('Chưa có lịch sử đăng nhập', style: TextStyle(color: textMuted))),
                    ),
                  for (final item in items) historyTile(item),
                  if (items.length < total)
                    Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: TextButton(
                        onPressed: loadingMore ? null : loadMore,
                        child: Text(loadingMore ? 'Đang tải…' : 'Xem thêm'),
                      ),
                    ),
                ],
              ),
            ),
    );
  }

  // Một lần đăng nhập: biểu tượng xanh / đỏ, kết quả, kênh, thời gian, IP
  Widget historyTile(Map<String, dynamic> item) {
    final ok = item['success'] == true;
    final channel = item['channel'] == 'CMS' ? 'Web CMS' : 'Ứng dụng';
    final ip = item['ip'] == null ? '' : ' · IP ${item['ip']}';
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      child: ListTile(
        leading: Icon(ok ? Icons.check_circle : Icons.error, color: ok ? const Color(0xFF1B7F3B) : danger),
        title: Text(ok ? 'Đăng nhập thành công' : 'Đăng nhập không thành công'),
        subtitle: Text('${formatDateTime(item['createdAt'])} · $channel$ip', style: const TextStyle(color: textMuted)),
      ),
    );
  }
}
