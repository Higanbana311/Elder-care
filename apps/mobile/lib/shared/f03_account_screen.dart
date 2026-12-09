// SCR-F03 — Tài khoản (FR-04, FR-05, FR-02)
// API: #6 GET /me · #7 PUT /me/profile · #8 PUT /me/password · #5 POST /auth/logout
// forceChangePassword = true: tài khoản đang dùng mật khẩu tạm (QT-13) → chỉ hiện form đổi mật khẩu, không có nút quay lại.
import 'package:flutter/material.dart';

import '../elder_mode/e01_pair_screen.dart';
import 'api_client.dart';
import 'open_home.dart';
import 'push.dart';
import 'session.dart';
import 'theme.dart';

class AccountScreen extends StatefulWidget {
  const AccountScreen({super.key, this.forceChangePassword = false});

  final bool forceChangePassword;

  @override
  State<AccountScreen> createState() => _AccountScreenState();
}

class _AccountScreenState extends State<AccountScreen> {
  Map<String, dynamic>? me; // null = đang tải
  String? loadError;

  // Form hồ sơ
  final nameController = TextEditingController();
  String? dob; // "YYYY-MM-DD" hoặc null
  String? nameError;
  String? dobError;
  bool savingProfile = false;

  // Form đổi mật khẩu
  bool showPasswordForm = false;
  final currentController = TextEditingController();
  final newController = TextEditingController();
  final confirmController = TextEditingController();
  String? currentError;
  String? newError;
  String? confirmError;
  bool savingPassword = false;

  @override
  void initState() {
    super.initState();
    showPasswordForm = widget.forceChangePassword;
    if (!widget.forceChangePassword) loadMe();
  }

  // Tải thông tin tài khoản (#6)
  Future<void> loadMe() async {
    setState(() => loadError = null);
    try {
      final data = await callApi('GET', '/me');
      setState(() {
        me = data;
        nameController.text = data['fullName'] ?? '';
        dob = data['dob'];
      });
    } on ApiError catch (e) {
      setState(() => loadError = e.message);
    }
  }

