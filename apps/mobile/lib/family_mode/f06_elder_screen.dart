// SCR-F06 — Trang NCT (FR-10, FR-12, FR-33, FR-45). API #12 GET /elders/:id · #17 DELETE /elders/:id/device
// Có: thông tin NCT + nút Sửa (F05), thẻ Sự cố đang mở (F19), thẻ Máy NCT (gắn → F07, gỡ máy), mục Hồ sơ y tế (F08),
// Camera (F10), Vòng tay (F13) và Nhịp tim (F14) — khóa khi không có Advanced, Gói dịch vụ (F15), Lịch sử sự cố (F18).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/error_view.dart';
import '../shared/theme.dart';
import 'f05_elder_form_screen.dart';
import 'f07_pair_code_screen.dart';
import 'f08_medical_records_screen.dart';
import 'f10_cameras_screen.dart';
import 'f13_wearable_screen.dart';
import 'f14_heart_rate_screen.dart';
import 'f15_packages_screen.dart';
import 'f18_incident_history_screen.dart';
import 'f19_incident_screen.dart';

class ElderScreen extends StatefulWidget {
  const ElderScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<ElderScreen> createState() => _ElderScreenState();
}

class _ElderScreenState extends State<ElderScreen> with RefreshOnPush {
  Map<String, dynamic>? elder;
  ApiError? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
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
      if (mounted) setState(() => error = e);
    }
  }

  Future<void> open(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  // Dòng nhiệm vụ cứu hộ trên thẻ sự cố (FSD SCR-F06) — cùng câu với dòng thời gian F19
  String missionLine(Map<String, dynamic>? m) {
    if (m == null) return '';
    final name = m['responderName'] ?? 'nhân viên hiện trường';
    return switch (m['status']) {
      'ASSIGNED' => '\nĐã điều $name',
      'HANDLING' => '\n$name đang xử lý tại chỗ',
      'COMPLETED' => '\n$name đã hoàn tất',
      _ => '\nĐã hủy nhiệm vụ của $name',
    };
  }

  // Mục cần Advanced khi chưa có gói (FSD §2.3): bottom sheet, nút "Xem gói dịch vụ" → F15
  void lockedTap(Map<String, dynamic> e) =>
      showAdvancedRequired(context, () => open(PackagesScreen(elderId: widget.elderId, elderName: e['fullName'])));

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
        body: Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load)),
      );
    }

    final device = e['device'];
    final cameras = e['cameras'] as List;
    final offline = cameras.where((c) => c['state'] == 'OFFLINE').length;
    final incident = e['openIncident'];
    final advanced = e['plan']?['tier'] == 'ADVANCED';
    final band = e['wearable'];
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
            if (healthLine(e).isNotEmpty) Text(healthLine(e), style: const TextStyle(color: textMuted)),
            const SizedBox(height: 8),
            Align(alignment: Alignment.centerLeft, child: planChip(e['plan'])),
            const SizedBox(height: 16),

            // 2. Thẻ Sự cố đang mở → F19
            if (incident != null)
              Card(
                color: const Color(0xFFFDECEA),
                child: ListTile(
                  leading: const Icon(Icons.warning_amber, color: danger),
                  title: const Text(
                    'Sự cố đang mở',
                    style: TextStyle(color: danger, fontWeight: FontWeight.bold),
                  ),
                  subtitle: Text(
                    '${sourceLabels[incident['source']] ?? incident['source']} · ${formatDateTime(incident['createdAt'])}\n'
                    '${incident['status'] == 'NEW' ? 'Đang chờ trung tâm' : 'Trung tâm đang xử lý'}'
                    '${missionLine(incident['mission'])}',
                  ),
                  isThreeLine: true,
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => open(IncidentScreen(incidentId: incident['id'])),
                ),
              ),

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
                        '${device['state'] == 'ONLINE' ? '' : 'Mất kết nối · '}hoạt động ${timeAgo(device['lastSeenAt'])}',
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

            // 4. Lưới mục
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
                  cameras.isEmpty
                      ? 'Chưa có camera'
                      : '${cameras.length} camera${offline > 0 ? ' · $offline mất kết nối' : ''}',
                  style: TextStyle(color: offline > 0 ? danger : textMuted),
                ),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => open(CamerasScreen(elderId: widget.elderId)),
              ),
            ),
            // Vòng tay, Nhịp tim: không có Advanced → mờ + khóa, chạm mở bottom sheet "Cần gói Advanced…" (FSD §2.3)
            Card(
              child: Opacity(
                opacity: advanced ? 1 : 0.5,
                child: ListTile(
                  leading: const Icon(Icons.watch_outlined),
                  title: const Text('Vòng tay'),
                  subtitle: Text(
                    !advanced
                        ? 'Cần gói Advanced'
                        : band == null
                        ? 'Chưa ghép'
                        : '${wearableStateLabels[band['state']]}${band['battery'] != null ? ' · pin ${band['battery']}%' : ''}',
                    style: TextStyle(color: advanced && band != null && band['state'] != 'ONLINE' ? danger : textMuted),
                  ),
                  trailing: Icon(advanced ? Icons.chevron_right : Icons.lock_outline),
                  onTap: () => advanced ? open(WearableScreen(elderId: widget.elderId)) : lockedTap(e),
                ),
              ),
            ),
            Card(
              child: Opacity(
                opacity: advanced ? 1 : 0.5,
                child: ListTile(
                  leading: const Icon(Icons.favorite_border),
                  title: const Text('Nhịp tim'),
                  subtitle: advanced ? null : const Text('Cần gói Advanced', style: TextStyle(color: textMuted)),
                  trailing: Icon(advanced ? Icons.chevron_right : Icons.lock_outline),
                  onTap: () => advanced ? open(HeartRateScreen(elderId: widget.elderId)) : lockedTap(e),
                ),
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
            Card(
              child: ListTile(
                leading: const Icon(Icons.history),
                title: const Text('Lịch sử sự cố'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => open(IncidentHistoryScreen(elderId: widget.elderId)),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
