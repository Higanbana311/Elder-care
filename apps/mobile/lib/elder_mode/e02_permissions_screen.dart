// SCR-E02 — Kiểm tra quyền (FR-12, FR-31, FR-32). Vào khi: vừa gắn máy (E01) hoặc chạm banner thiếu quyền ở E03.
//
// Màn này chạy trên điện thoại NGƯỜI CAO TUỔI. Là bước cuối của việc gắn máy:
//   F07 (máy người thân) hiện mã QR → E01 (máy NCT) quét mã → E02 (máy NCT) xin quyền → E03.
// Màn này không gọi máy chủ, chỉ hỏi quyền của điện thoại.
//
// 4 mục chữ to, mỗi mục ✔ hoặc nút "Cho phép": Vị trí (SOS), Thông báo, Bluetooth (vòng tay), Chạy nền (bỏ tối ưu pin).
//
// LUỒNG:
// Bước 1: mở màn → kiểm tra 4 mục, mục nào có rồi thì hiện ✔.
// Bước 2: bấm "Cho phép" → điện thoại hiện hộp hỏi quyền → kiểm tra lại.
// Bước 3: xin mà vẫn chưa được (đã từ chối, Android không hỏi lại nữa) → nút đổi thành "Mở cài đặt";
//         quay lại app thì kiểm tra lại.
// Bước 4: nút "Xong" bật khi Vị trí + Thông báo đã ✔ → E03 (E03 gửi push token #44 và nối vòng tay).
import 'package:flutter/material.dart';
// permission_handler: thư viện hỏi / kiểm tra quyền của điện thoại (vị trí, thông báo…)
import 'package:permission_handler/permission_handler.dart';

import '../shared/theme.dart';
import 'e03_elder_home.dart';

// ---------- Danh sách quyền cần xin ----------

// Mỗi mục: tên, lý do, các quyền cần, có bắt buộc để bấm Xong không
const _permissionItems = [
  (title: 'Vị trí', reason: 'Gửi vị trí khi bấm SOS', permissions: [Permission.locationWhenInUse], isRequired: true),
  (
    title: 'Thông báo',
    reason: 'Báo khi người hỗ trợ đang đến',
    permissions: [Permission.notification],
    isRequired: true,
  ),
  (
    title: 'Bluetooth',
    reason: 'Kết nối vòng tay',
    permissions: [Permission.bluetoothScan, Permission.bluetoothConnect],
    isRequired: false,
  ),
  (
    title: 'Chạy nền',
    reason: 'Giữ kết nối vòng tay khi tắt màn hình',
    permissions: [Permission.ignoreBatteryOptimizations],
    isRequired: false,
  ),
];

// true khi TẤT CẢ quyền trong danh sách đều đã được cho phép
Future<bool> _isAllGranted(List<Permission> permissions) async {
  for (final permission in permissions) {
    if (!await permission.isGranted) return false;
  }
  return true;
}

// Dùng ở E03: thiếu quyền bắt buộc → hiện banner "Điện thoại chưa đủ quyền"
Future<bool> missingRequiredPermissions() async {
  for (final item in _permissionItems) {
    if (item.isRequired && !await _isAllGranted(item.permissions)) return true;
  }
  return false;
}

// StatefulWidget = màn hình có dữ liệu thay đổi (mục nào đã có quyền…).
// Phần dữ liệu và giao diện nằm ở lớp State bên dưới.
class PermissionsScreen extends StatefulWidget {
  const PermissionsScreen({super.key});

  @override
  State<PermissionsScreen> createState() => _PermissionsScreenState();
}

// WidgetsBindingObserver: cho màn biết khi app bị ẩn / hiện lại (vd. đi Cài đặt rồi quay về)
class _PermissionsScreenState extends State<PermissionsScreen> with WidgetsBindingObserver {
  // ---------- Trạng thái của màn hình ----------
  List<bool>? isItemGranted; // mục thứ i đã có quyền chưa, theo thứ tự _permissionItems; null = đang kiểm tra
  final askedButDenied = <int>{}; // số thứ tự các mục đã xin mà chưa được → lần sau mở Cài đặt

  // true khi mọi mục bắt buộc đã có quyền (còn đang kiểm tra thì false)
  bool get canFinish {
    final granted = isItemGranted;
    if (granted == null) return false;
    for (var i = 0; i < _permissionItems.length; i++) {
      if (_permissionItems[i].isRequired && !granted[i]) return false;
    }
    return true;
  }