  Future<void> pickDob() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: dob != null ? DateTime.parse(dob!) : DateTime(1990),
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    if (picked != null) setState(() => dob = picked.toIso8601String().substring(0, 10));
  }

  // Lưu hồ sơ (#7)
  Future<void> saveProfile() async {
    setState(() {
      savingProfile = true;
      nameError = null;
    });
    try {
      final data = await callApi('PUT', '/me/profile', {
        'fullName': nameController.text.trim(),
        if (dob != null) 'dob': dob,
      });
      me = data;
      if (mounted) showToast(context, 'Đã lưu hồ sơ', success: true);
    } on ApiError catch (e) {
      if (e.code == 'VALIDATION_ERROR') {
        nameError = e.fieldError('fullName');
        dobError = e.fieldError('dob');
      } else if (mounted) {
        showToast(context, e.message);
      }
    }
    if (mounted) setState(() => savingProfile = false);
  }

  // Đổi mật khẩu (#8). Backend trả token mới, các phiên khác hết hiệu lực (QT-14).
  Future<void> changePassword() async {
    setState(() {
      currentError = null;
      newError = null;
      confirmError = null;
    });
    if (confirmController.text != newController.text) {
      setState(() => confirmError = 'Mật khẩu nhập lại không khớp');
      return;
    }
    if (newController.text == currentController.text) {
      setState(() => newError = 'Mật khẩu mới phải khác mật khẩu hiện tại');
      return;
    }

    setState(() => savingPassword = true);
    try {
      final data = await callApi('PUT', '/me/password', {
        'currentPassword': currentController.text,
        'newPassword': newController.text,
      });
      await session.save(data['token']);
      if (!mounted) return;
      showToast(context, 'Đã đổi mật khẩu', success: true);

      if (widget.forceChangePassword) {
        // Đổi xong mật khẩu tạm → vào trang chủ
        final newMe = await callApi('GET', '/me');
        if (mounted) openHome(context, newMe);
        return;
      }
      currentController.clear();
      newController.clear();
      confirmController.clear();
      showPasswordForm = false;
    } on ApiError catch (e) {
      if (e.code == 'VALIDATION_ERROR') {
        currentError = e.fieldError('currentPassword');
        newError = e.fieldError('newPassword');
      } else if (e.code == 'AUTH_WRONG_PASSWORD') {
        currentError = e.message;
      } else if (mounted) {
        showToast(context, e.message);
      }
    }
    if (mounted) setState(() => savingPassword = false);
  }

  // Đăng xuất (#5): hỏi xác nhận → gọi API → xóa token trên máy → về E01
  Future<void> logout() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Đăng xuất'),
        content: const Text('Bạn có chắc muốn đăng xuất?'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Đăng xuất')),
        ],
      ),
    );
    if (ok != true) return;

    try {
      final fcmToken = await pushToken();
      await callApi('POST', '/auth/logout', {'fcmToken': ?fcmToken});
    } on ApiError {
      // Mất mạng vẫn cho đăng xuất trên máy
    }
    await session.clear();
    if (!mounted) return;
    Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const PairScreen()), (route) => false);
  }

  @override
  Widget build(BuildContext context) {
    // Bắt buộc đổi mật khẩu: chỉ có form, chặn nút Back
    if (widget.forceChangePassword) {
      return PopScope(
        canPop: false,
        child: Scaffold(
          appBar: AppBar(title: const Text('Đổi mật khẩu'), automaticallyImplyLeading: false),
          body: ListView(
            padding: const EdgeInsets.all(24),
            children: [
              const Text('Bạn đang dùng mật khẩu tạm. Vui lòng đổi mật khẩu để tiếp tục.'),
              const SizedBox(height: 16),
              ...passwordForm(),
            ],
          ),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Tài khoản')),
      body: buildBody(),
    );
  }

  Widget buildBody() {
    if (loadError != null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(loadError!),
            TextButton(onPressed: loadMe, child: const Text('Thử lại')),
          ],
        ),
      );
    }
    if (me == null) return const Center(child: CircularProgressIndicator());

    return ListView(
      padding: const EdgeInsets.all(24),
      children: [
        // --- Hồ sơ cá nhân (FR-05) ---
        TextField(
          controller: nameController,
          decoration: InputDecoration(labelText: 'Họ tên', errorText: nameError),
        ),
        const SizedBox(height: 16),
        InkWell(
          onTap: pickDob,
          child: InputDecorator(
            decoration: InputDecoration(labelText: 'Ngày sinh', errorText: dobError),
            child: Text(dob == null ? 'Chọn ngày' : formatDate(dob)),
          ),
        ),
        const SizedBox(height: 16),
        Text('Số điện thoại: ${me!['phone']}'),
        Text('Vai trò: ${roleLabels[me!['role']] ?? me!['role']}'),
        const SizedBox(height: 16),
        FilledButton(onPressed: savingProfile ? null : saveProfile, child: const Text('Lưu')),
        const Divider(height: 48),

        // --- Đổi mật khẩu (FR-04) ---
        if (!showPasswordForm)
          OutlinedButton(onPressed: () => setState(() => showPasswordForm = true), child: const Text('Đổi mật khẩu')),
        if (showPasswordForm) ...passwordForm(),
        const Divider(height: 48),

        // --- Đăng xuất (FR-02) ---
        TextButton(
          onPressed: logout,
          child: const Text('Đăng xuất', style: TextStyle(color: danger)),
        ),
        const SizedBox(height: 16),
        const Center(
          child: Text('Phiên bản $appVersion', style: TextStyle(color: textMuted)),
        ),
      ],
    );
  }

  List<Widget> passwordForm() {
    return [
      TextField(
        controller: currentController,
        obscureText: true,
        decoration: InputDecoration(labelText: 'Mật khẩu hiện tại', errorText: currentError),
      ),
      const SizedBox(height: 16),
      TextField(
        controller: newController,
        obscureText: true,
        decoration: InputDecoration(labelText: 'Mật khẩu mới', errorText: newError),
      ),
      const SizedBox(height: 16),
      TextField(
        controller: confirmController,
        obscureText: true,
        decoration: InputDecoration(labelText: 'Nhập lại mật khẩu mới', errorText: confirmError),
      ),
      const SizedBox(height: 16),
      FilledButton(onPressed: savingPassword ? null : changePassword, child: const Text('Đổi mật khẩu')),
    ];
  }
}
