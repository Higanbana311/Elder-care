// SCR-F21 — Quên mật khẩu (Phần 1). API #108 POST /auth/forgot-password
//
// Mở từ: F01 (đăng nhập) → nút "Quên mật khẩu". Không cần đăng nhập.
//
// Luồng chính:
//   Bước 1: Người dùng nhập số điện thoại, bấm "Gửi yêu cầu" → gọi #108 (backend tạo yêu cầu chờ Admin ở C16).
//   Bước 2: Thành công → màn đổi sang câu "Nếu số này có tài khoản, trung tâm sẽ gọi lại để xác minh".
//           Câu này giống hệt nhau dù số có tài khoản hay không (không để lộ số nào có tài khoản).
//   Bước 3: Admin gọi lại, đọc mật khẩu tạm → người dùng quay về F01 đăng nhập.
//   Lỗi: số sai định dạng → chữ đỏ dưới ô; gửi quá 5 lần / giờ (RATE_LIMITED) hoặc mất mạng → dòng đỏ dưới nút.
//   Lúc nào cũng có nút "Gọi trung tâm" để gọi thẳng số hỗ trợ.
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import 'api_client.dart';
import 'theme.dart';

class ForgotPasswordScreen extends StatefulWidget {
  const ForgotPasswordScreen({super.key});

  @override
  State<ForgotPasswordScreen> createState() => _ForgotPasswordScreenState();
}

class _ForgotPasswordScreenState extends State<ForgotPasswordScreen> {
  // ---------- Trạng thái của màn hình ----------
  final phoneController = TextEditingController();
  bool sending = false; // đang gửi → khóa nút
  bool sent = false; // đã gửi xong → hiện câu "trung tâm sẽ gọi lại"
  String? phoneError; // chữ đỏ dưới ô số điện thoại
  String? errorText; // dòng đỏ dưới nút (quá nhiều lần, mất mạng…)

  @override
  void dispose() {
    phoneController.dispose();
    super.dispose();
  }

  // ---------- Gọi máy chủ ----------

  // Bước 1: gửi số điện thoại (#108). Backend luôn trả 204 nếu số đúng định dạng.
  Future<void> send() async {
    setState(() {
      sending = true;
      phoneError = null;
      errorText = null;
    });
    try {
      await callApi('POST', '/auth/forgot-password', {'phone': phoneController.text.trim()});
      if (mounted) setState(() => sent = true); // Bước 2
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'VALIDATION_ERROR') {
        phoneError = e.fieldError('phone') ?? e.message;
      } else {
        errorText = e.message; // RATE_LIMITED, mất mạng…
      }
    }
    if (mounted) setState(() => sending = false);
  }

  // Gọi thẳng số hỗ trợ của trung tâm
  void callCenter() => launchUrl(Uri.parse('tel:${supportPhone.replaceAll(' ', '')}'));

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Quên mật khẩu')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          if (sent) ...sentView() else ...formView(),
          const SizedBox(height: 24),
          const Divider(),
          const SizedBox(height: 8),
          Text('Cần gấp? Gọi trung tâm ElderCare: $supportPhone', textAlign: TextAlign.center, style: const TextStyle(color: textMuted)),
          const SizedBox(height: 8),
          OutlinedButton.icon(onPressed: callCenter, icon: const Icon(Icons.call), label: const Text('Gọi trung tâm')),
        ],
      ),
    );
  }

  // Trước khi gửi: ô số điện thoại + nút gửi
  List<Widget> formView() => [
        const Text(
          'Nhập số điện thoại đã đăng ký. Trung tâm sẽ gọi lại để xác minh rồi cấp cho bạn mật khẩu tạm.',
          style: TextStyle(fontSize: 16),
        ),
        const SizedBox(height: 20),
        TextField(
          controller: phoneController,
          keyboardType: TextInputType.phone,
          decoration: InputDecoration(labelText: 'Số điện thoại', prefixIcon: const Icon(Icons.phone_outlined), errorText: phoneError),
        ),
        const SizedBox(height: 24),
        FilledButton(
          onPressed: sending ? null : send,
          child: sending
              ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
              : const Text('Gửi yêu cầu'),
        ),
        if (errorText != null)
          Padding(
            padding: const EdgeInsets.only(top: 12),
            child: Text(errorText!, style: const TextStyle(color: danger)),
          ),
      ];

  // Đã gửi: câu cố định (không cho biết số có tài khoản hay không) + nút về đăng nhập
  List<Widget> sentView() => [
        const Icon(Icons.mark_email_read_outlined, size: 64, color: primary),
        const SizedBox(height: 16),
        const Text(
          'Nếu số này có tài khoản, trung tâm sẽ gọi lại để xác minh',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        const Text(
          'Khi được cấp mật khẩu tạm, hãy đăng nhập rồi đổi sang mật khẩu của bạn ở mục Tài khoản.',
          textAlign: TextAlign.center,
          style: TextStyle(color: textMuted),
        ),
        const SizedBox(height: 24),
        FilledButton(onPressed: () => Navigator.pop(context), child: const Text('Về đăng nhập')),
      ];
}
