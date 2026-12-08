// SCR-F20 — Thông báo (FR-55). API #40 GET /notifications · #41 PUT /notifications/:id/read
// Mới nhất trước, chưa đọc in đậm. Chạm → đánh dấu đã đọc + mở màn liên quan (FSD §2.5). Người thân và NV hiện trường dùng chung.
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
      setState(() => n['readAt'] = DateTime.now().toIso8601String());
    }
    // Loại INCIDENT_* đang mở chính màn này (chưa có F19) → chỉ đánh dấu đã đọc
    if (!(n['type'] as String).startsWith('INCIDENT_')) openFromPush({'type': n['type'], 'id': n['refId']});
  }

  Future<void> readAll() async {
    try {
      await callApi('PUT', '/notifications/all/read');
      load();
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final list = items;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Thông báo'),
        actions: [if (list != null && list.isNotEmpty) TextButton(onPressed: readAll, child: const Text('Đọc hết'))],
      ),
      body: list == null
          ? Center(
              child: error == null
                  ? const CircularProgressIndicator()
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(error!),
                        TextButton(onPressed: load, child: const Text('Thử lại')),
                      ],
                    ),
            )
          : RefreshIndicator(
              onRefresh: load,
              child: list.isEmpty
                  ? ListView(
                      children: const [
                        Padding(
                          padding: EdgeInsets.all(48),
                          child: Text('Chưa có thông báo', textAlign: TextAlign.center),
                        ),
                      ],
                    )
                  : ListView.separated(
                      itemCount: list.length,
                      separatorBuilder: (_, _) => const Divider(height: 1),
                      itemBuilder: (_, i) {
                        final n = list[i];
                        final unread = n['readAt'] == null;
                        return ListTile(
                          leading: Icon(
                            unread ? Icons.notifications_active : Icons.notifications_none,
                            color: unread ? primary : textMuted,
                          ),
                          title: Text(n['content'], style: TextStyle(fontWeight: unread ? FontWeight.bold : FontWeight.normal)),
                          subtitle: Text(formatDateTime(n['createdAt'])),
                          onTap: () => open(n),
                        );
                      },
                    ),
            ),
    );
  }
}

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
