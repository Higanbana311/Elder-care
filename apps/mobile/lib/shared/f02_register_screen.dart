// SCR-F02 — Đăng ký tài khoản người thân (FR-01). API #1 POST /auth/register
// Kiểm tra họ tên / SĐT / mật khẩu do backend làm (lỗi trả về theo từng ô).
// App chỉ tự kiểm "nhập lại mật khẩu" vì backend không nhận ô này.
import 'package:flutter/material.dart';

import 'api_client.dart';
import 'open_home.dart';
import 'session.dart';
import 'theme.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final nameController = TextEditingController();
  final phoneController = TextEditingController();
  final passwordController = TextEditingController();
  final confirmController = TextEditingController();
  DateTime? dob; // ngày sinh, không bắt buộc
  bool agreed = false;
  bool loading = false;

  // Lỗi dưới từng ô
  String? nameError;
  String? dobError;
  String? phoneError;
  String? passwordError;
  String? confirmError;
  bool phoneExists = false; // AUTH_PHONE_EXISTS → hiện thêm link "Đăng nhập"

  // Nút Đăng ký chỉ bật khi đã nhập đủ ô bắt buộc và tick đồng ý
  bool get canSubmit =>
      agreed &&
      nameController.text.isNotEmpty &&
      phoneController.text.isNotEmpty &&
      passwordController.text.isNotEmpty &&
      confirmController.text.isNotEmpty;

  Future<void> pickDob() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: dob ?? DateTime(1990),
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    if (picked != null) setState(() => dob = picked);
  }

  // DateTime → "YYYY-MM-DD" (định dạng ngày của api-spec)
  String toApiDate(DateTime d) => d.toIso8601String().substring(0, 10);

  // LUỒNG ĐĂNG KÝ (app):
  // Bước 1: kiểm "nhập lại mật khẩu" ngay trên app
  // Bước 2: gửi form lên backend               → backend/src/routes/auth.routes.js  POST /register
  // Bước 3: thành công → lưu token vào máy      → session.save()
  // Bước 4: mở trang chủ người thân F04          → open_home.dart
  // Lỗi:   hiện câu lỗi dưới từng ô (VALIDATION_ERROR) hoặc dưới ô SĐT (AUTH_PHONE_EXISTS)
  Future<void> register() async {
    setState(() {
      nameError = null;
      dobError = null;
      phoneError = null;
      passwordError = null;
      confirmError = null;
      phoneExists = false;
    });

    if (confirmController.text != passwordController.text) {
      setState(() => confirmError = 'Mật khẩu nhập lại không khớp');
      return;
    }

    setState(() => loading = true);
    try {
      final data = await callApi('POST', '/auth/register', {
        'fullName': nameController.text.trim(),
        if (dob != null) 'dob': toApiDate(dob!),
        'phone': phoneController.text.trim(),
        'password': passwordController.text,
        'acceptTerms': agreed,
      });
      await session.save(data['token'], data['me']);
      if (!mounted) return;
      showToast(context, 'Đăng ký thành công', success: true);
      openHome(context, data['me']);
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'VALIDATION_ERROR') {
        nameError = e.fieldError('fullName');
        dobError = e.fieldError('dob');
        phoneError = e.fieldError('phone');
        passwordError = e.fieldError('password');
      } else if (e.code == 'AUTH_PHONE_EXISTS') {
        phoneError = e.message;
        phoneExists = true;
      } else {
        showToast(context, e.message); // RATE_LIMITED, mất mạng...
      }
      passwordController.clear(); // FSD §2.1: lỗi thì giữ dữ liệu, trừ mật khẩu
      confirmController.clear();
    }
    if (mounted) setState(() => loading = false);
  }

  void showTerms() {
    showDialog(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Điều khoản sử dụng'),
        // TODO: thay bằng nội dung Điều khoản và Chính sách dữ liệu cá nhân chính thức
        content: const Text(
          'ElderCare thu thập họ tên, số điện thoại và dữ liệu sức khỏe của người cao tuổi '
          'để theo dõi và hỗ trợ khi có sự cố. Dữ liệu không chia sẻ cho bên thứ ba.',
        ),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Đăng ký')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          TextField(
            controller: nameController,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(labelText: 'Họ tên *', errorText: nameError),
          ),
          const SizedBox(height: 16),
          // Ô ngày sinh: bấm vào để mở lịch chọn ngày
          InkWell(
            onTap: pickDob,
            child: InputDecorator(
              decoration: InputDecoration(labelText: 'Ngày sinh', errorText: dobError),
              child: Text(dob == null ? 'Chọn ngày' : formatDate(toApiDate(dob!))),
            ),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: phoneController,
            keyboardType: TextInputType.phone,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(labelText: 'Số điện thoại *', errorText: phoneError),
          ),
          if (phoneExists)
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đăng nhập')),
            ),
          const SizedBox(height: 16),
          TextField(
            controller: passwordController,
            obscureText: true,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(labelText: 'Mật khẩu *', errorText: passwordError),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: confirmController,
            obscureText: true,
            onChanged: (_) => setState(() {}),
            decoration: InputDecoration(labelText: 'Nhập lại mật khẩu *', errorText: confirmError),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Checkbox(value: agreed, onChanged: (v) => setState(() => agreed = v ?? false)),
              const Expanded(child: Text('Tôi đồng ý Điều khoản sử dụng và Chính sách dữ liệu cá nhân')),
            ],
          ),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(onPressed: showTerms, child: const Text('Xem điều khoản')),
          ),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: canSubmit && !loading ? register : null,
            child: loading
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : const Text('Đăng ký'),
          ),
        ],
      ),
    );
  }
}
