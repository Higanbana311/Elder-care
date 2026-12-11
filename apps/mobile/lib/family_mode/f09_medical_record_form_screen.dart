// SCR-F09 — Thêm / sửa hồ sơ y tế (FR-11).
// API #19 POST /elders/:id/medical-records · #20 PUT /medical-records/:id · #21 DELETE /medical-records/:id (multipart)
// Tệp JPG / PNG / PDF ≤ 5 MB: chụp ảnh hoặc chọn tệp; tệp hiện có mở bằng URL có chữ ký (hạn 1 giờ).
//
// Mở từ: F08 (danh sách hồ sơ y tế) → bấm "+" / "Thêm" (thêm mới) hoặc chạm một mục (sửa).
// Gọi máy chủ:
//   - POST   /elders/:id/medical-records  → thêm hồ sơ (gửi kèm tệp nếu có)
//   - PUT    /medical-records/:id         → sửa hồ sơ (gửi kèm tệp nếu có)
//   - DELETE /medical-records/:id         → xóa hồ sơ (chỉ khi sửa)
//
// Luồng chính:
//   Bước 1: Chọn loại, nhập nội dung, chọn ngày ghi nhận (bỏ trống = hôm nay).
//   Bước 2: (Tùy chọn) chụp ảnh hoặc chọn tệp. Tệp quá 5 MB → báo lỗi ngay, không nhận.
//   Bước 3: Bấm "Lưu" → gửi lên máy chủ. Thành công → báo "Đã lưu" và quay về F08.
//   Bước 4: Máy chủ báo sai ô nào → hiện chữ đỏ dưới ô đó. Lỗi khác → hiện thông báo.
//   Khi sửa: có thêm nút "Xóa" → hỏi lại → xóa → quay về F08.
//
// Màn này có dữ liệu nhạy cảm nên dùng SecureScreen: chặn chụp / quay màn hình.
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

  final String elderId; // id người già sở hữu hồ sơ
  final Map<String, dynamic>? record; // null = thêm mới

  @override
  State<MedicalRecordFormScreen> createState() => _MedicalRecordFormScreenState();
}

// "with SecureScreen": gắn thêm khả năng chặn chụp màn hình khi màn này đang mở.
class _MedicalRecordFormScreenState extends State<MedicalRecordFormScreen> with SecureScreen {
  // ---------- Trạng thái của màn hình ----------
  // "late": giá trị được tính lúc dùng lần đầu, khi đó mới đọc được widget.record.
  late final contentController = TextEditingController(text: widget.record?['medicalHistory']); // chữ trong ô "Nội dung"
  late String? recordType = widget.record?['type']; // loại đang chọn (CHRONIC, ALLERGY...). null = chưa chọn
  late String? recordDate = widget.record?['recordDate']; // "YYYY-MM-DD"; trống = hôm nay (backend)
  late Map<String, dynamic>? currentFile = widget.record?['file']; // tệp đang lưu trên server. null = không có / đã bấm bỏ
  List<int>? newFileBytes; // tệp mới chọn, chưa gửi. null = chưa chọn tệp mới
  String? newFileName; // tên tệp mới chọn. null = chưa chọn tệp mới
  bool saving = false; // true = đang lưu (nút hiện vòng xoay, khóa nút Lưu và Xóa)
  Map<String, String?> fieldErrors = {}; // câu lỗi dưới từng ô, vd {'type': 'Vui lòng chọn loại'}

  bool get isEdit => widget.record != null; // true = đang sửa, false = đang thêm mới

  // ---------- Chọn ngày, chọn tệp ----------

