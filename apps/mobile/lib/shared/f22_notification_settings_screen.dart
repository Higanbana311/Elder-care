// SCR-F22 — Cài đặt thông báo (Phần 1). API #112 GET /me/notification-settings · #113 PUT /me/notification-settings
//
// Mở từ: F03 (Tài khoản) → mục "Tiện ích" → "Cài đặt thông báo". Dùng cho người thân và nhân viên hiện trường.
//
// Luồng chính:
//   Bước 1: Mở màn → tải các nhóm thông báo của vai trò mình (#112), mỗi nhóm một công tắc bật / tắt.
//   Bước 2: Lỗi → khung lỗi + nút "Thử lại". Vai trò không có nhóm nào → câu "Chưa có nhóm thông báo nào tắt được".
//   Bước 3: Gạt công tắc → gửi danh sách các nhóm đang TẮT (#113) → backend lưu vào users.mutedNotifications → hiện lại theo
//           kết quả backend trả. Lưu lỗi → toast, công tắc trở lại như cũ.
//   Tắt một nhóm chỉ ngừng thông báo đẩy (push); thông báo vẫn lưu và vẫn xem được ở F20.
//   Sự cố, SOS, nhiệm vụ cứu hộ không nằm trong nhóm nào nên luôn được báo — màn ghi rõ điều này.
import 'package:flutter/material.dart';

import 'api_client.dart';
import 'error_view.dart';
import 'theme.dart';

class NotificationSettingsScreen extends StatefulWidget {
  const NotificationSettingsScreen({super.key});

  @override
  State<NotificationSettingsScreen> createState() => _NotificationSettingsScreenState();
}

class _NotificationSettingsScreenState extends State<NotificationSettingsScreen> {
  // ---------- Trạng thái của màn hình ----------
  List<dynamic>? groups; // [{ key, label, enabled }]. null = chưa tải xong
  ApiError? error; // lỗi khi tải. null = không có lỗi
  bool saving = false; // đang lưu → khóa các công tắc

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  // Bước 1: tải các nhóm (#112). Chạy khi mở màn, "Thử lại", kéo xuống.
  Future<void> load() async {
    try {
      final data = await callApi('GET', '/me/notification-settings');
      if (mounted) {
        setState(() {
          groups = data['groups'];
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      if (mounted) setState(() => error = apiError);
    }
  }

  // Bước 3: gạt công tắc của nhóm key → gửi các nhóm đang tắt (#113)
  Future<void> toggle(String key, bool enabled) async {
    final muted = [
      for (final g in groups!)
        if (g['key'] == key ? !enabled : g['enabled'] != true) g['key'],
    ];
    setState(() => saving = true);
    try {
      final data = await callApi('PUT', '/me/notification-settings', {'muted': muted});
      if (mounted) {
        setState(() => groups = data['groups']);
        showToast(context, enabled ? 'Đã bật thông báo' : 'Đã tắt thông báo', success: true);
      }
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message); // groups giữ nguyên → công tắc về như cũ
    }
    if (mounted) setState(() => saving = false);
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final groups = this.groups;
    return Scaffold(
      appBar: AppBar(title: const Text('Cài đặt thông báo')),
      body: groups == null
          ? Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load))
          : RefreshIndicator(
              onRefresh: load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  const Text(
                    'Tắt một nhóm chỉ ngừng thông báo đẩy trên điện thoại. Bạn vẫn xem được đầy đủ ở mục Thông báo.',
                    style: TextStyle(color: textMuted),
                  ),
                  const SizedBox(height: 12),
                  if (groups.isEmpty)
                    const Card(
                      margin: EdgeInsets.zero,
                      child: Padding(
                        padding: EdgeInsets.all(16),
                        child: Text('Chưa có nhóm thông báo nào tắt được.'),
                      ),
                    )
                  else
                    Card(
                      margin: EdgeInsets.zero,
                      child: Column(
                        children: [
                          for (final g in groups)
                            SwitchListTile(
                              title: Text(g['label']),
                              value: g['enabled'] == true,
                              onChanged: saving ? null : (value) => toggle(g['key'], value),
                            ),
                        ],
                      ),
                    ),
                  const SizedBox(height: 16),
                  // Ghi rõ các loại không tắt được (hợp đồng Phần 1)
                  const Card(
                    margin: EdgeInsets.zero,
                    child: ListTile(
                      leading: Icon(Icons.notifications_active, color: danger),
                      title: Text('Sự cố, SOS, nhiệm vụ cứu hộ'),
                      subtitle: Text('Luôn được báo, không tắt được để bạn không bỏ lỡ tình huống khẩn cấp.'),
                    ),
                  ),
                ],
              ),
            ),
    );
  }
}
