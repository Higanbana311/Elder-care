// SCR-F11 — Thêm / sửa camera (FR-13).
// API #23 POST /elders/:id/cameras · #24 PUT /cameras/:id · #25 DELETE /cameras/:id
// Khi sửa, địa chỉ RTSP không gửi về app (có mật khẩu camera) → hiện rtsp://••• và nút "Nhập lại".
//
// Mở từ: F10 (danh sách camera) → bấm "+" / "Thêm camera" (thêm mới) hoặc chạm một camera (sửa).
// Gọi máy chủ:
//   - POST   /elders/:id/cameras → thêm camera
//   - PUT    /cameras/:id        → sửa camera
//   - DELETE /cameras/:id        → xóa camera (chỉ khi sửa)
//
// Luồng chính:
//   Bước 1: Nhập tên, vị trí phòng, địa chỉ RTSP; bật / tắt "Giám sát".
//   Bước 2: Bấm "Lưu" → gửi lên máy chủ. Thành công → báo "Đã lưu" và quay về F10.
//   Bước 3: Máy chủ báo sai ô nào → hiện chữ đỏ dưới ô đó. Đã đủ số camera → hộp thoại báo. Lỗi khác → thông báo.
//   Khi sửa: có thêm nút "Xóa" → hỏi lại → xóa → quay về F10.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

class CameraFormScreen extends StatefulWidget {
  const CameraFormScreen({super.key, required this.elderId, this.camera});

  final String elderId; // id người cao tuổi sở hữu camera
  final Map<String, dynamic>? camera; // null = thêm mới

  @override
  State<CameraFormScreen> createState() => _CameraFormScreenState();
}

class _CameraFormScreenState extends State<CameraFormScreen> {
  // ---------- Trạng thái của màn hình ----------
  // "late": giá trị được tính lúc dùng lần đầu, khi đó mới đọc được widget.camera.
  late final nameController = TextEditingController(text: widget.camera?['name']); // chữ trong ô "Tên"
  late final roomController = TextEditingController(text: widget.camera?['roomLocation']); // chữ trong ô "Vị trí phòng"
  final rtspController = TextEditingController(); // chữ trong ô "Địa chỉ RTSP" (luôn trống lúc mở)
  late bool monitoringEnabled = widget.camera?['enabled'] ?? true; // công tắc "Giám sát"; thêm mới mặc định bật
  late bool showRtspInput = !isEdit; // true = hiện ô nhập RTSP; sửa: mặc định giữ địa chỉ cũ (ẩn ô)
  bool saving = false; // true = đang lưu (nút hiện vòng xoay, khóa nút Lưu và Xóa)
  Map<String, String?> fieldErrors = {}; // câu lỗi dưới từng ô, vd {'name': 'Vui lòng nhập tên'}

  bool get isEdit => widget.camera != null; // true = đang sửa, false = đang thêm mới

  // ---------- Gọi máy chủ ----------

  // LUỒNG LƯU (F11):
  // Bước 1: POST (thêm) hoặc PUT (sửa); sửa mà không nhập lại RTSP thì gửi rỗng = giữ địa chỉ cũ
  // Bước 2: về F10 (F10 tự tải lại)
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô · CAMERA_LIMIT → hộp thoại
  // async/await: chờ máy chủ trả lời mà không làm đứng app.
  Future<void> saveCamera() async {
    // setState: đổi dữ liệu rồi báo Flutter vẽ lại màn hình.
    setState(() {
      saving = true;
      fieldErrors = {};
    });
    final body = {
      'name': nameController.text.trim(),
      'roomLocation': roomController.text.trim(),
      'rtspUrl': showRtspInput ? rtspController.text.trim() : '',
      'enabled': monitoringEnabled,
    };
    // try / on ApiError catch: nếu máy chủ báo lỗi thì nhảy vào nhánh catch.
    try {
      if (isEdit) {
        await callApi('PUT', '/cameras/${widget.camera!['id']}', body);
      } else {
        await callApi('POST', '/elders/${widget.elderId}/cameras', body);
      }
      // mounted: màn hình còn đang mở không (người dùng có thể đã thoát trong lúc chờ).
      if (!mounted) return;
      showToast(context, 'Đã lưu', success: true);
      // Navigator.pop: đóng màn này, quay về màn trước (F10).
      Navigator.pop(context);
    } on ApiError catch (apiError) {
      if (!mounted) return;
      if (apiError.code == 'VALIDATION_ERROR') {
        fieldErrors = {for (final field in ['name', 'roomLocation', 'rtspUrl']) field: apiError.fieldError(field)};
      } else if (apiError.code == 'CAMERA_LIMIT') {
        // showDialog: hiện hộp thoại; await chờ người dùng đóng hộp thoại.
        await showDialog(
          context: context,
          builder: (_) => AlertDialog(
            title: const Text('Không thêm được camera'),
            content: Text(apiError.message),
            actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
          ),
        );
      } else {
        showToast(context, apiError.message);
      }
    }
    if (mounted) setState(() => saving = false);
  }

