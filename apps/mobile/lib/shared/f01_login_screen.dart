// SCR-F01 — Đăng nhập (FR-02, FR-04). API #2 POST /auth/login
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import 'api_client.dart';
import 'open_home.dart';
import 'f02_register_screen.dart';
import 'session.dart';
import 'theme.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final phoneController = TextEditingController();
  final passwordController = TextEditingController();
  bool hidePassword = true;
  bool loading = false;
  bool limited = false; // RATE_LIMITED → khóa nút 30 giây (FSD §2.2)
  String? errorText; // dòng đỏ dưới nút Đăng nhập
  String? phoneError;
  String? passwordError;

  // LUỒNG ĐĂNG NHẬP (app):
  // Bước 1: gửi SĐT + mật khẩu lên backend  → backend/src/routes/auth.routes.js  POST /login
  // Bước 2: thành công → lưu token vào máy   → session.save()
  // Bước 3: mở trang chủ theo vai trò        → open_home.dart (FAMILY → F04, RESPONDER → R01)
  // Lỗi:   hiện câu lỗi backend trả về dưới nút / dưới ô nhập
  Future<void> login() async {
    setState(() {
      loading = true;
      errorText = null;
      phoneError = null;
      passwordError = null;
    });

    try {
      final data = await callApi('POST', '/auth/login', {
        'phone': phoneController.text.trim(),
        'password': passwordController.text,
        'channel': 'APP',
      });
      await session.save(data['token'], data['me']);
      if (mounted) openHome(context, data['me']);
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'FORBIDDEN') {
        // Tài khoản Admin / NV theo dõi phải dùng Web CMS
        showDialog(
          context: context,
          builder: (_) => AlertDialog(
            content: Text(e.message),
            actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đã hiểu'))],
          ),
        );
      } else if (e.code == 'VALIDATION_ERROR') {
        phoneError = e.fieldError('phone');
        passwordError = e.fieldError('password');
      } else if (e.code == 'RATE_LIMITED') {
        showToast(context, e.message);
        limited = true;
        Future.delayed(const Duration(seconds: 30), () {
          if (mounted) setState(() => limited = false);
        });
      } else {
        errorText = e.message; // AUTH_INVALID, AUTH_TEMP_LOCKED, AUTH_LOCKED, mất mạng...
      }
    }

    if (mounted) setState(() => loading = false);
  }

  // FR-04: không có tự khôi phục mật khẩu, phải gọi trung tâm
  void showForgotPassword() {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Quên mật khẩu'),
        content: const Text('Vui lòng liên hệ trung tâm ElderCare để đặt lại mật khẩu.\n\nSố hỗ trợ: $supportPhone'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng')),
          TextButton(
            onPressed: () => launchUrl(Uri.parse('tel:${supportPhone.replaceAll(' ', '')}')),
            child: const Text('Gọi'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Đăng nhập')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          TextField(
            controller: phoneController,
            keyboardType: TextInputType.phone,
            decoration: InputDecoration(labelText: 'Số điện thoại', errorText: phoneError),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: passwordController,
            obscureText: hidePassword,
            decoration: InputDecoration(
              labelText: 'Mật khẩu',
              errorText: passwordError,
              suffixIcon: IconButton(
                icon: Icon(hidePassword ? Icons.visibility : Icons.visibility_off),
                onPressed: () => setState(() => hidePassword = !hidePassword),
              ),
            ),
          ),
          const SizedBox(height: 24),
          FilledButton(
            onPressed: loading || limited ? null : login,
            child: loading
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : const Text('Đăng nhập'),
          ),
          if (errorText != null)
            Padding(
              padding: const EdgeInsets.only(top: 12),
              child: Text(errorText!, style: const TextStyle(color: danger)),
            ),
          const SizedBox(height: 16),
          TextButton(onPressed: showForgotPassword, child: const Text('Quên mật khẩu')),
          TextButton(
            onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const RegisterScreen())),
            child: const Text('Chưa có tài khoản? Đăng ký'),
          ),
          TextButton(onPressed: () => Navigator.maybePop(context), child: const Text('Quay lại')), // → E01 (FSD SCR-F01)
        ],
      ),
    );
  }
}
