// Chế độ nhân viên hiện trường: thanh dưới 3 tab (FSD §3.2) — Nhiệm vụ (R01) · Lịch sử (R03) · Tài khoản (F03)
// SCR-R01 (FR-50, FR-51). API #6 GET /me · #47 PUT /responder/availability · #48 GET /responder/missions?status=active
// · GET /wearable-checks (vòng tay được điều đi kiểm tra — không khẩn, không đổi Rảnh / Bận; thẻ mở R04)
// Push MISSION_ASSIGNED / MISSION_CANCELLED lúc đang mở → tải lại ngay; vẫn tự hỏi lại mỗi 10 giây phòng push chậm.
import 'dart:async';

import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/f03_account_screen.dart';
import '../shared/f20_notifications_screen.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'r02_mission_screen.dart';
import 'r03_history_screen.dart';
import 'r04_wearable_check_screen.dart';

// Nhãn trạng thái nhiệm vụ (dùng chung R01–R03)
const missionStatusLabels = {'ASSIGNED': 'Đã giao', 'HANDLING': 'Đang xử lý', 'COMPLETED': 'Hoàn tất', 'CANCELLED': 'Đã hủy'};

class ResponderHome extends StatefulWidget {
  const ResponderHome({super.key});

  @override
  State<ResponderHome> createState() => _ResponderHomeState();
}

class _ResponderHomeState extends State<ResponderHome> {
  int tab = 0;

  @override
  Widget build(BuildContext context) {
    final tabs = [const MissionsTab(), const HistoryScreen(), const AccountScreen()];
    return Scaffold(
      body: tabs[tab], // đổi tab thì tạo lại màn → Lịch sử luôn mới
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (i) => setState(() => tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.assignment), label: 'Nhiệm vụ'),
          NavigationDestination(icon: Icon(Icons.history), label: 'Lịch sử'),
          NavigationDestination(icon: Icon(Icons.person), label: 'Tài khoản'),
        ],
      ),
    );
  }
}

// Tab Nhiệm vụ (R01): công tắc Rảnh / Bận + thẻ nhiệm vụ đang chạy
class MissionsTab extends StatefulWidget {
  const MissionsTab({super.key});

  @override
  State<MissionsTab> createState() => _MissionsTabState();
}

class _MissionsTabState extends State<MissionsTab> {
  String? availability; // AVAILABLE | BUSY
  Map<String, dynamic>? mission; // nhiệm vụ đang chạy (null = không có)
  List checks = []; // vòng tay được điều đi kiểm tra
  bool loaded = false;
  bool switching = false;
  String? error;
  Timer? timer;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    load();
    timer = Timer.periodic(const Duration(seconds: 10), (_) => load());
    sub = pushEvents.stream.listen((_) => load());
  }

  @override
  void dispose() {
    timer?.cancel();
    sub?.cancel();
    super.dispose();
  }

  Future<void> load() async {
    try {
      final results = await Future.wait([
        callApi('GET', '/me'),
        callApi('GET', '/responder/missions?status=active'),
        callApi('GET', '/wearable-checks'),
      ]);
      if (!mounted) return;
      final List active = results[1];
      setState(() {
        availability = results[0]['availability'];
        mission = active.isEmpty ? null : active.first;
        checks = results[2];
        loaded = true;
        error = null;
      });
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  // Đổi Rảnh / Bận (#47). Còn nhiệm vụ đang chạy thì backend trả RESPONDER_HAS_ACTIVE_MISSION.
  Future<void> setAvailable(bool available) async {
    setState(() => switching = true);
    try {
      final me = await callApi('PUT', '/responder/availability', {'availability': available ? 'AVAILABLE' : 'BUSY'});
      if (mounted) setState(() => availability = me['availability']);
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message);
    }
    if (mounted) setState(() => switching = false);
  }

  Future<void> openCheck(Map check) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => WearableCheckScreen(reportId: check['report']['id'])));
    load();
  }

  Future<void> openMission() async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => MissionScreen(missionId: mission!['id'])));
    load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Nhiệm vụ'), actions: const [NotificationBell()]),
      body: !loaded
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
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  // 1. Công tắc lớn Rảnh / Bận — khóa ở Bận khi có nhiệm vụ đang chạy
                  Card(
                    color: availability == 'AVAILABLE' ? const Color(0xFFD7F0DD) : null,
                    child: SwitchListTile(
                      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                      title: Text(availability == 'AVAILABLE' ? 'Rảnh' : 'Bận', style: Theme.of(context).textTheme.headlineSmall),
                      subtitle: Text(
                        mission != null ? 'Hoàn tất nhiệm vụ để chuyển sang Rảnh' : 'Bật Rảnh để trung tâm giao nhiệm vụ',
                      ),
                      value: availability == 'AVAILABLE',
                      onChanged: switching || mission != null ? null : setAvailable,
                    ),
                  ),
                  const SizedBox(height: 16),

                  // 2. Thẻ nhiệm vụ đang chạy / 3. trạng thái trống
                  if (mission == null && checks.isEmpty)
                    const Padding(
                      padding: EdgeInsets.only(top: 48),
                      child: Text('Chưa có nhiệm vụ. Bật Rảnh để nhận nhiệm vụ.', textAlign: TextAlign.center),
                    )
                  else if (mission != null)
                    Card(
                      color: const Color(0xFFFDECEA),
                      child: ListTile(
                        contentPadding: const EdgeInsets.all(16),
                        leading: const Icon(Icons.emergency, color: danger, size: 36),
                        title: Text(mission!['elder']['fullName'], style: const TextStyle(fontWeight: FontWeight.bold)),
                        subtitle: Text(
                          '${mission!['elder']['address']}\n'
                          '${missionStatusLabels[mission!['status']]} · giao lúc ${formatDateTime(mission!['assignedAt'])}',
                        ),
                        isThreeLine: true,
                        trailing: const Icon(Icons.chevron_right),
                        onTap: openMission,
                      ),
                    ),

                  // 4. Vòng tay cần kiểm tra (không khẩn — cứu hộ ở trên luôn ưu tiên)
                  if (checks.isNotEmpty) ...[
                    const SizedBox(height: 16),
                    Text('Kiểm tra vòng tay (${checks.length})', style: Theme.of(context).textTheme.titleMedium),
                    for (final c in checks)
                      Card(
                        child: ListTile(
                          contentPadding: const EdgeInsets.all(16),
                          leading: const Icon(Icons.watch_outlined, size: 32),
                          title: Text(c['elder']?['fullName'] ?? '—', style: const TextStyle(fontWeight: FontWeight.bold)),
                          subtitle: Text(
                            '${c['elder']?['address'] ?? ''}\n'
                            'Vòng ${c['code']} · điều lúc ${formatDateTime(c['report']?['dispatchedAt'])}',
                          ),
                          isThreeLine: true,
                          trailing: const Icon(Icons.chevron_right),
                          onTap: () => openCheck(c),
                        ),
                      ),
                  ],
                ],
              ),
            ),
    );
  }
}
