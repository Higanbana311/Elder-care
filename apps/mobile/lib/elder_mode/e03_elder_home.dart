// SCR-E03 — Màn hình chính máy NCT (FR-32, FR-33). API #43 GET /device/me
// Hiện tên NCT, giờ, ngày. Máy bị gỡ (DEVICE_KEY_INVALID) → xóa khóa thiết bị → về E01.
// TODO(FR-32): nút SOS giữ 3 giây; TODO(FR-31): trạng thái vòng tay; dòng "Chưa có gói" khi plan = null.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/session.dart';
import '../shared/theme.dart';
import 'e01_pair_screen.dart';

class ElderHome extends StatefulWidget {
  const ElderHome({super.key});

  @override
  State<ElderHome> createState() => _ElderHomeState();
}

class _ElderHomeState extends State<ElderHome> with WidgetsBindingObserver {
  Map<String, dynamic>? info;
  String? error;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    load();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  // FSD SCR-E03: gọi lại khi app trở lại màn hình
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) load();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/device/me');
      if (mounted) {
        setState(() {
          info = data;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (e.code == 'DEVICE_KEY_INVALID') {
        // Người thân đã gỡ máy hoặc gắn máy khác
        await session.clearDeviceKey();
        if (mounted) {
          Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const PairScreen()), (r) => false);
        }
      } else if (mounted) {
        setState(() => error = e.message);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final now = DateTime.now();
    final time = '${now.hour.toString().padLeft(2, '0')}:${now.minute.toString().padLeft(2, '0')}';
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  info?['elder']['fullName'] ?? '',
                  style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 8),
                Text(time, style: const TextStyle(fontSize: 48)),
                Text(formatDate(now.toIso8601String()), style: const TextStyle(fontSize: 24)),
                if (error != null) ...[
                  const SizedBox(height: 24),
                  Text(
                    error!,
                    style: const TextStyle(fontSize: 22, color: danger),
                    textAlign: TextAlign.center,
                  ),
                  TextButton(
                    onPressed: load,
                    child: const Text('Thử lại', style: TextStyle(fontSize: 22)),
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}
