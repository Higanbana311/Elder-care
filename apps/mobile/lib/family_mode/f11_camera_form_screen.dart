// SCR-F11 — Thêm / sửa camera (FR-13).
// API #23 POST /elders/:id/cameras · #24 PUT /cameras/:id · #25 DELETE /cameras/:id
// Khi sửa, địa chỉ RTSP không gửi về app (có mật khẩu camera) → hiện rtsp://••• và nút "Nhập lại".
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

class CameraFormScreen extends StatefulWidget {
  const CameraFormScreen({super.key, required this.elderId, this.camera});

  final String elderId;
  final Map<String, dynamic>? camera; // null = thêm mới

  @override
  State<CameraFormScreen> createState() => _CameraFormScreenState();
}

class _CameraFormScreenState extends State<CameraFormScreen> {
  late final nameController = TextEditingController(text: widget.camera?['name']);
  late final roomController = TextEditingController(text: widget.camera?['roomLocation']);
  final rtspController = TextEditingController();
  late bool enabled = widget.camera?['enabled'] ?? true;
  late bool editRtsp = !isEdit; // sửa: mặc định giữ địa chỉ cũ
  bool loading = false;
  Map<String, String?> errors = {};

  bool get isEdit => widget.camera != null;

  // LUỒNG LƯU (F11):
  // Bước 1: POST (thêm) hoặc PUT (sửa); sửa mà không nhập lại RTSP thì gửi rỗng = giữ địa chỉ cũ
  // Bước 2: về F10 (F10 tự tải lại)
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô · CAMERA_LIMIT → hộp thoại
  Future<void> save() async {
    setState(() {
      loading = true;
      errors = {};
    });
    final body = {
      'name': nameController.text.trim(),
      'roomLocation': roomController.text.trim(),
      'rtspUrl': editRtsp ? rtspController.text.trim() : '',
      'enabled': enabled,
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
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'VALIDATION_ERROR') {
        errors = {for (final f in ['name', 'roomLocation', 'rtspUrl']) f: e.fieldError(f)};
      } else if (e.code == 'CAMERA_LIMIT') {
        await showDialog(
          context: context,
          builder: (_) => AlertDialog(
            title: const Text('Không thêm được camera'),
            content: Text(e.message),
            actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
          ),
        );
      } else {
        showToast(context, e.message);
      }
    }
    if (mounted) setState(() => loading = false);
  }

  Future<void> delete() async {
    final ok = await showDialog<bool>(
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
    if (ok != true) return;
    try {
      await callApi('DELETE', '/cameras/${widget.camera!['id']}');
      if (!mounted) return;
      showToast(context, 'Đã xóa', success: true);
      Navigator.pop(context);
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(isEdit ? 'Sửa camera' : 'Thêm camera')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          TextField(
            controller: nameController,
            maxLength: 50,
            decoration: InputDecoration(labelText: 'Tên *', errorText: errors['name']),
          ),
          const SizedBox(height: 12), // chừa chỗ cho dòng lỗi, không đè nhãn ô dưới
          TextField(
            controller: roomController,
            maxLength: 50,
            decoration: InputDecoration(labelText: 'Vị trí phòng *', hintText: 'Phòng khách', errorText: errors['roomLocation']),
          ),
          const SizedBox(height: 12),
          if (editRtsp)
            TextField(
              controller: rtspController,
              keyboardType: TextInputType.url,
              autocorrect: false,
              decoration: InputDecoration(
                labelText: 'Địa chỉ RTSP *',
                hintText: 'rtsp://user:pass@192.168.1.10:554/stream1',
                errorText: errors['rtspUrl'],
              ),
            )
          else
            InputDecorator(
              decoration: const InputDecoration(labelText: 'Địa chỉ RTSP *'),
              child: Row(
                children: [
                  const Expanded(child: Text('rtsp://•••')),
                  TextButton(onPressed: () => setState(() => editRtsp = true), child: const Text('Nhập lại')),
                ],
              ),
            ),
          const SizedBox(height: 8),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Giám sát'),
            subtitle: const Text('Tắt thì hệ thống không phân tích camera này'),
            value: enabled,
            onChanged: (v) => setState(() => enabled = v),
          ),
          const SizedBox(height: 24),
          FilledButton(
            onPressed: loading ? null : save,
            child: loading
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : const Text('Lưu'),
          ),
          if (isEdit) ...[
            const SizedBox(height: 16),
            OutlinedButton(
              onPressed: loading ? null : delete,
              style: OutlinedButton.styleFrom(foregroundColor: danger, minimumSize: const Size.fromHeight(48)),
              child: const Text('Xóa'),
            ),
          ],
        ],
      ),
    );
  }
}
