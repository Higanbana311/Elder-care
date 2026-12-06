// Chế độ người thân: thanh dưới 3 tab (FSD §3.2) — Người cao tuổi (F04) · Thông báo (F20) · Tài khoản (F03)
// TODO(FR-10): F04 gọi GET /elders (#10) và hiện danh sách. Hiện chỉ có trạng thái trống.
import 'package:flutter/material.dart';

import '../shared/f03_account_screen.dart';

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
      const Scaffold(body: Center(child: Text('Chưa có thông báo'))), // TODO(FR-55): F20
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

// SCR-F04 — trạng thái trống (FSD SCR-F02: "Chưa có người cao tuổi nào" + nút "Thêm người cao tuổi")
class ElderListTab extends StatelessWidget {
  const ElderListTab({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Người cao tuổi')),
      body: Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('Chưa có người cao tuổi nào'),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: null, // TODO(FR-10): mở F05
              child: const Text('Thêm người cao tuổi'),
            ),
          ],
        ),
      ),
    );
  }
}
