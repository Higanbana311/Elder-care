// SCR-F06 — Trang NCT (FR-10, FR-12). API #12 GET /elders/:id · #17 DELETE /elders/:id/device
// Có: thông tin NCT + nút Sửa (F05), thẻ Máy NCT (gắn → F07, gỡ máy), mục Hồ sơ y tế (F08), Camera (F10), Gói dịch vụ (F15).
// TODO(FR-14, 42, 45): thẻ sự cố đang mở và các mục còn lại của lưới (vòng tay, nhịp tim, lịch sử).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';
import 'f05_elder_form_screen.dart';
import 'f07_pair_code_screen.dart';
import 'f08_medical_records_screen.dart';
import 'f10_cameras_screen.dart';
import 'f15_packages_screen.dart';

class ElderScreen extends StatefulWidget {
  const ElderScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<ElderScreen> createState() => _ElderScreenState();
}

class _ElderScreenState extends State<ElderScreen> {
  Map<String, dynamic>? elder;
  String? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}');
      if (mounted) {
        setState(() {
          elder = data;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> open(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  // Gỡ máy NCT: hỏi xác nhận → DELETE /elders/:id/device → máy NCT cũ tự về màn gắn máy (E01)
  Future<void> unpair() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Gỡ máy người cao tuổi'),
        content: const Text('Điện thoại người cao tuổi sẽ không gửi SOS được nữa cho tới khi gắn lại.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: danger),
            child: const Text('Gỡ máy'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await callApi('DELETE', '/elders/${widget.elderId}/device');
      if (mounted) showToast(context, 'Đã gỡ máy', success: true);
      load();
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final e = elder;
    if (e == null) {
      return Scaffold(
        appBar: AppBar(),
        body: Center(
          child: error == null
              ? const CircularProgressIndicator()
              : Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(error!),
                    TextButton(onPressed: load, child: const Text('Thử lại')),
                  ],
                ),
        ),
      );
    }

    final device = e['device'];
    final cameras = e['cameras'] as List;
    final offline = cameras.where((c) => c['state'] == 'OFFLINE').length;
    return Scaffold(
      appBar: AppBar(
        title: Text(e['fullName']),
        actions: [
          TextButton(
            onPressed: () => open(ElderFormScreen(elder: e)),
            child: const Text('Sửa'),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // 1. Tên, tuổi, địa chỉ, nhãn gói
            Text('${e['fullName']} · ${e['age']} tuổi', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 4),
            Text(e['address']),
            const SizedBox(height: 8),
            Align(alignment: Alignment.centerLeft, child: planChip(e['plan'])),
            const SizedBox(height: 16),

            // 3. Thẻ Máy NCT
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('Máy người cao tuổi', style: TextStyle(fontWeight: FontWeight.bold)),
                    const SizedBox(height: 8),
                    if (device == null)
                      const Text('Chưa gắn')
                    else ...[
                      Text('Đã gắn lúc ${formatDateTime(device['pairedAt'])}'),
                      Text(
                        device['state'] == 'ONLINE'
                            ? 'Đang hoạt động'
                            : 'Mất kết nối · lần cuối ${formatDateTime(device['lastSeenAt'])}',
                        style: TextStyle(color: device['state'] == 'ONLINE' ? null : danger),
                      ),
                    ],
                    const SizedBox(height: 12),
                    FilledButton(
                      onPressed: () => open(PairCodeScreen(elderId: widget.elderId)),
                      child: Text(device == null ? 'Gắn máy người cao tuổi' : 'Gắn máy khác'),
                    ),
                    if (device != null)
                      TextButton(
                        onPressed: unpair,
                        style: TextButton.styleFrom(foregroundColor: danger),
                        child: const Text('Gỡ máy'),
                      ),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 8),

            // 4. Lưới mục — mới có Hồ sơ y tế, Camera, Gói dịch vụ
            Card(
              child: ListTile(
                leading: const Icon(Icons.medical_information_outlined),
                title: const Text('Hồ sơ y tế'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => open(MedicalRecordsScreen(elderId: widget.elderId)),
              ),
            ),
            Card(
              child: ListTile(
                leading: const Icon(Icons.videocam_outlined),
                title: const Text('Camera'),
                // Số camera + số mất kết nối (FSD SCR-F06 mục 4)
                subtitle: Text(
                  cameras.isEmpty ? 'Chưa có camera' : '${cameras.length} camera${offline > 0 ? ' · $offline mất kết nối' : ''}',
                  style: TextStyle(color: offline > 0 ? danger : textMuted),
                ),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => open(CamerasScreen(elderId: widget.elderId)),
              ),
            ),
            Card(
              child: ListTile(
                leading: const Icon(Icons.workspace_premium_outlined),
                title: const Text('Gói dịch vụ'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => open(PackagesScreen(elderId: widget.elderId, elderName: e['fullName'])),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
