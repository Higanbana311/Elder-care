// SCR-R04 — Kiểm tra vòng tay (NV hiện trường). Mở từ thẻ "Kiểm tra vòng tay" ở R01 hoặc push WEARABLE_CHECK_ASSIGNED.
// API: GET /wearable-checks (vòng đang được điều cho mình) · PUT /wearable-checks/:wearableId { status, reason, note? }.
// Hiện NCT (tên, địa chỉ, chỉ đường), người thân (gọi), mã vòng, pin, lần cuối có tín hiệu, nội dung Admin báo;
// nhập kết quả: Đã khắc phục (vòng hoạt động lại) / Hỏng (thu hồi) / Mất + lý do bắt buộc + ghi chú.
// Không có trong danh sách nữa (NV theo dõi huỷ điều / đổi người / tự xử lý) → báo "đã huỷ hoặc đã được xử lý", về R01.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/theme.dart';

// Kết quả kiểm tra → nhãn
const checkResultLabels = {
  'ASSIGNED': 'Đã khắc phục — vòng hoạt động lại',
  'BROKEN': 'Hỏng — thu hồi vòng',
  'LOST': 'Mất — không tìm thấy vòng',
};

class WearableCheckScreen extends StatefulWidget {
  const WearableCheckScreen({super.key, required this.reportId});

  final String reportId; // lần Admin báo (report.id) đang được điều cho mình

  @override
  State<WearableCheckScreen> createState() => _WearableCheckScreenState();
}

