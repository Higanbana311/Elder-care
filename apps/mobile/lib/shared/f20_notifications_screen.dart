// SCR-F20 — Thông báo (FR-55). API #40 GET /notifications · #41 PUT /notifications/:id/read
// Mới nhất trước, chia nhóm Hôm nay / Hôm qua / ngày; mỗi thông báo có biểu tượng màu theo loại, chưa đọc in đậm + nền nhạt + chấm.
// Chạm → đánh dấu đã đọc + mở màn liên quan (FSD §2.5). Người thân và NV hiện trường dùng chung.
import 'dart:async';

import 'package:flutter/material.dart';

import 'api_client.dart';
import 'push.dart';
import 'theme.dart';

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  List<dynamic>? items;
  int unreadTotal = 0; // số chưa đọc thật trên máy chủ (danh sách chỉ tải 50 cái mới nhất)
  String? error;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    load();
    sub = pushEvents.stream.listen((_) => load()); // có push lúc đang mở màn → tải lại
  }

  @override
  void dispose() {
    sub?.cancel();
    super.dispose();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/notifications?size=50');
      if (mounted) {
        setState(() {
          items = data['items'];
          unreadTotal = data['unreadCount'];
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> open(Map<String, dynamic> n) async {
    if (n['readAt'] == null) {
      callApi('PUT', '/notifications/${n['id']}/read').ignore();
      setState(() {
        n['readAt'] = DateTime.now().toIso8601String();
        if (unreadTotal > 0) unreadTotal--;
      });
    }
    openFromPush({'type': n['type'], 'id': n['refId']});
  }

  Future<void> readAll() async {
    try {
      await callApi('PUT', '/notifications/all/read');
      load();
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message);
    }
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final list = items;
    final unreadCount = unreadTotal;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Thông báo'),
        actions: [
          if (unreadCount > 0) TextButton.icon(onPressed: readAll, icon: const Icon(Icons.done_all, size: 18), label: const Text('Đọc hết')),
        ],
      ),
      body: list == null
          ? Center(child: error == null ? const CircularProgressIndicator() : errorMessage())
          : RefreshIndicator(onRefresh: load, child: list.isEmpty ? emptyMessage() : notificationList(list, unreadCount)),
    );
  }

  Widget errorMessage() => Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.cloud_off, size: 48, color: textMuted),
          const SizedBox(height: 12),
          Text(error!),
          FilledButton.tonal(onPressed: load, child: const Text('Thử lại')),
        ],
      );

  // ListView để vẫn kéo xuống tải lại được khi trống
  Widget emptyMessage() => ListView(
        padding: const EdgeInsets.all(40),
        children: [
          const SizedBox(height: 40),
          CircleAvatar(radius: 44, backgroundColor: primary.withValues(alpha: 0.1), child: const Icon(Icons.notifications_none, size: 48, color: primary)),
          const SizedBox(height: 16),
          const Text('Chưa có thông báo nào', textAlign: TextAlign.center, style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          const Text('Khi có sự cố hoặc thiết bị cần chú ý, thông báo sẽ hiện ở đây.',
              textAlign: TextAlign.center, style: TextStyle(color: textMuted)),
        ],
      );

  // Danh sách chia theo ngày: Hôm nay / Hôm qua / dd/MM/yyyy (máy chủ đã xếp mới nhất trước)
  Widget notificationList(List list, int unreadCount) {
    final children = <Widget>[
      if (unreadCount > 0)
        Padding(
          padding: const EdgeInsets.fromLTRB(4, 0, 4, 4),
          child: Text('Bạn có $unreadCount thông báo chưa đọc', style: const TextStyle(color: primary, fontWeight: FontWeight.w600)),
        ),
    ];
    String? lastDay;
    for (final n in list) {
      final day = dayLabel(n['createdAt']);
      if (day != lastDay) {
        children.add(Padding(
          padding: const EdgeInsets.fromLTRB(4, 16, 4, 8),
          child: Text(day, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: textMuted)),
        ));
        lastDay = day;
      }
      children.add(notificationCard(n));
    }
    return ListView(padding: const EdgeInsets.fromLTRB(16, 8, 16, 24), children: children);
  }

  // "Hôm nay", "Hôm qua" hoặc ngày
  String dayLabel(String iso) {
    final t = DateTime.parse(iso).toLocal();
    final today = DateUtils.dateOnly(DateTime.now());
    final d = DateUtils.dateOnly(t);
    if (d == today) return 'Hôm nay';
    if (d == today.subtract(const Duration(days: 1))) return 'Hôm qua';
    return formatDate(iso);
  }

  // Một thông báo: biểu tượng tròn màu theo loại, nội dung (đậm khi chưa đọc), giờ, chấm xanh khi chưa đọc
  Widget notificationCard(Map<String, dynamic> n) {
    final unread = n['readAt'] == null;
    final (IconData icon, Color color) = _typeStyle[n['type']] ?? (Icons.notifications_outlined, primary);
    final t = DateTime.parse(n['createdAt']).toLocal();
    final time = '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
    return Card(
      margin: const EdgeInsets.only(bottom: 8),
      elevation: 0,
      color: unread ? const Color(0xFFDDEFF1) : const Color(0xFFF1F4F5), // chưa đọc: xanh nhạt · đã đọc: xám rất nhạt
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () => open(n),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            CircleAvatar(radius: 20, backgroundColor: color.withValues(alpha: 0.14), child: Icon(icon, color: color, size: 22)),
            const SizedBox(width: 12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(n['content'], style: TextStyle(fontSize: 16, fontWeight: unread ? FontWeight.bold : FontWeight.normal)),
                const SizedBox(height: 4),
                Text('$time · ${timeAgo(n['createdAt'])}', style: const TextStyle(color: textMuted, fontSize: 13)),
              ]),
            ),
            if (unread) const Padding(padding: EdgeInsets.only(left: 8, top: 6), child: Icon(Icons.circle, size: 10, color: primary)),
          ]),
        ),
      ),
    );
  }
}

