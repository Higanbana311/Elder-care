// SCR-F03 — Tài khoản (FR-04, FR-05, FR-02)
// API: #6 GET /me · #7 PUT /me/profile · #8 PUT /me/password · #5 POST /auth/logout
// Tài khoản đang dùng mật khẩu tạm (me.mustChangePassword — QT-13): không bắt buộc đổi; thẻ Bảo mật có lời nhắc và form đổi
// mật khẩu mở sẵn (giống CMS C03).
// Bố cục: đầu trang (chữ cái đầu tên, tên, số điện thoại, vai trò) → thẻ Thông tin cá nhân → thẻ Bảo mật (đổi mật khẩu,
// chạm để mở form) → thẻ Tiện ích (F22, F23; người thân thêm F27, F30) → thẻ Đăng xuất → phiên bản. Dùng chung cho người thân và nhân viên hiện trường.
import 'package:flutter/material.dart';

import '../elder_mode/e01_pair_screen.dart';
import '../family_mode/f27_payments_screen.dart';
import '../family_mode/f30_support_tickets_screen.dart';
import 'api_client.dart';
import 'f22_notification_settings_screen.dart';
import 'f23_login_history_screen.dart';
import 'push.dart';
import 'session.dart';
import 'theme.dart';

class AccountScreen extends StatefulWidget {
  const AccountScreen({super.key});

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
    loadMe();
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
        if (data['mustChangePassword'] == true) showPasswordForm = true; // mật khẩu tạm → mở sẵn form đổi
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
      me!['mustChangePassword'] = false; // backend đã tắt cờ mật khẩu tạm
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
            const Icon(Icons.cloud_off, size: 48, color: textMuted),
            const SizedBox(height: 12),
            Text(loadError!),
            FilledButton.tonal(onPressed: loadMe, child: const Text('Thử lại')),
          ],
        ),
      );
    }
    if (me == null) return const Center(child: CircularProgressIndicator());

    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        header(),
        const SizedBox(height: 20),

        // --- Thông tin cá nhân (FR-05) ---
        sectionTitle('Thông tin cá nhân'),
        sectionCard([
          TextField(
            controller: nameController,
            decoration: InputDecoration(labelText: 'Họ tên', prefixIcon: const Icon(Icons.badge_outlined), errorText: nameError),
          ),
          const SizedBox(height: 16),
          InkWell(
            onTap: pickDob,
            child: InputDecorator(
              decoration: InputDecoration(labelText: 'Ngày sinh', prefixIcon: const Icon(Icons.cake_outlined), errorText: dobError),
              child: Text(dob == null ? 'Chọn ngày' : formatDate(dob)),
            ),
          ),
          const SizedBox(height: 16),
          FilledButton(onPressed: savingProfile ? null : saveProfile, child: Text(savingProfile ? 'Đang lưu…' : 'Lưu thay đổi')),
        ]),
        const SizedBox(height: 20),

        // --- Bảo mật: đổi mật khẩu (FR-04) — chạm dòng để mở form ngay trong thẻ ---
        sectionTitle('Bảo mật'),
        sectionCard([
          if (me!['mustChangePassword'] == true)
            const Padding(
              padding: EdgeInsets.only(bottom: 8),
              child: Text('Bạn đang dùng mật khẩu tạm do trung tâm cấp. Nên đổi mật khẩu (không bắt buộc).',
                  style: TextStyle(color: Color(0xFFB26A00), fontWeight: FontWeight.w600)),
            ),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.lock_outline, color: primary),
            title: const Text('Đổi mật khẩu'),
            subtitle: const Text('Đổi xong, các máy khác đang đăng nhập sẽ phải đăng nhập lại', style: TextStyle(color: textMuted)),
            trailing: Icon(showPasswordForm ? Icons.expand_less : Icons.expand_more),
            onTap: () => setState(() => showPasswordForm = !showPasswordForm),
          ),
          if (showPasswordForm) ...[const SizedBox(height: 8), ...passwordForm()],
        ]),
        const SizedBox(height: 20),

        // --- Tiện ích (QUY-UOC-CHUNG mục 6): Cài đặt thông báo (F22), Lịch sử đăng nhập (F23);
        //     chỉ người thân có thêm: Lịch sử giao dịch (F27), Yêu cầu hỗ trợ (F30) ---
        sectionTitle('Tiện ích'),
        Card(
          margin: EdgeInsets.zero,
          child: Column(children: [
            ListTile(
              leading: const Icon(Icons.notifications_outlined, color: primary),
              title: const Text('Cài đặt thông báo'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => openScreen(const NotificationSettingsScreen()),
            ),
            ListTile(
              leading: const Icon(Icons.history, color: primary),
              title: const Text('Lịch sử đăng nhập'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => openScreen(const LoginHistoryScreen()),
            ),
            if (me!['role'] == 'FAMILY') ...[
              ListTile(
                leading: const Icon(Icons.receipt_long_outlined, color: primary),
                title: const Text('Lịch sử giao dịch'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => openScreen(const PaymentsScreen()),
              ),
              ListTile(
                leading: const Icon(Icons.support_agent, color: primary),
                title: const Text('Yêu cầu hỗ trợ'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => openScreen(const SupportTicketsScreen()),
              ),
            ],
          ]),
        ),
        const SizedBox(height: 20),

        // --- Đăng xuất (FR-02) ---
        Card(
          margin: EdgeInsets.zero,
          child: ListTile(
            leading: const Icon(Icons.logout, color: danger),
            title: const Text('Đăng xuất', style: TextStyle(color: danger, fontWeight: FontWeight.w600)),
            onTap: logout,
          ),
        ),
        const SizedBox(height: 24),
        const Center(
          child: Text('ElderCare · phiên bản $appVersion', style: TextStyle(color: textMuted)),
        ),
      ],
    );
  }

  // Đầu trang: chữ cái đầu tên, họ tên, số điện thoại, nhãn vai trò
  Widget header() {
    final String name = (me!['fullName'] ?? '').trim();
    final initial = name.isEmpty ? '?' : name.split(' ').last.characters.first.toUpperCase(); // người Việt gọi theo tên cuối
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: const LinearGradient(colors: [primary, primaryStrong]),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(children: [
        CircleAvatar(
          radius: 30,
          backgroundColor: Colors.white,
          child: Text(initial, style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold, color: primary)),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(name.isEmpty ? 'Chưa đặt tên' : name, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.white)),
            Row(children: [
              const Icon(Icons.phone_outlined, size: 16, color: Colors.white70),
              const SizedBox(width: 4),
              Text(me!['phone'], style: const TextStyle(color: Colors.white70, fontSize: 16)),
            ]),
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
              decoration: BoxDecoration(color: Colors.white.withValues(alpha: 0.2), borderRadius: BorderRadius.circular(20)),
              child: Text(roleLabels[me!['role']] ?? me!['role'], style: const TextStyle(color: Colors.white, fontWeight: FontWeight.w600)),
            ),
          ]),
        ),
      ]),
    );
  }

  Widget sectionTitle(String text) => Padding(
        padding: const EdgeInsets.only(left: 4, bottom: 8),
        child: Text(text, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: textMuted)),
      );

  // Mở một màn ở mục "Tiện ích" (F22, F23…)
  void openScreen(Widget screen) {
    Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
  }

  // Thẻ trắng bo góc chứa một nhóm
  Widget sectionCard(List<Widget> children) => Card(
        margin: EdgeInsets.zero,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children),
        ),
      );

  List<Widget> passwordForm() {
    return [
      TextField(
        controller: currentController,
        obscureText: true,
        decoration: InputDecoration(labelText: 'Mật khẩu hiện tại', prefixIcon: const Icon(Icons.lock_outline), errorText: currentError),
      ),
      const SizedBox(height: 16),
      TextField(
        controller: newController,
        obscureText: true,
        decoration: InputDecoration(labelText: 'Mật khẩu mới', prefixIcon: const Icon(Icons.key_outlined), errorText: newError),
      ),
      const SizedBox(height: 16),
      TextField(
        controller: confirmController,
        obscureText: true,
        decoration: InputDecoration(labelText: 'Nhập lại mật khẩu mới', prefixIcon: const Icon(Icons.key_outlined), errorText: confirmError),
      ),
      const SizedBox(height: 16),
      FilledButton(onPressed: savingPassword ? null : changePassword, child: const Text('Đổi mật khẩu')),
    ];
  }
}