  // Hỏi lại rồi xóa camera. Chạy khi bấm "Xóa" (chỉ có khi đang sửa).
  // Hộp thoại trả về true (Xóa) / false (Hủy).
  Future<void> deleteCamera() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Xóa camera'),
        content: Text('Xóa camera "${widget.camera!['name']}"? Trung tâm sẽ không theo dõi được phòng này nữa.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: danger),
            child: const Text('Xóa'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await callApi('DELETE', '/cameras/${widget.camera!['id']}');
      if (!mounted) return;
      showToast(context, 'Đã xóa', success: true);
      Navigator.pop(context);
    } on ApiError catch (apiError) {
      if (mounted) showToast(context, apiError.message);
    }
  }

  // ---------- Giao diện ----------

  // Khung màn hình: tiêu đề + các ô nhập xếp từ trên xuống.
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(isEdit ? 'Sửa camera' : 'Thêm camera')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          buildNameField(),
          const SizedBox(height: 12), // chừa chỗ cho dòng lỗi, không đè nhãn ô dưới
          buildRoomField(),
          const SizedBox(height: 12),
          buildRtspField(),
          const SizedBox(height: 8),
          buildMonitoringSwitch(),
          const SizedBox(height: 24),
          buildSaveButton(),
          if (isEdit) ...[
            const SizedBox(height: 16),
            buildDeleteButton(),
          ],
        ],
      ),
    );
  }

  // Ô nhập tên camera (tối đa 50 ký tự).
  Widget buildNameField() {
    return TextField(
      controller: nameController,
      maxLength: 50,
      decoration: InputDecoration(labelText: 'Tên *', errorText: fieldErrors['name']),
    );
  }

  // Ô nhập vị trí phòng (tối đa 50 ký tự).
  Widget buildRoomField() {
    return TextField(
      controller: roomController,
      maxLength: 50,
      decoration: InputDecoration(labelText: 'Vị trí phòng *', hintText: 'Phòng khách', errorText: fieldErrors['roomLocation']),
    );
  }

  // Ô địa chỉ RTSP: ô nhập thật, hoặc (khi sửa) dòng "rtsp://•••" + nút "Nhập lại" để hiện ô nhập.
  Widget buildRtspField() {
    if (showRtspInput) {
      return TextField(
        controller: rtspController,
        keyboardType: TextInputType.url,
        autocorrect: false,
        decoration: InputDecoration(
          labelText: 'Địa chỉ RTSP *',
          hintText: 'rtsp://user:pass@192.168.1.10:554/stream1',
          errorText: fieldErrors['rtspUrl'],
        ),
      );
    }
    return InputDecorator(
      decoration: const InputDecoration(labelText: 'Địa chỉ RTSP *'),
      child: Row(
        children: [
          const Expanded(child: Text('rtsp://•••')),
          TextButton(onPressed: () => setState(() => showRtspInput = true), child: const Text('Nhập lại')),
        ],
      ),
    );
  }

  // Công tắc "Giám sát": tắt thì hệ thống không phân tích camera này.
  Widget buildMonitoringSwitch() {
    return SwitchListTile(
      contentPadding: EdgeInsets.zero,
      title: const Text('Giám sát'),
      subtitle: const Text('Tắt thì hệ thống không phân tích camera này'),
      value: monitoringEnabled,
      onChanged: (value) => setState(() => monitoringEnabled = value),
    );
  }

  // Nút "Lưu": khi đang lưu thì khóa nút và hiện vòng xoay.
  Widget buildSaveButton() {
    return FilledButton(
      onPressed: saving ? null : saveCamera,
      child: saving
          ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
          : const Text('Lưu'),
    );
  }

  // Nút "Xóa" màu đỏ (chỉ hiện khi đang sửa).
  Widget buildDeleteButton() {
    return OutlinedButton(
      onPressed: saving ? null : deleteCamera,
      style: OutlinedButton.styleFrom(foregroundColor: danger, minimumSize: const Size.fromHeight(48)),
      child: const Text('Xóa'),
    );
  }
}