// Biểu tượng + màu theo loại thông báo (NOTIFICATION_TYPES ở backend)
const _typeStyle = {
  'INCIDENT_NEW': (Icons.warning_amber_rounded, danger),
  'SOS_NO_PLAN': (Icons.sos, danger),
  'INCIDENT_DISPATCHED': (Icons.directions_run, Color(0xFF1F5AE0)),
  'INCIDENT_CLOSED': (Icons.check_circle_outline, Color(0xFF2E9E5B)),
  'MISSION_ASSIGNED': (Icons.assignment_outlined, Color(0xFF1F5AE0)),
  'MISSION_CANCELLED': (Icons.cancel_outlined, textMuted),
  'SUBSCRIPTION_ACTIVE': (Icons.workspace_premium_outlined, Color(0xFF7B4FD0)),
  'DEVICE_OFFLINE': (Icons.phonelink_erase, Color(0xFFB26A00)),
  'WEARABLE_LOW_BATTERY': (Icons.battery_alert, Color(0xFFB26A00)),
  'WEARABLE_CHECK_ASSIGNED': (Icons.watch_outlined, Color(0xFF1F5AE0)),
  'WEARABLE_CHECK_CANCELLED': (Icons.cancel_outlined, textMuted),
  'WEARABLE_CHECK_DONE': (Icons.watch_outlined, Color(0xFF2E9E5B)),
  'CAMERA_APPROVED': (Icons.videocam_outlined, Color(0xFF2E9E5B)),
  'CAMERA_REJECTED': (Icons.videocam_off_outlined, danger),
  'MEDICATION_MISSED': (Icons.medication_outlined, danger),
  'SUPPORT_REPLIED': (Icons.support_agent, Color(0xFF1F5AE0)),
  'SUPPORT_CLOSED': (Icons.support_agent, textMuted),
  'REVIEW_RECEIVED': (Icons.star_outline, Color(0xFFB26A00)),
};

// Nút chuông có số chưa đọc — góc trên R01 (người thân dùng tab Thông báo ở F04)
class NotificationBell extends StatefulWidget {
  const NotificationBell({super.key});

  @override
  State<NotificationBell> createState() => _NotificationBellState();
}

class _NotificationBellState extends State<NotificationBell> {
  int unread = 0;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    load();
    sub = pushEvents.stream.listen((_) => load());
  }

  @override
  void dispose() {
    sub?.cancel();
    super.dispose();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/notifications?size=1');
      if (mounted) setState(() => unread = data['unreadCount']);
    } on ApiError {
      // chuông không quan trọng bằng màn chính — lỗi thì giữ số cũ
    }
  }

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: 'Thông báo',
      icon: Badge(isLabelVisible: unread > 0, label: Text('$unread'), child: const Icon(Icons.notifications_outlined)),
      onPressed: () async {
        await Navigator.push(context, MaterialPageRoute(builder: (_) => const NotificationsScreen()));
        load();
      },
    );
  }
}
