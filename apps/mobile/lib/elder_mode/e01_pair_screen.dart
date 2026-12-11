// SCR-E01 — Gắn máy (FR-12, FR-02). Màn mở đầu khi máy chưa gắn và chưa đăng nhập.
//
// Màn này chạy trên điện thoại NGƯỜI CAO TUỔI (NCT).
// Mở từ: lúc mở app (main.dart) khi máy chưa gắn và chưa đăng nhập; sau khi đăng xuất (F03);
//        hoặc khi người thân gỡ máy (E03 nhận lỗi DEVICE_KEY_INVALID).
// Nó là nửa sau của việc gắn máy:
//   F07 (máy người thân) hiện mã QR → E01 (máy NCT) quét mã → E02 (máy NCT) xin quyền → E03.
//
// Gọi máy chủ:
//   - POST /device/pair (#42), gửi { code } → nhận { deviceKey } (khóa riêng của máy NCT)
//
// LUỒNG:
// Bước 1: camera quét QR trên điện thoại người thân (F07).
// Bước 2: đúng dạng "eldercare://pair?code=…" → POST /device/pair (#42); QR khác dạng → bỏ qua, quét tiếp.
// Bước 3: lưu khóa thiết bị vào bộ nhớ an toàn → mở E02 (xin quyền) → E03.
// Lỗi:   PAIR_CODE_INVALID → câu lỗi to + đọc bằng giọng nói, tiếp tục quét.
// Nút "Đăng nhập" ở dưới: dành cho người thân dùng app (mở F01).
import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../shared/api_client.dart';
import '../shared/f01_login_screen.dart';
import '../shared/session.dart';
import '../shared/theme.dart';
import 'e02_permissions_screen.dart';

// StatefulWidget = màn hình có dữ liệu thay đổi (đang gửi, câu lỗi…).
// Phần dữ liệu và giao diện nằm ở lớp State bên dưới.
class PairScreen extends StatefulWidget {
  const PairScreen({super.key});

  @override
  State<PairScreen> createState() => _PairScreenState();
}

class _PairScreenState extends State<PairScreen> {
  // ---------- Trạng thái của màn hình ----------
  final textToSpeech = FlutterTts(); // đọc câu lỗi thành tiếng
  bool isSending = false; // đang gửi mã → bỏ qua các lần quét trùng
  String? rejectedCode; // mã vừa báo lỗi → không gửi lại liên tục khi camera vẫn chĩa vào; null = chưa có
  String? errorMessage; // câu lỗi hiện dưới camera; null = hiện câu hướng dẫn

  // ---------- Đọc mã QR ----------

  // Lấy mã gắn máy từ QR vừa quét. QR không đúng dạng "eldercare://pair?code=…" → null.
  String? readPairCode(BarcodeCapture capture) {
    final text = capture.barcodes.isEmpty ? null : capture.barcodes.first.rawValue;
    final uri = text == null ? null : Uri.tryParse(text);
    if (uri == null || uri.scheme != 'eldercare' || uri.host != 'pair') return null;
    return uri.queryParameters['code'];
  }

  // ---------- Gọi máy chủ ----------

  // Camera gọi hàm này mỗi khi thấy mã QR. Đúng mã thì gửi lên máy chủ để gắn máy.
  // async/await: chờ máy chủ trả lời mà không làm đứng màn hình.
  Future<void> onQrScanned(BarcodeCapture capture) async {
    final code = readPairCode(capture);
    if (code == null || isSending || code == rejectedCode) return;

    // setState: đổi dữ liệu rồi báo Flutter vẽ lại màn
    setState(() => isSending = true);
    try {
      final data = await callApi('POST', '/device/pair', {'code': code});
      await session.saveDeviceKey(data['deviceKey']);
      // mounted = màn còn đang mở. Đã đóng thì không dùng context nữa.
      if (!mounted) return;
      // Navigator = bộ chuyển màn. pushAndRemoveUntil: mở E02 và xóa hết các màn cũ (không bấm Back về đây được)
      Navigator.of(context)
          .pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const PermissionsScreen()), (r) => false);
    } on ApiError catch (e) {
      // on ApiError catch: bắt lỗi do máy chủ / mạng báo về
      if (e.code != 'NETWORK') rejectedCode = code; // mất mạng: có mạng lại thì quét lại được chính mã này
      if (mounted) setState(() => errorMessage = e.message);
      textToSpeech.setLanguage('vi-VN');
      textToSpeech.speak(e.message);
    }
    if (mounted) setState(() => isSending = false);
  }

  // ---------- Giao diện ----------

  // Bọc màn bằng giao diện chữ to cho NCT (elderTheme)
  @override
  Widget build(BuildContext context) => Theme(
    data: elderTheme,
    child: Builder(builder: buildScreen),
  );

  // Vẽ cả màn: tiêu đề, khung camera, câu lỗi/hướng dẫn, nút Đăng nhập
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
              buildCamera(),
              const SizedBox(height: 16),
              buildMessage(),
              const SizedBox(height: 16),
              buildLoginButton(context),
            ],
          ),
        ),
      ),
    );
  }

  // Khung camera chiếm phần lớn màn hình
  Widget buildCamera() {
    return Expanded(
      child: ClipRRect(
        borderRadius: BorderRadius.circular(16),
        child: MobileScanner(onDetect: onQrScanned, errorBuilder: buildCameraError),
      ),
    );
  }

  // Camera không mở được: chưa cho phép thì hiện nút xin lại, lỗi khác thì báo chữ
  Widget buildCameraError(BuildContext context, MobileScannerException e) {
    return Center(
      child: e.errorCode == MobileScannerErrorCode.permissionDenied
          // Chưa cho phép camera: mở lại màn này để hệ thống hỏi lại
          ? FilledButton(
              onPressed: () =>
                  Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const PairScreen())),
              child: const Text('Cho phép dùng camera'),
            )
          : Text('Không mở được camera', style: TextStyle(color: Colors.white.withValues(alpha: .9))),
    );
  }

  // Dưới camera: có lỗi thì hiện câu lỗi màu đỏ, không thì hiện câu hướng dẫn
  Widget buildMessage() {
    if (errorMessage != null) {
      return Text(
        errorMessage!,
        textAlign: TextAlign.center,
        style: const TextStyle(fontSize: 24, color: emergency),
      );
    }
    return const Text(
      'Người thân mở ứng dụng ElderCare → Người cao tuổi → Gắn máy',
      textAlign: TextAlign.center,
      style: TextStyle(fontSize: 24),
    );
  }

  // Nút "Đăng nhập" cho người thân → mở F01
  Widget buildLoginButton(BuildContext context) {
    return TextButton(
      onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const LoginScreen())),
      child: const Text('Đăng nhập'),
    );
  }
}
