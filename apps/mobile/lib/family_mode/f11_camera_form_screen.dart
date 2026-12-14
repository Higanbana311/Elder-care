// SCR-F11 — Thêm / sửa camera (FR-13).
// API #23 POST /elders/:id/cameras · #24 PUT /cameras/:id · #25 DELETE /cameras/:id
//
// Hai loại camera (chọn lúc thêm, không đổi được khi sửa):
//   - Camera Imou (Wi-Fi): người nhà KHÔNG cần biết RTSP. Quét mã dưới đáy camera → điền số serial + mã thiết bị
//     (Safety Code) → máy chủ gắn camera vào tài khoản ElderCare trên cloud Imou; camera ở mạng nào cũng được.
//     Mã thiết bị chỉ dùng để gắn, không lưu. Serial không đổi được khi sửa (đã gắn cloud).
//   - Camera khác (RTSP): như cũ, camera phải cùng mạng với máy chủ. Khi sửa, địa chỉ RTSP không gửi về app
//     (có mật khẩu camera) → hiện rtsp://••• và nút "Nhập lại".
// Mọi camera có số serial in trên tem (mã quản lí, không trùng).
//
// Mở từ: F10 (danh sách camera) → "Thêm camera" (thêm mới) hoặc chạm một camera (sửa).
// Luồng chính:
//   Bước 1: Chọn loại camera (chỉ khi thêm) → quét mã / nhập serial (+ mã thiết bị hoặc RTSP), tên, vị trí phòng.
//   Bước 2: Bấm "Lưu" → máy chủ kiểm và (Imou) gắn camera trên cloud. Thành công → "Đã lưu", về F10.
//   Bước 3: Máy chủ báo sai ô nào → chữ đỏ dưới ô đó (vd camera còn trong Imou Life, sai mã thiết bị).
//           Đã đủ số camera → hộp thoại. Lỗi khác → thông báo.
//   Khi sửa: có nút "Xóa" → hỏi lại → xóa (Imou: gỡ khỏi tài khoản ElderCare) → về F10.
import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

// Loại camera → nhãn
const cameraProviderLabels = {'IMOU': 'Camera Imou (Wi-Fi)', 'RTSP': 'Camera khác (RTSP)'};

/// Đọc mã QR dưới đáy camera Imou → (serial, mã thiết bị). Tem thường có dạng "SN:B5EC4CJPBV71C56,DT:IPC-TA32CP-L,SC:L2ABCDEF"
/// (có thể có ngoặc {} hoặc xuống dòng); chỉ có một chuỗi chữ / số thì coi là serial. Không đọc được → (null, null).
(String?, String?) parseCameraQr(String raw) {
  String? pick(String key) =>
      RegExp('(?:^|[^A-Za-z])$key\\s*[:=]\\s*([A-Za-z0-9-]+)', caseSensitive: false).firstMatch(raw)?.group(1);
  final serial = pick('SN');
  if (serial != null) return (serial.toUpperCase(), pick('SC'));
  final plain = raw.replaceAll(RegExp(r'\s'), '').toUpperCase();
  return RegExp(r'^[A-Z0-9-]{6,32}$').hasMatch(plain) ? (plain, null) : (null, null);
}

class CameraFormScreen extends StatefulWidget {
  const CameraFormScreen({super.key, required this.elderId, this.camera});

  final String elderId; // id người cao tuổi sở hữu camera
  final Map<String, dynamic>? camera; // null = thêm mới

  @override
  State<CameraFormScreen> createState() => _CameraFormScreenState();
}

class _CameraFormScreenState extends State<CameraFormScreen> {
  // ---------- Trạng thái của màn hình ----------
  late String provider = widget.camera?['provider'] ?? 'IMOU'; // thêm mới: mặc định Imou (không cần RTSP)
  late final serialController = TextEditingController(text: widget.camera?['serial']); // số serial in trên tem
  final codeController = TextEditingController(); // mã thiết bị (Safety Code) — chỉ khi thêm camera Imou
  late final nameController = TextEditingController(text: widget.camera?['name']);
  late final roomController = TextEditingController(text: widget.camera?['roomLocation']);
  final rtspController = TextEditingController(); // luôn trống lúc mở
  late bool monitoringEnabled = widget.camera?['enabled'] ?? true; // thêm mới mặc định bật
  late bool showRtspInput = !isEdit; // sửa: mặc định giữ địa chỉ RTSP cũ (ẩn ô)
  bool saving = false;
  Map<String, String?> fieldErrors = {}; // câu lỗi dưới từng ô

  bool get isEdit => widget.camera != null;
  bool get isImou => provider == 'IMOU';
  bool get serialLocked => isEdit && isImou && (widget.camera?['serial'] ?? '') != ''; // Imou đã gắn cloud

  @override
  void dispose() {
    for (final c in [serialController, codeController, nameController, roomController, rtspController]) {
      c.dispose();
    }
    super.dispose();
  }

