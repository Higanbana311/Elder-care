// Chế độ nhân viên hiện trường: thanh dưới 3 tab (FSD §3.2) — Nhiệm vụ (R01) · Lịch sử (R03) · Tài khoản (F03)
// TODO(FR-50, FR-51): R01 công tắc Rảnh / Bận + nhiệm vụ đang chạy. Hiện chỉ có trạng thái trống.
import 'package:flutter/material.dart';

import '../shared/f03_account_screen.dart';

class ResponderHome extends StatefulWidget {
  const ResponderHome({super.key});

  @override
  State<ResponderHome> createState() => _ResponderHomeState();
}

class _ResponderHomeState extends State<ResponderHome> {
  int tab = 0;

  @override
  Widget build(BuildContext context) {
    final tabs = [
      Scaffold(
        appBar: AppBar(title: const Text('Nhiệm vụ')),
        body: const Center(child: Text('Chưa có nhiệm vụ. Bật Rảnh để nhận nhiệm vụ.')),
      ),
      Scaffold(
        appBar: AppBar(title: const Text('Lịch sử cứu hộ')),
        body: const Center(child: Text('Chưa có lịch sử')), // TODO(FR-53): R03
      ),
      const AccountScreen(),
    ];

    return Scaffold(
      body: tabs[tab],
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
