// SCR-E01 — Gắn máy (FR-12, FR-02). Màn mở đầu khi máy chưa gắn và chưa đăng nhập.
// LUỒNG:
// Bước 1: camera quét QR trên điện thoại người thân (F07)
// Bước 2: đúng dạng "eldercare://pair?code=…" → POST /device/pair (#42); QR khác dạng → bỏ qua, quét tiếp
// Bước 3: lưu khóa thiết bị vào bộ nhớ an toàn → mở E02 (xin quyền) → E03
// Lỗi:   PAIR_CODE_INVALID → câu lỗi to + đọc bằng giọng nói, tiếp tục quét
import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../shared/api_client.dart';
import '../shared/f01_login_screen.dart';
import '../shared/session.dart';
import '../shared/theme.dart';
import 'e02_permissions_screen.dart';

class PairScreen extends StatefulWidget {
  const PairScreen({super.key});

  @override
  State<PairScreen> createState() => _PairScreenState();
}

class _PairScreenState extends State<PairScreen> {
  final tts = FlutterTts();
  bool sending = false; // đang gửi mã → bỏ qua các lần quét trùng
  String? lastCode; // mã vừa báo lỗi → không gửi lại liên tục khi camera vẫn chĩa vào
  String? error;

  Future<void> onDetect(BarcodeCapture capture) async {
    final text = capture.barcodes.isEmpty ? null : capture.barcodes.first.rawValue;
    final uri = text == null ? null : Uri.tryParse(text);
    final code = uri != null && uri.scheme == 'eldercare' && uri.host == 'pair' ? uri.queryParameters['code'] : null;
    if (code == null || sending || code == lastCode) return;

    setState(() => sending = true);
    try {
      final data = await callApi('POST', '/device/pair', {'code': code});
      await session.saveDeviceKey(data['deviceKey']);
      if (!mounted) return;
      Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const PermissionsScreen()), (r) => false);
    } on ApiError catch (e) {
      if (e.code != 'NETWORK') lastCode = code; // mất mạng: có mạng lại thì quét lại được chính mã này
      if (mounted) setState(() => error = e.message);
      tts.setLanguage('vi-VN');
      tts.speak(e.message);
    }
    if (mounted) setState(() => sending = false);
  }

  @override
  Widget build(BuildContext context) => Theme(data: elderTheme, child: Builder(builder: buildScreen));

  Widget buildScreen(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              const SizedBox(height: 16),
              const Text(
                'Quét mã QR trên điện thoại người thân',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 16),
              // Khung camera chiếm phần lớn màn hình
              Expanded(
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(16),
                  child: MobileScanner(
                    onDetect: onDetect,
                    errorBuilder: (context, e) => Center(
                      child: e.errorCode == MobileScannerErrorCode.permissionDenied
                          // Chưa cho phép camera: mở lại màn này để hệ thống hỏi lại
                          ? FilledButton(
                              onPressed: () =>
                                  Navigator.of(context)
                                      .pushReplacement(MaterialPageRoute(builder: (_) => const PairScreen())),
                              child: const Text('Cho phép dùng camera'),
                            )
                          : Text('Không mở được camera', style: TextStyle(color: Colors.white.withValues(alpha: .9))),
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              if (error != null)
                Text(
                  error!,
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 24, color: emergency),
                )
              else
                const Text(
                  'Người thân mở ứng dụng ElderCare → Người cao tuổi → Gắn máy',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 24),
                ),
              const SizedBox(height: 16),
              TextButton(
                onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const LoginScreen())),
                child: const Text('Đăng nhập'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
