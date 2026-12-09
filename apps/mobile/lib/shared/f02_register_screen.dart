// SCR-F02 — Đăng ký tài khoản người thân (FR-01). API #1 POST /auth/register
// Kiểm tra họ tên / SĐT / mật khẩu do backend làm (lỗi trả về theo từng ô).
// App chỉ tự kiểm "nhập lại mật khẩu" vì backend không nhận ô này.
import 'package:flutter/material.dart';

import 'api_client.dart';
import 'open_home.dart';
import 'session.dart';
import 'terms.dart';
import 'theme.dart';

// Kiểm khi rời ô (SRS FR-01 bước 1) — cùng luật V-NAME / V-PHONE / V-PASS với backend, server vẫn kiểm lại khi gửi
String? checkName(String v) => RegExp(r'^[\p{L} ]{2,100}$', unicode: true).hasMatch(v.trim())
    ? null
    : 'Họ tên từ 2–100 ký tự, không chứa số hoặc ký tự đặc biệt';
String? checkPhone(String v) =>
    RegExp(r'^0(3|5|7|8|9)[0-9]{8}$').hasMatch(v.replaceAll(RegExp(r'\s'), '').replaceFirst(RegExp(r'^\+84'), '0'))
    ? null
    : 'Số điện thoại không hợp lệ';
String? checkPassword(String v) =>
    v.length >= 8 && v.length <= 32 && RegExp(r'[A-Za-z]').hasMatch(v) && RegExp(r'[0-9]').hasMatch(v)
    ? null
    : 'Mật khẩu từ 8–32 ký tự, gồm cả chữ và số';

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
  bool limited = false; // RATE_LIMITED → khóa nút 30 giây (FSD §2.2)

  // Lỗi dưới từng ô
  String? nameError;
  String? dobError;
  String? phoneError;
  String? passwordError;
  String? confirmError;
  bool phoneExists = false; // AUTH_PHONE_EXISTS → hiện thêm link "Đăng nhập"

  // Rời ô có chữ → hiện lỗi ngay; ô còn trống thì để nút Đăng ký tự khóa
  Widget onBlur(Widget field, void Function() check) => Focus(
    onFocusChange: (focused) {
      if (!focused) setState(check);
    },
    child: field,
  );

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
        if (e.code == 'RATE_LIMITED') {
          limited = true;
          Future.delayed(const Duration(seconds: 30), () {
            if (mounted) setState(() => limited = false);
          });
        }
      }
      passwordController.clear(); // FSD §2.1: lỗi thì giữ dữ liệu, trừ mật khẩu
      confirmController.clear();
    }
    if (mounted) setState(() => loading = false);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Đăng ký')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          onBlur(
            TextField(
              controller: nameController,
              onChanged: (_) => setState(() {}),
              decoration: InputDecoration(labelText: 'Họ tên *', errorText: nameError),
            ),
            () => nameError = nameController.text.isEmpty ? null : checkName(nameController.text),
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
          onBlur(
            TextField(
              controller: phoneController,
              keyboardType: TextInputType.phone,
              onChanged: (_) => setState(() {}),
              decoration: InputDecoration(labelText: 'Số điện thoại *', errorText: phoneError),
            ),
            () => phoneError = phoneController.text.isEmpty ? null : checkPhone(phoneController.text),
          ),
          if (phoneExists)
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đăng nhập')),
            ),
          const SizedBox(height: 16),
          onBlur(
            TextField(
              controller: passwordController,
              obscureText: true,
              onChanged: (_) => setState(() {}),
              decoration: InputDecoration(labelText: 'Mật khẩu *', errorText: passwordError),
            ),
            () => passwordError = passwordController.text.isEmpty ? null : checkPassword(passwordController.text),
          ),
          const SizedBox(height: 16),
          onBlur(
            TextField(
              controller: confirmController,
              obscureText: true,
              onChanged: (_) => setState(() {}),
              decoration: InputDecoration(labelText: 'Nhập lại mật khẩu *', errorText: confirmError),
            ),
            () => confirmError = confirmController.text.isEmpty || confirmController.text == passwordController.text
                ? null
                : 'Mật khẩu nhập lại không khớp',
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
            child: TextButton(onPressed: () => showTerms(context), child: const Text('Xem điều khoản')),
          ),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: canSubmit && !loading && !limited ? register : null,
            child: loading
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : const Text('Đăng ký'),
          ),
        ],
      ),
    );
  }
}
