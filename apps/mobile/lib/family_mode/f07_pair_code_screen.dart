// SCR-F07 — Gắn máy NCT, hiện QR (FR-12). API #15 POST /elders/:id/pair-code · #16 GET /elders/:id/pair-status
//
// Màn này chạy trên điện thoại NGƯỜI THÂN. Mở từ F06 (chi tiết NCT), nút "Gắn máy người cao tuổi" / "Gắn máy khác".
// Nó là nửa đầu của việc gắn máy:
//   F07 (máy người thân) hiện mã QR → E01 (máy NCT) quét mã → E02 (máy NCT) xin quyền.
//
// Gọi máy chủ:
//   - POST /elders/:id/pair-code                → xin mã mới, nhận { qrText, expiresAt }
//   - GET  /elders/:id/pair-status?since=<giờ>  → hỏi máy NCT đã quét mã chưa, nhận { paired }
//
// LUỒNG:
// Bước 1: mở màn → xin mã mới → hiện QR "eldercare://pair?code=…" + đồng hồ đếm ngược (CFG-01 = 5 phút).
// Bước 2: cứ 2 giây hỏi máy chủ: máy NCT đã quét chưa? (since = lúc tạo mã).
// Bước 3: paired = true → báo "Đã gắn máy" → quay về F06.
// Hết hạn khi đang hiện → ẩn QR, hiện nút "Tạo mã mới" (quay lại Bước 1).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

const pairCodeMinutes = 5; // CFG-01: mã sống 5 phút

// StatefulWidget = màn hình có dữ liệu thay đổi (mã QR, đồng hồ…).
// Phần dữ liệu và giao diện nằm ở lớp State bên dưới.
class PairCodeScreen extends StatefulWidget {
  const PairCodeScreen({super.key, required this.elderId});

  final String elderId; // NCT cần gắn máy

  @override
  State<PairCodeScreen> createState() => _PairCodeScreenState();
}

class _PairCodeScreenState extends State<PairCodeScreen> {
  // ---------- Trạng thái của màn hình ----------
  String? qrText; // chữ để vẽ QR; null = đang xin mã
  DateTime? expiresAt; // giờ mã hết hạn (theo máy chủ); null = chưa có mã
  String? errorMessage; // câu lỗi khi xin mã thất bại; null = không lỗi
  // Timer = đồng hồ hẹn giờ. Timer này chạy mỗi giây: cập nhật đồng hồ, cứ 2 giây hỏi trạng thái
  Timer? countdownTimer;

  // Số giây mã còn sống (không bao giờ âm)
  int get secondsLeft {
    if (expiresAt == null) return 0;
    return expiresAt!.difference(DateTime.now()).inSeconds.clamp(0, 9999);
  }

  // initState chạy 1 lần khi màn vừa mở → xin mã ngay
  @override
  void initState() {
    super.initState();
    createNewCode();
  }

  // dispose chạy khi màn bị đóng → tắt timer để không chạy ngầm
  @override
  void dispose() {
    countdownTimer?.cancel();
    super.dispose();
  }

  // ---------- Gọi máy chủ ----------

  // Xin mã mới rồi bật đồng hồ. Chạy khi mở màn, khi bấm "Thử lại" hoặc "Tạo mã mới".
  // async/await: chờ máy chủ trả lời mà không làm đứng màn hình.
  Future<void> createNewCode() async {
    countdownTimer?.cancel();
    // setState: đổi dữ liệu rồi báo Flutter vẽ lại màn
    setState(() {
      qrText = null;
      errorMessage = null;
    });
    try {
      final data = await callApi('POST', '/elders/${widget.elderId}/pair-code');
      // mounted = màn còn đang mở. Đã đóng thì không setState nữa.
      if (!mounted) return;
      setState(() {
        qrText = data['qrText'];
        expiresAt = DateTime.parse(data['expiresAt']);
      });
      // since = lúc tạo mã (tính từ giờ server để không lệch đồng hồ điện thoại)
      final since = expiresAt!.subtract(const Duration(minutes: pairCodeMinutes)).toUtc().toIso8601String();
      countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
        if (secondsLeft == 0) timer.cancel();
        setState(() {}); // vẽ lại đồng hồ
        if (timer.tick % 2 == 0) checkIfPaired(since);
      });
    } on ApiError catch (e) {
      // on ApiError catch: bắt lỗi do máy chủ / mạng báo về
      if (mounted) setState(() => errorMessage = e.message);
    }
  }

  // Hỏi máy chủ: máy NCT đã quét mã chưa? Timer gọi mỗi 2 giây.
  Future<void> checkIfPaired(String since) async {
    try {
      final data = await callApi(
        'GET',
        '/elders/${widget.elderId}/pair-status?since=${Uri.encodeQueryComponent(since)}',
      );
      if (data['paired'] == true && mounted) {
        countdownTimer?.cancel();
        showToast(context, 'Đã gắn máy', success: true);
        // Navigator = bộ chuyển màn. pop = đóng màn này.
        Navigator.pop(context); // về F06, F06 tự tải lại
      }
    } on ApiError {
      // Mất mạng một lần thì bỏ qua, 2 giây sau hỏi lại
    }
  }

  // ---------- Giao diện ----------

  // Vẽ cả màn: tiêu đề + 1 trong 4 trạng thái (lỗi / đang tải / hết hạn / đang hiện QR)
  @override
  Widget build(BuildContext context) {
    final isExpired = qrText != null && secondsLeft == 0;

    return Scaffold(
      appBar: AppBar(title: const Text('Gắn máy người cao tuổi')),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (errorMessage != null)
                ...buildError()
              else if (qrText == null)
                const CircularProgressIndicator()
              else if (isExpired)
                ...buildExpired()
              else
                ...buildQrCode(),
            ],
          ),
        ),
      ),
    );
  }

  // Xin mã lỗi: câu lỗi + nút "Thử lại"
  List<Widget> buildError() => [
    Text(errorMessage!),
    TextButton(onPressed: createNewCode, child: const Text('Thử lại')),
  ];

  // Mã hết hạn: báo hết hạn + nút "Tạo mã mới"
  List<Widget> buildExpired() => [
    const Text('Mã đã hết hạn', style: TextStyle(fontSize: 20)),
    const SizedBox(height: 16),
    FilledButton(onPressed: createNewCode, child: const Text('Tạo mã mới')),
  ];

  // Mã còn hạn: QR + đồng hồ "Còn m:ss" + hướng dẫn cho NCT
  List<Widget> buildQrCode() {
    final minutes = (secondsLeft ~/ 60).toString();
    final seconds = (secondsLeft % 60).toString().padLeft(2, '0'); // 5 → "05"
    return [
      QrImageView(data: qrText!, size: 260),
      const SizedBox(height: 12),
      Text('Còn $minutes:$seconds', style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
      const SizedBox(height: 16),
      const Text(
        'Trên điện thoại người cao tuổi: mở ElderCare và đưa camera vào mã này',
        textAlign: TextAlign.center,
        style: TextStyle(fontSize: 16, color: textMuted),
      ),
    ];
  }
}