  // ---------- Quét mã dưới đáy camera ----------
  Future<void> scanLabel() async {
    final raw = await Navigator.push<String>(context, MaterialPageRoute(builder: (_) => const _ScanLabelScreen()));
    if (raw == null || !mounted) return;
    final (serial, code) = parseCameraQr(raw);
    if (serial == null) return showToast(context, 'Không đọc được số serial từ mã này. Hãy nhập tay.');
    setState(() {
      serialController.text = serial;
      if (code != null) codeController.text = code;
      fieldErrors = {...fieldErrors, 'serial': null, if (code != null) 'deviceCode': null};
    });
    showToast(context, code != null ? 'Đã điền số serial và mã thiết bị' : 'Đã điền số serial — hãy nhập mã thiết bị in trên tem', success: true);
  }

  // ---------- Gọi máy chủ ----------

  // LUỒNG LƯU (F11):
  // Bước 1: POST (thêm, có provider) hoặc PUT (sửa); RTSP sửa mà không nhập lại thì gửi rỗng = giữ địa chỉ cũ
  // Bước 2: về F10 (F10 tự tải lại)
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô · CAMERA_LIMIT → hộp thoại
  Future<void> saveCamera() async {
    setState(() {
      saving = true;
      fieldErrors = {};
    });
    final body = {
      if (!isEdit) 'provider': provider,
      'serial': serialController.text.trim(),
      if (!isEdit && isImou) 'deviceCode': codeController.text.trim(),
      'name': nameController.text.trim(),
      'roomLocation': roomController.text.trim(),
      if (!isImou) 'rtspUrl': showRtspInput ? rtspController.text.trim() : '',
      'enabled': monitoringEnabled,
    };
    try {
      if (isEdit) {
        await callApi('PUT', '/cameras/${widget.camera!['id']}', body);
      } else {
        await callApi('POST', '/elders/${widget.elderId}/cameras', body);
      }
      if (!mounted) return;
      showToast(context, 'Đã lưu', success: true);
      Navigator.pop(context);
    } on ApiError catch (apiError) {
      if (!mounted) return;
      if (apiError.code == 'VALIDATION_ERROR') {
        const fields = ['provider', 'serial', 'deviceCode', 'name', 'roomLocation', 'rtspUrl'];
        fieldErrors = {for (final field in fields) field: apiError.fieldError(field)};
        if (fieldErrors['provider'] != null) showToast(context, fieldErrors['provider']!);
      } else if (apiError.code == 'CAMERA_LIMIT') {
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

  // Hỏi lại rồi xóa camera (chỉ khi sửa). Camera Imou được gỡ khỏi tài khoản ElderCare → thêm lại vào Imou Life được.
  Future<void> deleteCamera() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Xóa camera'),
        content: Text(
          'Xóa camera "${widget.camera!['name']}"? Trung tâm sẽ không theo dõi được phòng này nữa.'
          '${isImou ? '\nCamera được gỡ khỏi ElderCare, bạn có thể thêm lại vào app Imou Life.' : ''}',
        ),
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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(isEdit ? 'Sửa camera' : 'Thêm camera')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          buildProviderChoice(),
          const SizedBox(height: 16),
          if (isImou && !isEdit) ...[buildImouGuide(), const SizedBox(height: 16)],
          if (isImou && !isEdit) ...[buildScanButton(), const SizedBox(height: 16)],
          buildSerialField(),
          const SizedBox(height: 12),
          if (isImou && !isEdit) ...[buildCodeField(), const SizedBox(height: 12)],
          buildNameField(),
          const SizedBox(height: 12), // chừa chỗ cho dòng lỗi
          buildRoomField(),
          const SizedBox(height: 12),
          if (!isImou) ...[buildRtspField(), const SizedBox(height: 8)],
          buildMonitoringSwitch(),
          const SizedBox(height: 24),
          buildSaveButton(),
          if (isEdit) ...[const SizedBox(height: 16), buildDeleteButton()],
        ],
      ),
    );
  }

  // Loại camera: chọn khi thêm; khi sửa chỉ hiện (không đổi được)
  Widget buildProviderChoice() {
    if (isEdit) {
      return InputDecorator(
        decoration: const InputDecoration(labelText: 'Loại camera'),
        child: Text(cameraProviderLabels[provider] ?? provider),
      );
    }
    return SegmentedButton<String>(
      segments: const [
        ButtonSegment(value: 'IMOU', label: Text('Camera Imou'), icon: Icon(Icons.wifi)),
        ButtonSegment(value: 'RTSP', label: Text('Camera khác'), icon: Icon(Icons.videocam_outlined)),
      ],
      selected: {provider},
      onSelectionChanged: saving ? null : (s) => setState(() => provider = s.first),
    );
  }

  // Hướng dẫn ngắn trước khi thêm camera Imou
  Widget buildImouGuide() {
    return Card(
      color: const Color(0xFFE8F4F4),
      child: const Padding(
        padding: EdgeInsets.all(16),
        child: Text(
          'Trước khi thêm:\n'
          '1. Camera đã kết nối Wi-Fi nhà (cài bằng app Imou Life, đèn xanh đứng).\n'
          '2. Xóa camera khỏi app Imou Life (camera vẫn giữ Wi-Fi).\n'
          '3. Quét mã in dưới đáy camera.\n'
          'Camera ở mạng nào cũng được, không cần địa chỉ RTSP.',
        ),
      ),
    );
  }

  Widget buildScanButton() {
    return OutlinedButton.icon(
      onPressed: saving ? null : scanLabel,
      icon: const Icon(Icons.qr_code_scanner),
      label: const Text('Quét mã dưới đáy camera'),
      style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(48)),
    );
  }

  // Số serial (S/N) in trên tem — Imou đã gắn thì không sửa được
  Widget buildSerialField() {
    return TextField(
      controller: serialController,
      enabled: !serialLocked,
      maxLength: 32,
      textCapitalization: TextCapitalization.characters,
      autocorrect: false,
      decoration: InputDecoration(
        labelText: 'Số serial (S/N) *',
        hintText: 'In trên tem dưới đáy camera',
        helperText: serialLocked ? 'Không đổi được số serial của camera Imou. Muốn đổi, hãy xóa và thêm lại.' : null,
        errorText: fieldErrors['serial'],
        errorMaxLines: 3,
      ),
    );
  }

  // Mã thiết bị (Safety Code) — chỉ khi thêm camera Imou; dùng để gắn, không lưu
  Widget buildCodeField() {
    return TextField(
      controller: codeController,
      textCapitalization: TextCapitalization.characters,
      autocorrect: false,
      decoration: InputDecoration(
        labelText: 'Mã thiết bị (Safety Code) *',
        hintText: 'In trên tem, cạnh số serial',
        errorText: fieldErrors['deviceCode'],
        errorMaxLines: 3,
      ),
    );
  }

  Widget buildNameField() {
    return TextField(
      controller: nameController,
      maxLength: 50,
      decoration: InputDecoration(labelText: 'Tên *', hintText: 'Camera phòng ngủ', errorText: fieldErrors['name']),
    );
  }

  Widget buildRoomField() {
    return TextField(
      controller: roomController,
      maxLength: 50,
      decoration: InputDecoration(labelText: 'Vị trí phòng *', hintText: 'Phòng khách', errorText: fieldErrors['roomLocation']),
    );
  }

  // Ô địa chỉ RTSP (chỉ camera khác): ô nhập thật, hoặc (khi sửa) dòng "rtsp://•••" + nút "Nhập lại".
  Widget buildRtspField() {
    if (showRtspInput) {
      return TextField(
        controller: rtspController,
        keyboardType: TextInputType.url,
        autocorrect: false,
        decoration: InputDecoration(
          labelText: 'Địa chỉ RTSP *',
          hintText: 'rtsp://user:pass@192.168.1.10:554/stream1',
          helperText: 'Camera phải cùng mạng với máy chủ ElderCare',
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

  Widget buildMonitoringSwitch() {
    return SwitchListTile(
      contentPadding: EdgeInsets.zero,
      title: const Text('Giám sát'),
      subtitle: const Text('Tắt thì hệ thống không phân tích camera này'),
      value: monitoringEnabled,
      onChanged: (value) => setState(() => monitoringEnabled = value),
    );
  }

  // Nút "Lưu": camera Imou cần vài giây để gắn trên cloud → ghi rõ đang làm gì
  Widget buildSaveButton() {
    return FilledButton(
      onPressed: saving ? null : saveCamera,
      child: saving
          ? Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)),
                if (isImou && !isEdit) ...[const SizedBox(width: 12), const Text('Đang kết nối camera…')],
              ],
            )
          : const Text('Lưu'),
    );
  }

  Widget buildDeleteButton() {
    return OutlinedButton(
      onPressed: saving ? null : deleteCamera,
      style: OutlinedButton.styleFrom(foregroundColor: danger, minimumSize: const Size.fromHeight(48)),
      child: const Text('Xóa'),
    );
  }
}

// Màn quét mã dưới đáy camera: trả về chuỗi đầu tiên đọc được
class _ScanLabelScreen extends StatefulWidget {
  const _ScanLabelScreen();

  @override
  State<_ScanLabelScreen> createState() => _ScanLabelScreenState();
}

class _ScanLabelScreenState extends State<_ScanLabelScreen> {
  bool done = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Quét mã dưới đáy camera')),
      body: MobileScanner(
        onDetect: (capture) {
          final text = capture.barcodes.isEmpty ? null : capture.barcodes.first.rawValue?.trim();
          if (done || text == null || text.isEmpty) return;
          done = true;
          Navigator.pop(context, text);
        },
      ),
    );
  }
}