  // Mở lịch chọn ngày ghi nhận (không cho chọn ngày tương lai). Chạy khi chạm ô "Ngày ghi nhận".
  Future<void> pickDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: recordDate != null ? DateTime.parse(recordDate!) : DateTime.now(),
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    // setState: đổi dữ liệu rồi báo Flutter vẽ lại màn hình.
    if (picked != null) setState(() => recordDate = picked.toIso8601String().substring(0, 10));
  }

  // Nhận bytes + tên tệp đã chọn; quá 5 MB thì báo ngay, không gửi
  void acceptPickedFile(List<int> bytes, String name) {
    if (bytes.length > maxFileBytes) {
      setState(() => fieldErrors = {...fieldErrors, 'file': 'Tệp phải là JPG, PNG hoặc PDF và không quá 5 MB'});
      return;
    }
    setState(() {
      newFileBytes = bytes;
      newFileName = name;
      fieldErrors = {...fieldErrors, 'file': null};
    });
  }

  // Mở camera chụp ảnh. Chạy khi bấm "Chụp ảnh".
  // async/await: chờ người dùng chụp xong mà không làm đứng app.
  Future<void> takePhoto() async {
    // imageQuality nén ảnh camera cho nhẹ (ảnh gốc dễ vượt 5 MB)
    final photo = await ImagePicker().pickImage(source: ImageSource.camera, imageQuality: 80);
    if (photo != null) acceptPickedFile(await photo.readAsBytes(), photo.name);
  }

  // Mở trình chọn tệp (chỉ JPG / PNG / PDF). Chạy khi bấm "Chọn tệp".
  Future<void> chooseFile() async {
    final files = await FilePicker.pickFiles(type: FileType.custom, allowedExtensions: ['jpg', 'jpeg', 'png', 'pdf']);
    if (files.isNotEmpty) acceptPickedFile(await files.first.readAsBytes(), files.first.name);
  }

  // Mở tệp đang lưu trên server bằng app ngoài (trình duyệt / xem PDF). Chạy khi chạm tên tệp.
  Future<void> openCurrentFile() async {
    final opened = await launchUrl(Uri.parse(currentFile!['url']), mode: LaunchMode.externalApplication);
    // mounted: màn hình còn đang mở không (người dùng có thể đã thoát trong lúc chờ).
    if (!opened && mounted) showToast(context, 'Không mở được tệp');
  }

  // Tệp mới → phần multipart; backend nhận loại tệp theo contentType (V-FILE)
  // Multipart: cách gửi form có kèm tệp lên máy chủ (mỗi ô là một "phần", tệp cũng là một phần).
  MultipartFile makeUploadFile() {
    final extension = newFileName!.split('.').last.toLowerCase();
    final contentType = extension == 'pdf'
        ? DioMediaType('application', 'pdf')
        : DioMediaType('image', extension == 'png' ? 'png' : 'jpeg');
    return MultipartFile.fromBytes(newFileBytes!, filename: newFileName, contentType: contentType);
  }

  // ---------- Gọi máy chủ ----------

  // LUỒNG LƯU (F09):
  // Bước 1: gửi multipart lên backend → POST (thêm) hoặc PUT (sửa); bỏ tệp cũ → removeFile=true
  // Bước 2: về F08 (F08 tự tải lại)
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô
  Future<void> saveRecord() async {
    setState(() {
      saving = true;
      fieldErrors = {};
    });
    // Đang sửa, không chọn tệp mới, đã bấm bỏ tệp cũ (lúc mở màn có tệp) → báo máy chủ xóa tệp cũ
    final removeOldFile = isEdit && newFileBytes == null && currentFile == null && widget.record!['file'] != null;
    final form = FormData.fromMap({
      'type': recordType ?? '',
      'medicalHistory': contentController.text.trim(),
      'recordDate': recordDate ?? '',
      if (newFileBytes != null) 'file': makeUploadFile(),
      if (removeOldFile) 'removeFile': 'true',
    });
    // try / on ApiError catch: nếu máy chủ báo lỗi thì nhảy vào nhánh catch.
    try {
      if (isEdit) {
        await callApi('PUT', '/medical-records/${widget.record!['id']}', form);
      } else {
        await callApi('POST', '/elders/${widget.elderId}/medical-records', form);
      }
      if (!mounted) return;
      showToast(context, 'Đã lưu', success: true);
      // Navigator.pop: đóng màn này, quay về màn trước (F08).
      Navigator.pop(context);
    } on ApiError catch (apiError) {
      if (!mounted) return;
      if (apiError.code == 'VALIDATION_ERROR') {
        fieldErrors = {
          for (final field in ['type', 'medicalHistory', 'recordDate', 'file']) field: apiError.fieldError(field),
        };
      } else {
        showToast(context, apiError.message);
      }
    }
    if (mounted) setState(() => saving = false);
  }

  // Hỏi lại rồi xóa hồ sơ. Chạy khi bấm "Xóa" (chỉ có khi đang sửa).
  // showDialog: hiện hộp thoại; await chờ người dùng bấm, nhận về true (Xóa) / false (Hủy).
  Future<void> deleteRecord() async {
    final confirmed = await showDialog<bool>(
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
    if (confirmed != true) return;
    try {
      await callApi('DELETE', '/medical-records/${widget.record!['id']}');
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
      appBar: AppBar(title: Text(isEdit ? 'Sửa hồ sơ y tế' : 'Thêm hồ sơ y tế')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          buildTypeDropdown(),
          const SizedBox(height: 16),
          buildContentField(),
          const SizedBox(height: 8),
          buildDateField(),
          const SizedBox(height: 16),
          buildFileField(),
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

  // Ô chọn loại hồ sơ (danh sách lấy từ medicalTypeLabels của F08).
  Widget buildTypeDropdown() {
    return DropdownButtonFormField<String>(
      initialValue: recordType,
      decoration: InputDecoration(labelText: 'Loại *', errorText: fieldErrors['type']),
      items: [
        for (final typeEntry in medicalTypeLabels.entries)
          DropdownMenuItem(value: typeEntry.key, child: Text(typeEntry.value)),
      ],
      onChanged: (value) => setState(() => recordType = value),
    );
  }

  // Ô nhập nội dung (tối đa 1000 ký tự).
  Widget buildContentField() {
    return TextField(
      controller: contentController,
      maxLines: 5,
      maxLength: 1000,
      decoration: InputDecoration(labelText: 'Nội dung *', errorText: fieldErrors['medicalHistory']),
    );
  }

  // Ô ngày ghi nhận: chạm để mở lịch; chưa chọn thì hiện "Hôm nay".
  Widget buildDateField() {
    return InkWell(
      onTap: pickDate,
      child: InputDecorator(
        decoration: InputDecoration(labelText: 'Ngày ghi nhận', errorText: fieldErrors['recordDate']),
        child: Text(recordDate == null ? 'Hôm nay' : formatDate(recordDate)),
      ),
    );
  }

  // Ô tệp đính kèm: dòng tệp (mới chọn / đang có / chưa có) + 2 nút "Chụp ảnh", "Chọn tệp".
  Widget buildFileField() {
    return InputDecorator(
      decoration: InputDecoration(labelText: 'Tệp đính kèm (JPG, PNG, PDF ≤ 5 MB)', errorText: fieldErrors['file']),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (newFileName != null)
            buildNewFileRow()
          else if (currentFile != null)
            buildCurrentFileRow()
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
    );
  }

  // Dòng tệp mới chọn (chưa gửi): tên tệp + nút ✕ để bỏ tệp mới.
  Widget buildNewFileRow() {
    return Row(
      children: [
        const Icon(Icons.attach_file),
        Expanded(child: Text(newFileName!, overflow: TextOverflow.ellipsis)),
        IconButton(
          tooltip: 'Bỏ tệp',
          icon: const Icon(Icons.close),
          onPressed: () => setState(() {
            newFileBytes = null;
            newFileName = null;
          }),
        ),
      ],
    );
  }

  // Dòng tệp đang lưu trên server: chạm tên để mở, nút ✕ để bỏ (xóa thật khi bấm Lưu).
  Widget buildCurrentFileRow() {
    return Row(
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
    );
  }

  // Nút "Lưu": khi đang lưu thì khóa nút và hiện vòng xoay.
  Widget buildSaveButton() {
    return FilledButton(
      onPressed: saving ? null : saveRecord,
      child: saving
          ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
          : const Text('Lưu'),
    );
  }

  // Nút "Xóa" màu đỏ (chỉ hiện khi đang sửa).
  Widget buildDeleteButton() {
    return OutlinedButton(
      onPressed: saving ? null : deleteRecord,
      style: OutlinedButton.styleFrom(foregroundColor: danger, minimumSize: const Size.fromHeight(48)),
      child: const Text('Xóa'),
    );
  }
}
