// SCR-F13 — Vòng tay (FR-14, FR-33). API #12 GET /elders/:id (lấy wearable) · #27 POST /elders/:id/wearable · #28 DELETE
// Chưa có vòng: quét QR trên hộp (hoặc nhập mã) → ghép. Đã có: mã, model, kết nối, đang đeo, pin, lần cuối có dữ liệu, nút gỡ.
// Mở từ F06 chỉ khi NCT có Advanced (F06 khóa mục này nếu không có).
// Hỏi lại server mỗi 5 giây (như F14) để "Chưa kết nối" tự đổi thành "Đã kết nối" khi máy NCT vừa nối được vòng.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/theme.dart';

const wearableStateLabels = {'ONLINE': 'Đã kết nối', 'OFFLINE': 'Mất kết nối', 'NEVER': 'Chưa kết nối'};

class WearableScreen extends StatefulWidget {
  const WearableScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<WearableScreen> createState() => _WearableScreenState();
}

class _WearableScreenState extends State<WearableScreen> {
  Map<String, dynamic>? elder;
  ApiError? error;
  bool busy = false;
  Timer? poll;

  @override
  void initState() {
    super.initState();
    load();
    poll = Timer.periodic(const Duration(seconds: 5), (_) => load());
  }

  @override
  void dispose() {
    poll?.cancel();
    super.dispose();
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
      if (mounted) setState(() => error = e);
    }
  }

  // QR trên hộp chứa đúng mã vòng (vd EC-0001)
  Future<void> scan() async {
    final code = await Navigator.push<String>(context, MaterialPageRoute(builder: (_) => const _ScanCodeScreen()));
    if (code != null) pair(code);
  }

  Future<void> typeCode() async {
    final controller = TextEditingController();
    final code = await showDialog<String>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Nhập mã vòng tay'),
        content: TextField(
          controller: controller,
          autofocus: true,
          textCapitalization: TextCapitalization.characters,
          decoration: const InputDecoration(hintText: 'EC-0001'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Hủy')),
          TextButton(onPressed: () => Navigator.pop(context, controller.text.trim()), child: const Text('Ghép')),
        ],
      ),
    );
    if (code != null && code.isNotEmpty) pair(code);
  }

  Future<void> pair(String code) async {
    setState(() => busy = true);
    try {
      await callApi('POST', '/elders/${widget.elderId}/wearable', {'wearableCode': code});
      if (mounted) showToast(context, 'Đã ghép vòng tay', success: true);
      await load();
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'WEARABLE_NOT_AVAILABLE') {
        await showDialog(
          context: context,
          builder: (_) => AlertDialog(
            title: const Text('Không ghép được'),
            content: Text(e.message),
            actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
          ),
        );
      } else if (e.code == 'PLAN_REQUIRED') {
        await showPlanRequired(context, widget.elderId, e.message); // gói Advanced vừa hết hạn
      } else {
        showToast(context, e.message);
      }
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> unpair() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Gỡ vòng tay'),
        content: const Text('Trung tâm sẽ không nhận nhịp tim và cảnh báo ngã từ vòng này nữa.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: danger),
            child: const Text('Gỡ vòng tay'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    try {
      await callApi('DELETE', '/elders/${widget.elderId}/wearable');
      if (mounted) showToast(context, 'Đã gỡ vòng tay', success: true);
      load();
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    final e = elder;
    final w = e?['wearable'];
    return Scaffold(
      appBar: AppBar(title: const Text('Vòng tay')),
      body: e == null
          ? Center(
              child: error == null
                  ? const CircularProgressIndicator()
                  : ErrorView(error!, onRetry: load, elderId: widget.elderId),
            )
          : RefreshIndicator(
              onRefresh: load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: w == null
                    ? [
                        const Icon(Icons.watch_outlined, size: 96, color: primary),
                        const SizedBox(height: 16),
                        const Text(
                          'Quét mã QR trên hộp vòng tay',
                          textAlign: TextAlign.center,
                          style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                        ),
                        const SizedBox(height: 8),
                        const Text(
                          'Sau khi ghép, điện thoại người cao tuổi sẽ tự kết nối với vòng tay.',
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 24),
                        FilledButton.icon(
                          onPressed: busy ? null : scan,
                          icon: const Icon(Icons.qr_code_scanner),
                          label: const Text('Quét mã vòng'),
                        ),
                        TextButton(onPressed: busy ? null : typeCode, child: const Text('Nhập mã')),
                      ]
                    : [
                        Card(
                          child: Column(
                            children: [
                              ListTile(title: const Text('Mã vòng'), trailing: Text(w['code'])),
                              ListTile(title: const Text('Model'), trailing: Text(w['model'])),
                              ListTile(
                                title: const Text('Kết nối'),
                                trailing: Text(
                                  wearableStateLabels[w['state']] ?? w['state'],
                                  style: TextStyle(color: w['state'] == 'ONLINE' ? primary : danger),
                                ),
                              ),
                              ListTile(
                                title: const Text('Đang đeo'),
                                trailing: Text(w['worn'] == null ? '—' : (w['worn'] ? 'Có' : 'Không')),
                              ),
                              ListTile(
                                title: const Text('Pin'),
                                trailing: Text(
                                  w['battery'] == null ? '—' : '${w['battery']}%',
                                  style: TextStyle(color: (w['battery'] ?? 100) < 20 ? danger : null),
                                ),
                              ),
                              ListTile(
                                title: const Text('Lần cuối có dữ liệu'),
                                trailing: Text(w['lastSeenAt'] == null ? 'Chưa có' : formatDateTime(w['lastSeenAt'])),
                              ),
                            ],
                          ),
                        ),
                        if (w['state'] == 'NEVER')
                          const Padding(
                            padding: EdgeInsets.all(8),
                            child: Text(
                              'Hãy mở ElderCare trên điện thoại người cao tuổi, bật Bluetooth và để vòng tay gần điện thoại.',
                              style: TextStyle(color: textMuted),
                            ),
                          ),
                        const SizedBox(height: 16),
                        TextButton(
                          onPressed: unpair,
                          style: TextButton.styleFrom(foregroundColor: danger),
                          child: const Text('Gỡ vòng tay'),
                        ),
                      ],
              ),
            ),
    );
  }
}

// Màn quét QR trên hộp vòng: trả về chuỗi đầu tiên đọc được
class _ScanCodeScreen extends StatefulWidget {
  const _ScanCodeScreen();

  @override
  State<_ScanCodeScreen> createState() => _ScanCodeScreenState();
}

class _ScanCodeScreenState extends State<_ScanCodeScreen> {
  bool done = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Quét mã vòng')),
      body: MobileScanner(
        onDetect: (capture) {
          final text = capture.barcodes.isEmpty ? null : capture.barcodes.first.rawValue?.trim();
          if (done || text == null || text.isEmpty) return;
          done = true;
          Navigator.pop(context, text);
        },
      ),
    );
  }
}
