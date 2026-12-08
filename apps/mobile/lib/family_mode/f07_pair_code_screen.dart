// SCR-F07 — Gắn máy NCT, hiện QR (FR-12). API #15 POST /elders/:id/pair-code · #16 GET /elders/:id/pair-status
// LUỒNG:
// Bước 1: xin mã mới → hiện QR "eldercare://pair?code=…" + đồng hồ đếm ngược (CFG-01 = 5 phút)
// Bước 2: cứ 2 giây hỏi backend máy NCT đã quét chưa (since = lúc tạo mã)
// Bước 3: paired = true → toast "Đã gắn máy" → về F06
// Hết hạn khi đang hiện → ẩn QR, hiện nút "Tạo mã mới"
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

const pairCodeMinutes = 5; // CFG-01

class PairCodeScreen extends StatefulWidget {
  const PairCodeScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<PairCodeScreen> createState() => _PairCodeScreenState();
}

class _PairCodeScreenState extends State<PairCodeScreen> {
  String? qrText;
  DateTime? expiresAt;
  String? error;
  Timer? timer; // chạy mỗi giây: cập nhật đồng hồ, cứ 2 giây hỏi trạng thái

  int get secondsLeft => expiresAt == null ? 0 : expiresAt!.difference(DateTime.now()).inSeconds.clamp(0, 9999);

  @override
  void initState() {
    super.initState();
    newCode();
  }

  @override
  void dispose() {
    timer?.cancel();
    super.dispose();
  }

  Future<void> newCode() async {
    timer?.cancel();
    setState(() {
      qrText = null;
      error = null;
    });
    try {
      final data = await callApi('POST', '/elders/${widget.elderId}/pair-code');
      if (!mounted) return;
      setState(() {
        qrText = data['qrText'];
        expiresAt = DateTime.parse(data['expiresAt']);
      });
      // since = lúc tạo mã (tính từ giờ server để không lệch đồng hồ điện thoại)
      final since = expiresAt!.subtract(const Duration(minutes: pairCodeMinutes)).toUtc().toIso8601String();
      timer = Timer.periodic(const Duration(seconds: 1), (t) {
        if (secondsLeft == 0) t.cancel();
        setState(() {}); // vẽ lại đồng hồ
        if (t.tick % 2 == 0) checkPaired(since);
      });
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> checkPaired(String since) async {
    try {
      final data = await callApi(
        'GET',
        '/elders/${widget.elderId}/pair-status?since=${Uri.encodeQueryComponent(since)}',
      );
      if (data['paired'] == true && mounted) {
        timer?.cancel();
        showToast(context, 'Đã gắn máy', success: true);
        Navigator.pop(context); // về F06, F06 tự tải lại
      }
    } on ApiError {
      // Mất mạng một lần thì bỏ qua, 2 giây sau hỏi lại
    }
  }

  @override
  Widget build(BuildContext context) {
    final expired = qrText != null && secondsLeft == 0;
    final mm = (secondsLeft ~/ 60).toString();
    final ss = (secondsLeft % 60).toString().padLeft(2, '0');

    return Scaffold(
      appBar: AppBar(title: const Text('Gắn máy người cao tuổi')),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (error != null) ...[
                Text(error!),
                TextButton(onPressed: newCode, child: const Text('Thử lại')),
              ] else if (qrText == null)
                const CircularProgressIndicator()
              else if (expired) ...[
                const Text('Mã đã hết hạn', style: TextStyle(fontSize: 20)),
                const SizedBox(height: 16),
                FilledButton(onPressed: newCode, child: const Text('Tạo mã mới')),
              ] else ...[
                QrImageView(data: qrText!, size: 260),
                const SizedBox(height: 12),
                Text('Còn $mm:$ss', style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
                const SizedBox(height: 16),
                const Text(
                  'Trên điện thoại người cao tuổi: mở ElderCare và đưa camera vào mã này',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 16, color: textMuted),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