class _WearableCheckScreenState extends State<WearableCheckScreen> {
  Map<String, dynamic>? band; // một dòng của GET /wearable-checks
  String? error;
  bool loaded = false;
  bool busy = false;
  bool goneShown = false;
  String? result; // ASSIGNED | BROKEN | LOST
  final reason = TextEditingController();
  final note = TextEditingController();
  String? reasonError;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    load();
    sub = pushEvents.stream.listen((_) => load()); // WEARABLE_CHECK_CANCELLED → báo đã huỷ
  }

  @override
  void dispose() {
    sub?.cancel();
    reason.dispose();
    note.dispose();
    super.dispose();
  }

  Future<void> load() async {
    try {
      final List list = await callApi('GET', '/wearable-checks');
      if (!mounted) return;
      final found = list.cast<Map<String, dynamic>>().where((w) => w['report']?['id'] == widget.reportId);
      setState(() {
        band = found.isEmpty ? null : found.first;
        loaded = true;
        error = null;
      });
      if (found.isEmpty) showGone();
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  // Không còn được điều kiểm tra vòng này → hộp báo, về R01 (chỉ hiện 1 lần)
  Future<void> showGone() async {
    if (goneShown || busy) return;
    goneShown = true;
    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => AlertDialog(
        title: const Text('Không còn cần kiểm tra'),
        content: const Text('Việc kiểm tra vòng tay này đã được huỷ hoặc đã có người xử lý.'),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
      ),
    );
    if (mounted) Navigator.pop(context);
  }

  void openMap() {
    final address = band!['elder']?['address'];
    if (address == null) return;
    launchUrl(
      Uri.parse('https://www.google.com/maps/dir/?api=1&destination=${Uri.encodeComponent(address)}'),
      mode: LaunchMode.externalApplication,
    );
  }

  void call(String? phone) {
    if (phone != null) launchUrl(Uri.parse('tel:$phone'));
  }

  // Lưu kết quả: hỏi xác nhận (Hỏng / Mất gỡ vòng khỏi NCT) → PUT → về R01
  Future<void> submit() async {
    if (result == null) return showToast(context, 'Vui lòng chọn kết quả');
    if (reason.text.trim().isEmpty) return setState(() => reasonError = 'Vui lòng nhập lý do');
    setState(() => reasonError = null);
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Lưu kết quả kiểm tra?'),
        content: Text(
          '${checkResultLabels[result]}.'
          '${result == 'ASSIGNED' ? '' : '\nVòng sẽ được gỡ khỏi ${band!['elder']?['fullName'] ?? 'người cao tuổi'}.'}',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Lưu')),
        ],
      ),
    );
    if (ok != true || !mounted) return;
    setState(() => busy = true);
    try {
      await callApi('PUT', '/wearable-checks/${band!['id']}', {
        'status': result,
        'reason': reason.text.trim(),
        if (note.text.trim().isNotEmpty) 'note': note.text.trim(),
      });
      if (!mounted) return;
      showToast(context, 'Đã lưu kết quả kiểm tra', success: true);
      Navigator.pop(context);
      return;
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'FORBIDDEN') {
        busy = false;
        await showGone(); // vừa bị huỷ điều / đổi người
        return;
      }
      showToast(context, e.message);
    }
    if (mounted) setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final b = band;
    return Scaffold(
      appBar: AppBar(title: const Text('Kiểm tra vòng tay')),
      body: !loaded || b == null
          ? Center(
              child: error == null
                  ? const CircularProgressIndicator()
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [Text(error!), TextButton(onPressed: load, child: const Text('Thử lại'))],
                    ),
            )
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                // 1. Người cao tuổi + chỉ đường
                Card(
                  child: ListTile(
                    contentPadding: const EdgeInsets.all(16),
                    leading: const Icon(Icons.person, size: 36),
                    title: Text(b['elder']?['fullName'] ?? '—', style: const TextStyle(fontWeight: FontWeight.bold)),
                    subtitle: Text(b['elder']?['address'] ?? ''),
                    trailing: IconButton(icon: const Icon(Icons.directions), tooltip: 'Chỉ đường', onPressed: openMap),
                  ),
                ),
                // 2. Người thân — gọi trước khi đến
                if (b['family'] != null)
                  Card(
                    child: ListTile(
                      leading: const Icon(Icons.family_restroom),
                      title: Text('Người thân: ${b['family']['fullName'] ?? ''}'),
                      subtitle: Text(b['family']['phone'] ?? ''),
                      trailing: IconButton(
                        icon: const Icon(Icons.call, color: Color(0xFF1B7F3B)),
                        tooltip: 'Gọi',
                        onPressed: () => call(b['family']['phone']),
                      ),
                    ),
                  ),
                // 3. Vòng tay
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('Vòng ${b['code']}', style: Theme.of(context).textTheme.titleMedium),
                        const SizedBox(height: 4),
                        Text('Pin lần cuối: ${b['battery'] == null ? '—' : '${b['battery']}%'}'),
                        Text('Lần cuối có tín hiệu: ${b['lastSeenAt'] == null ? 'chưa từng có' : formatDateTime(b['lastSeenAt'])}'),
                        if (b['report']?['message'] != null) ...[
                          const SizedBox(height: 8),
                          Text(b['report']['message'], style: const TextStyle(fontStyle: FontStyle.italic, color: textMuted)),
                        ],
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),

                // 4. Kết quả kiểm tra
                Text('Kết quả kiểm tra', style: Theme.of(context).textTheme.titleMedium),
                RadioGroup<String>(
                  groupValue: result,
                  onChanged: (v) => setState(() => result = v),
                  child: Column(
                    children: [
                      for (final e in checkResultLabels.entries)
                        RadioListTile<String>(value: e.key, title: Text(e.value), contentPadding: EdgeInsets.zero),
                    ],
                  ),
                ),
                TextField(
                  controller: reason,
                  maxLength: 200,
                  decoration: InputDecoration(labelText: 'Lý do *', hintText: 'Vd: Vòng hết pin, đã sạc lại', errorText: reasonError),
                ),
                TextField(
                  controller: note,
                  maxLength: 500,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'Ghi chú'),
                ),
                const SizedBox(height: 8),
                FilledButton(
                  onPressed: busy ? null : submit,
                  child: busy
                      ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Text('Lưu kết quả'),
                ),
              ],
            ),
    );
  }
}
