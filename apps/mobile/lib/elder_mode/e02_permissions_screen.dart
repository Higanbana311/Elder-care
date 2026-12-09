// SCR-E02 — Kiểm tra quyền (FR-12, FR-31, FR-32). Vào khi: vừa gắn máy (E01) hoặc chạm banner thiếu quyền ở E03.
// 4 mục chữ to, mỗi mục ✔ hoặc nút "Cho phép": Vị trí (SOS), Thông báo, Bluetooth (vòng tay), Chạy nền (bỏ tối ưu pin).
// Nút "Xong" bật khi Vị trí + Thông báo đã ✔ → E03 (E03 gửi push token #44 và nối vòng tay).
// Xin mà vẫn chưa được (đã từ chối, Android không hỏi lại nữa) → nút đổi thành "Mở cài đặt"; quay lại app thì kiểm tra lại.
import 'package:flutter/material.dart';
import 'package:permission_handler/permission_handler.dart';

import '../shared/theme.dart';
import 'e03_elder_home.dart';

// (tên, lý do, các quyền cần, bắt buộc để bấm Xong)
const _items = [
  ('Vị trí', 'Gửi vị trí khi bấm SOS', [Permission.locationWhenInUse], true),
  ('Thông báo', 'Báo khi người hỗ trợ đang đến', [Permission.notification], true),
  ('Bluetooth', 'Kết nối vòng tay', [Permission.bluetoothScan, Permission.bluetoothConnect], false),
  ('Chạy nền', 'Giữ kết nối vòng tay khi tắt màn hình', [Permission.ignoreBatteryOptimizations], false),
];

Future<bool> _granted(List<Permission> permissions) async {
  for (final p in permissions) {
    if (!await p.isGranted) return false;
  }
  return true;
}

// Dùng ở E03: thiếu quyền bắt buộc → hiện banner "Điện thoại chưa đủ quyền"
Future<bool> missingRequiredPermissions() async {
  for (final item in _items) {
    if (item.$4 && !await _granted(item.$3)) return true;
  }
  return false;
}

class PermissionsScreen extends StatefulWidget {
  const PermissionsScreen({super.key});

  @override
  State<PermissionsScreen> createState() => _PermissionsScreenState();
}

class _PermissionsScreenState extends State<PermissionsScreen> with WidgetsBindingObserver {
  List<bool>? granted; // theo thứ tự _items
  final askedOnce = <int>{}; // mục đã xin mà chưa được → lần sau mở Cài đặt

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    refresh();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  // Quay lại từ trang Cài đặt → kiểm tra lại
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) refresh();
  }

  Future<void> refresh() async {
    final result = [for (final item in _items) await _granted(item.$3)];
    if (mounted) setState(() => granted = result);
  }

  Future<void> allow(int i) async {
    if (askedOnce.contains(i)) {
      await openAppSettings();
      return; // kiểm tra lại khi người dùng quay về app (resumed)
    }
    await _items[i].$3.request();
    await refresh();
    if (mounted && granted?[i] == false) setState(() => askedOnce.add(i));
  }

  @override
  Widget build(BuildContext context) => Theme(
    data: elderTheme,
    child: Builder(builder: buildScreen),
  );

  Widget buildScreen(BuildContext context) {
    final g = granted;
    final canFinish = g != null && [for (var i = 0; i < _items.length; i++) !_items[i].$4 || g[i]].every((ok) => ok);
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              const SizedBox(height: 16),
              const Text(
                'Cho phép ứng dụng dùng',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 24),
              // Danh sách cuộn được: chữ 24sp + nút 96dp không vừa màn nhỏ; nút Xong luôn ở dưới
              Expanded(
                child: ListView(
                  children: [
                    if (g != null)
                      for (var i = 0; i < _items.length; i++)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 20),
                          child: Row(
                            children: [
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      _items[i].$1,
                                      style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
                                    ),
                                    Text(_items[i].$2, style: const TextStyle(fontSize: 24, color: textElder)),
                                  ],
                                ),
                              ),
                              if (g[i])
                                const Icon(
                                  Icons.check_circle,
                                  color: primaryStrong,
                                  size: 48,
                                  semanticLabel: 'Đã cho phép',
                                )
                              else
                                FilledButton(
                                  onPressed: () => allow(i),
                                  // theme đặt rộng tối thiểu = vô hạn → trong Row phải ghi đè, không thì cả danh sách không vẽ được
                                  style: FilledButton.styleFrom(minimumSize: const Size(0, 56)),
                                  child: Text(
                                    askedOnce.contains(i) ? 'Mở cài đặt' : 'Cho phép',
                                    style: const TextStyle(fontSize: 24),
                                  ),
                                ),
                            ],
                          ),
                        ),
                  ],
                ),
              ),
              const SizedBox(height: 12),
              SizedBox(
                width: double.infinity,
                height: 96, // SRS: nút chính chế độ NCT ≥ 96dp
                child: FilledButton(
                  onPressed: canFinish
                      ? () =>
                            Navigator.of(context)
                                .pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const ElderHome()), (r) => false)
                      : null,
                  child: const Text('Xong', style: TextStyle(fontSize: 28)),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
