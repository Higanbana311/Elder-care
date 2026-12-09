// SCR-F09 — Thêm / sửa hồ sơ y tế (FR-11).
// API #19 POST /elders/:id/medical-records · #20 PUT /medical-records/:id · #21 DELETE /medical-records/:id (multipart)
// Tệp JPG / PNG / PDF ≤ 5 MB: chụp ảnh hoặc chọn tệp; tệp hiện có mở bằng URL có chữ ký (hạn 1 giờ).
import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../shared/api_client.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';
import 'f08_medical_records_screen.dart';

const maxFileBytes = 5 * 1024 * 1024; // V-FILE

class MedicalRecordFormScreen extends StatefulWidget {
  const MedicalRecordFormScreen({super.key, required this.elderId, this.record});

  final String elderId;
  final Map<String, dynamic>? record; // null = thêm mới

  @override
  State<MedicalRecordFormScreen> createState() => _MedicalRecordFormScreenState();
}

class _MedicalRecordFormScreenState extends State<MedicalRecordFormScreen> with SecureScreen {
  late final contentController = TextEditingController(text: widget.record?['medicalHistory']);
  late String? type = widget.record?['type'];
  late String? recordDate = widget.record?['recordDate']; // "YYYY-MM-DD"; trống = hôm nay (backend)
  late Map<String, dynamic>? currentFile = widget.record?['file']; // tệp đang lưu trên server
  List<int>? newBytes; // tệp mới chọn, chưa gửi
  String? newFileName;
  bool loading = false;
  Map<String, String?> errors = {};

  bool get isEdit => widget.record != null;

  Future<void> pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: recordDate != null ? DateTime.parse(recordDate!) : DateTime.now(),
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    if (picked != null) setState(() => recordDate = picked.toIso8601String().substring(0, 10));
  }

  // Nhận bytes + tên tệp đã chọn; quá 5 MB thì báo ngay, không gửi
  void setFile(List<int> bytes, String name) {
    if (bytes.length > maxFileBytes) {
      setState(() => errors = {...errors, 'file': 'Tệp phải là JPG, PNG hoặc PDF và không quá 5 MB'});
      return;
    }
    setState(() {
      newBytes = bytes;
      newFileName = name;
      errors = {...errors, 'file': null};
    });
  }

  Future<void> takePhoto() async {
    // imageQuality nén ảnh camera cho nhẹ (ảnh gốc dễ vượt 5 MB)
    final photo = await ImagePicker().pickImage(source: ImageSource.camera, imageQuality: 80);
    if (photo != null) setFile(await photo.readAsBytes(), photo.name);
  }

  Future<void> chooseFile() async {
    final files = await FilePicker.pickFiles(type: FileType.custom, allowedExtensions: ['jpg', 'jpeg', 'png', 'pdf']);
    if (files.isNotEmpty) setFile(await files.first.readAsBytes(), files.first.name);
  }

  Future<void> openCurrentFile() async {
    final ok = await launchUrl(Uri.parse(currentFile!['url']), mode: LaunchMode.externalApplication);
    if (!ok && mounted) showToast(context, 'Không mở được tệp');
  }

  // Tệp mới → phần multipart; backend nhận loại tệp theo contentType (V-FILE)
  MultipartFile buildFile() {
    final ext = newFileName!.split('.').last.toLowerCase();
    final mime = ext == 'pdf' ? DioMediaType('application', 'pdf') : DioMediaType('image', ext == 'png' ? 'png' : 'jpeg');
    return MultipartFile.fromBytes(newBytes!, filename: newFileName, contentType: mime);
  }

  // LUỒNG LƯU (F09):
  // Bước 1: gửi multipart lên backend → POST (thêm) hoặc PUT (sửa); bỏ tệp cũ → removeFile=true
  // Bước 2: về F08 (F08 tự tải lại)
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô
  Future<void> save() async {
    setState(() {
      loading = true;
      errors = {};
    });
    final form = FormData.fromMap({
      'type': type ?? '',
      'medicalHistory': contentController.text.trim(),
      'recordDate': recordDate ?? '',
      if (newBytes != null) 'file': buildFile(),
      if (isEdit && newBytes == null && currentFile == null && widget.record!['file'] != null) 'removeFile': 'true',
    });
    try {
      if (isEdit) {
        await callApi('PUT', '/medical-records/${widget.record!['id']}', form);
      } else {
        await callApi('POST', '/elders/${widget.elderId}/medical-records', form);
      }
      if (!mounted) return;
      showToast(context, 'Đã lưu', success: true);
      Navigator.pop(context);
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'VALIDATION_ERROR') {
        errors = {for (final f in ['type', 'medicalHistory', 'recordDate', 'file']) f: e.fieldError(f)};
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
        title: const Text('Xóa hồ sơ y tế'),
        content: const Text('Xóa mục này và tệp đính kèm?'),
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
      await callApi('DELETE', '/medical-records/${widget.record!['id']}');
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
      appBar: AppBar(title: Text(isEdit ? 'Sửa hồ sơ y tế' : 'Thêm hồ sơ y tế')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          DropdownButtonFormField<String>(
            initialValue: type,
            decoration: InputDecoration(labelText: 'Loại *', errorText: errors['type']),
            items: [for (final t in medicalTypeLabels.entries) DropdownMenuItem(value: t.key, child: Text(t.value))],
            onChanged: (v) => setState(() => type = v),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: contentController,
            maxLines: 5,
            maxLength: 1000,
            decoration: InputDecoration(labelText: 'Nội dung *', errorText: errors['medicalHistory']),
          ),
          const SizedBox(height: 8),
          InkWell(
            onTap: pickDate,
            child: InputDecorator(
              decoration: InputDecoration(labelText: 'Ngày ghi nhận', errorText: errors['recordDate']),
              child: Text(recordDate == null ? 'Hôm nay' : formatDate(recordDate)),
            ),
          ),
          const SizedBox(height: 16),
          InputDecorator(
            decoration: InputDecoration(labelText: 'Tệp đính kèm (JPG, PNG, PDF ≤ 5 MB)', errorText: errors['file']),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (newFileName != null)
                  Row(
                    children: [
                      const Icon(Icons.attach_file),
                      Expanded(child: Text(newFileName!, overflow: TextOverflow.ellipsis)),
                      IconButton(
                        tooltip: 'Bỏ tệp',
                        icon: const Icon(Icons.close),
                        onPressed: () => setState(() {
                          newBytes = null;
                          newFileName = null;
                        }),
                      ),
                    ],
                  )
                else if (currentFile != null)
                  Row(
                    children: [
                      const Icon(Icons.attach_file),
                      Expanded(
                        child: TextButton(
                          onPressed: openCurrentFile,
                          style: TextButton.styleFrom(alignment: Alignment.centerLeft),
                          child: Text(currentFile!['originalName'] ?? 'Xem tệp', overflow: TextOverflow.ellipsis),
                        ),
                      ),
                      IconButton(
                        tooltip: 'Bỏ tệp',
                        icon: const Icon(Icons.close),
                        onPressed: () => setState(() => currentFile = null),
                      ),
                    ],
                  )
                else
                  const Text('Chưa có tệp', style: TextStyle(color: textMuted)),
                Wrap(
                  spacing: 8,
                  children: [
                    TextButton.icon(onPressed: takePhoto, icon: const Icon(Icons.photo_camera), label: const Text('Chụp ảnh')),
                    TextButton.icon(onPressed: chooseFile, icon: const Icon(Icons.folder_open), label: const Text('Chọn tệp')),
                  ],
                ),
              ],
            ),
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