  // initState chạy 1 lần khi màn vừa mở: đăng ký theo dõi app ẩn/hiện, rồi kiểm tra quyền
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    checkAllPermissions();
  }

  // dispose chạy khi màn bị đóng: bỏ theo dõi
  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  // Quay lại từ trang Cài đặt → kiểm tra lại
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) checkAllPermissions();
  }

  // ---------- Kiểm tra / xin quyền ----------

  // Kiểm tra lần lượt từng mục rồi vẽ lại. async/await: chờ điện thoại trả lời mà không làm đứng màn.
  Future<void> checkAllPermissions() async {
    final result = [for (final item in _permissionItems) await _isAllGranted(item.permissions)];
    // mounted = màn còn mở; setState = đổi dữ liệu rồi vẽ lại màn
    if (mounted) setState(() => isItemGranted = result);
  }

  // Bấm nút ở mục thứ [index]: lần đầu thì hỏi quyền, đã bị từ chối thì mở Cài đặt
  Future<void> requestItem(int index) async {
    if (askedButDenied.contains(index)) {
      await openAppSettings();
      return; // kiểm tra lại khi người dùng quay về app (resumed)
    }
    await _permissionItems[index].permissions.request(); // điện thoại hiện hộp hỏi quyền
    await checkAllPermissions();
    if (mounted && isItemGranted?[index] == false) setState(() => askedButDenied.add(index));
  }

  // ---------- Giao diện ----------

  // Bọc màn bằng giao diện chữ to cho NCT (elderTheme)
  @override
  Widget build(BuildContext context) => Theme(
    data: elderTheme,
    child: Builder(builder: buildScreen),
  );

  // Vẽ cả màn: tiêu đề, danh sách quyền, nút Xong
  Widget buildScreen(BuildContext context) {
    final granted = isItemGranted;
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              const SizedBox(height: 16),
              const Text(
                'Cho phép ứng dụng dùng',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 28, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 24),
              // Danh sách cuộn được: chữ 24sp + nút 96dp không vừa màn nhỏ; nút Xong luôn ở dưới
              Expanded(
                child: ListView(
                  children: [
                    if (granted != null)
                      for (var i = 0; i < _permissionItems.length; i++) buildPermissionRow(i, granted[i]),
                  ],
                ),
              ),
              const SizedBox(height: 12),
              buildDoneButton(context),
            ],
          ),
        ),
      ),
    );
  }

  // Một dòng: tên + lý do bên trái, bên phải là ✔ (đã có) hoặc nút xin quyền
  Widget buildPermissionRow(int index, bool isGranted) {
    final item = _permissionItems[index];
    return Padding(
      padding: const EdgeInsets.only(bottom: 20),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(item.title, style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold)),
                Text(item.reason, style: const TextStyle(fontSize: 24, color: textElder)),
              ],
            ),
          ),
          if (isGranted)
            const Icon(Icons.check_circle, color: primaryStrong, size: 48, semanticLabel: 'Đã cho phép')
          else
            buildAllowButton(index),
        ],
      ),
    );
  }

  // Nút "Cho phép" (lần đầu) hoặc "Mở cài đặt" (đã bị từ chối)
  Widget buildAllowButton(int index) {
    return FilledButton(
      onPressed: () => requestItem(index),
      // theme đặt rộng tối thiểu = vô hạn → trong Row phải ghi đè, không thì cả danh sách không vẽ được
      style: FilledButton.styleFrom(minimumSize: const Size(0, 56)),
      child: Text(askedButDenied.contains(index) ? 'Mở cài đặt' : 'Cho phép', style: const TextStyle(fontSize: 24)),
    );
  }

  // Nút "Xong" to ở dưới: chỉ bấm được khi đủ quyền bắt buộc (onPressed = null → nút mờ).
  // Navigator = bộ chuyển màn. pushAndRemoveUntil: mở E03 và xóa hết các màn cũ.
  Widget buildDoneButton(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: 96, // SRS: nút chính chế độ NCT ≥ 96dp
      child: FilledButton(
        onPressed: canFinish
            ? () =>
                  Navigator.of(context)
                      .pushAndRemoveUntil(MaterialPageRoute(builder: (_) => const ElderHome()), (r) => false)
            : null,
        child: const Text('Xong', style: TextStyle(fontSize: 28)),
      ),
    );
  }
}
