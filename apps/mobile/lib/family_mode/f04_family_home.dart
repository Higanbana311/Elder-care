// Chế độ người thân: thanh dưới 3 tab (FSD §3.2) — Người cao tuổi (F04) · Thông báo (F20) · Tài khoản (F03)
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/f03_account_screen.dart';
import '../shared/f20_notifications_screen.dart';
import '../shared/theme.dart';
import 'f05_elder_form_screen.dart';
import 'f06_elder_screen.dart';

class FamilyHome extends StatefulWidget {
  const FamilyHome({super.key});

  @override
  State<FamilyHome> createState() => _FamilyHomeState();
}

class _FamilyHomeState extends State<FamilyHome> {
  int tab = 0;

  @override
  Widget build(BuildContext context) {
    final tabs = [
      const ElderListTab(),
      const NotificationsScreen(), // F20
      const AccountScreen(),
    ];

    return Scaffold(
      body: tabs[tab],
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (i) => setState(() => tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.elderly), label: 'Người cao tuổi'),
          NavigationDestination(icon: Icon(Icons.notifications), label: 'Thông báo'),
          NavigationDestination(icon: Icon(Icons.person), label: 'Tài khoản'),
        ],
      ),
    );
  }
}

// SCR-F04 — Danh sách NCT (FR-10). API #10 GET /elders
// Trống: "Chưa có người cao tuổi nào" + nút "Thêm người cao tuổi" (FSD SCR-F02). Nút "+" → F05, chạm thẻ → F06.
class ElderListTab extends StatefulWidget {
  const ElderListTab({super.key});

  @override
  State<ElderListTab> createState() => _ElderListTabState();
}

class _ElderListTabState extends State<ElderListTab> with RefreshOnPush {
  List<dynamic>? elders; // null = đang tải
  String? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  Future<void> load() async {
    try {
      final data = await callApi('GET', '/elders');
      if (mounted) {
        setState(() {
          elders = data;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  // Mở màn khác, quay về thì tải lại danh sách (có thể vừa thêm / sửa / xóa)
  Future<void> open(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  @override
  Widget build(BuildContext context) {
    Widget body;
    if (error != null) {
      body = Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(error!),
            TextButton(onPressed: load, child: const Text('Thử lại')),
          ],
        ),
      );
    } else if (elders == null) {
      body = const Center(child: CircularProgressIndicator());
    } else if (elders!.isEmpty) {
      body = Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Chưa có người cao tuổi nào'),
              const SizedBox(height: 16),
              FilledButton(onPressed: () => open(const ElderFormScreen()), child: const Text('Thêm người cao tuổi')),
            ],
          ),
        ),
      );
    } else {
      body = RefreshIndicator(
        onRefresh: load,
        child: ListView(padding: const EdgeInsets.all(12), children: [for (final e in elders!) elderCard(e)]),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Người cao tuổi')),
      body: body,
      floatingActionButton: elders != null && elders!.isNotEmpty
          ? FloatingActionButton(
              onPressed: () => open(const ElderFormScreen()),
              tooltip: 'Thêm người cao tuổi',
              child: const Icon(Icons.add),
            )
          : null,
    );
  }

  // Thẻ NCT: tên, tuổi, nhãn gói, máy NCT đã gắn chưa, chấm đỏ nếu có sự cố đang mở
  Widget elderCard(dynamic e) {
    return Card(
      child: ListTile(
        onTap: () => open(ElderScreen(elderId: e['id'])),
        title: Row(
          children: [
            Expanded(child: Text('${e['fullName']} · ${e['age']} tuổi')),
            if (e['openIncident'] != null) const Icon(Icons.circle, color: danger, size: 12),
          ],
        ),
        subtitle: Wrap(
          spacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            planChip(e['plan']),
            Text(e['devicePaired'] ? 'Máy NCT: đã gắn' : 'Máy NCT: chưa gắn'),
            if (e['openIncident'] != null) const Text('Có sự cố đang xử lý', style: TextStyle(color: danger)),
          ],
        ),
      ),
    );
  }
}
