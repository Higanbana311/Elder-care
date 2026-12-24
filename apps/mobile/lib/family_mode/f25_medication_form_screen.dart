// SCR-F25 — Thêm / sửa thuốc (nhắc uống thuốc).
// API #95 POST /elders/:id/medications · #96 PUT /medications/:id
//
// Mở từ: F24 → "Thêm thuốc" (thêm mới) hoặc chạm một thuốc đang uống (sửa).
//
// Luồng chính:
//   Bước 1: Nhập tên thuốc, liều mỗi lần. Bấm "Thêm giờ" để chọn giờ uống (1–6 giờ mỗi ngày).
//   Bước 2: Chọn ngày bắt đầu (mặc định hôm nay), ngày kết thúc (bỏ trống = uống lâu dài), ghi chú.
//   Bước 3: Bấm "Lưu" → gửi lên máy chủ → báo "Đã lưu" và quay về F24.
//   Bước 4: Máy chủ báo sai ô nào → chữ đỏ dưới ô đó.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';

const maxTimes = 6; // trùng MEDICATION_MAX_TIMES ở backend

class MedicationFormScreen extends StatefulWidget {
  const MedicationFormScreen({super.key, required this.elderId, this.medication});

  final String elderId;
  final Map<String, dynamic>? medication; // null = thêm mới

  @override
  State<MedicationFormScreen> createState() => _MedicationFormScreenState();
}

class _MedicationFormScreenState extends State<MedicationFormScreen> with SecureScreen {
  // ---------- Trạng thái của màn hình ----------
  late final nameController = TextEditingController(text: widget.medication?['name']);
  late final doseController = TextEditingController(text: widget.medication?['dose']);
  late final noteController = TextEditingController(text: widget.medication?['note']);
  late List<String> times = [...?widget.medication?['times']]; // "HH:mm", xếp tăng
  late String startDate = widget.medication?['startDate'] ?? isoDate(DateTime.now()); // "YYYY-MM-DD"
  late String? endDate = widget.medication?['endDate']; // null = uống lâu dài
  bool saving = false;
  Map<String, String?> fieldErrors = {}; // câu lỗi dưới từng ô, vd {'name': 'Tên thuốc bắt buộc…'}

  bool get isEdit => widget.medication != null;

  static String isoDate(DateTime d) => d.toIso8601String().substring(0, 10);

  @override
  void dispose() {
    nameController.dispose();
    doseController.dispose();
    noteController.dispose();
    super.dispose();
  }

  // ---------- Chọn giờ, chọn ngày ----------

  // Bấm "Thêm giờ": mở đồng hồ 24 giờ, chọn xong thì thêm vào danh sách (trùng thì bỏ qua)
  Future<void> addTime() async {
    final picked = await showTimePicker(
      context: context,
      initialTime: const TimeOfDay(hour: 8, minute: 0),
      helpText: 'Chọn giờ uống',
      cancelText: 'Hủy',
      confirmText: 'Chọn',
      builder: (context, child) =>
          MediaQuery(data: MediaQuery.of(context).copyWith(alwaysUse24HourFormat: true), child: child!),
    );
    if (picked == null) return;
    String two(int n) => n.toString().padLeft(2, '0');
    final time = '${two(picked.hour)}:${two(picked.minute)}';
    setState(() {
      if (!times.contains(time)) times = [...times, time]..sort();
      fieldErrors = {...fieldErrors, 'times': null};
    });
  }

  Future<void> pickStartDate() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: DateTime.parse(startDate),
      firstDate: DateTime(2020),
      lastDate: DateTime(2100),
    );
    if (picked != null) setState(() => startDate = isoDate(picked));
  }

  Future<void> pickEndDate() async {
    final start = DateTime.parse(startDate);
    final current = endDate == null ? start : DateTime.parse(endDate!);
    final picked = await showDatePicker(
      context: context,
      initialDate: current.isBefore(start) ? start : current,
      firstDate: start,
      lastDate: DateTime(2100),
    );
    if (picked != null) setState(() => endDate = isoDate(picked));
  }

  // ---------- Gọi máy chủ ----------

  // LUỒNG LƯU (F25):
  // Bước 1: gom các ô → POST (thêm) hoặc PUT (sửa)
  // Bước 2: về F24 (F24 tự tải lại)
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô
  Future<void> save() async {
    setState(() {
      saving = true;
      fieldErrors = {};
    });
    final body = {
      'name': nameController.text.trim(),
      'dose': doseController.text.trim(),
      'times': times,
      'startDate': startDate,
      'endDate': endDate,
      'note': noteController.text.trim(),
    };
    try {
      if (isEdit) {
        await callApi('PUT', '/medications/${widget.medication!['id']}', body);
      } else {
        await callApi('POST', '/elders/${widget.elderId}/medications', body);
      }
      if (!mounted) return;
      showToast(context, 'Đã lưu', success: true);
      Navigator.pop(context);
    } on ApiError catch (apiError) {
      if (!mounted) return;
      setState(() {
        saving = false;
        if (apiError.code == 'VALIDATION_ERROR') {
          for (final field in body.keys) {
            fieldErrors[field] = apiError.fieldError(field);
          }
        }
      });
      if (apiError.code != 'VALIDATION_ERROR') showToast(context, apiError.message);
    }
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(isEdit ? 'Sửa thuốc' : 'Thêm thuốc')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
            controller: nameController,
            maxLength: 100,
            decoration: InputDecoration(labelText: 'Tên thuốc *', hintText: 'VD: Amlodipin 5 mg', errorText: fieldErrors['name']),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: doseController,
            maxLength: 100,
            decoration: InputDecoration(labelText: 'Liều mỗi lần *', hintText: 'VD: 1 viên', errorText: fieldErrors['dose']),
          ),
          const SizedBox(height: 8),
          timesField(),
          const SizedBox(height: 16),
          dateField('Ngày bắt đầu *', formatDate(startDate), pickStartDate, error: fieldErrors['startDate']),
          const SizedBox(height: 16),
          dateField(
            'Ngày kết thúc',
            endDate == null ? 'Uống lâu dài' : formatDate(endDate),
            pickEndDate,
            error: fieldErrors['endDate'],
            onClear: endDate == null ? null : () => setState(() => endDate = null),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: noteController,
            maxLines: 2,
            maxLength: 1000,
            decoration: InputDecoration(labelText: 'Ghi chú', hintText: 'VD: Uống sau ăn', errorText: fieldErrors['note']),
          ),
          const SizedBox(height: 16),
          FilledButton(onPressed: saving ? null : save, child: Text(saving ? 'Đang lưu…' : 'Lưu')),
        ],
      ),
    );
  }

  // Ô giờ uống: các giờ đã chọn (bấm x để bỏ) + nút "Thêm giờ"
  Widget timesField() => InputDecorator(
    decoration: InputDecoration(labelText: 'Giờ uống mỗi ngày *', errorText: fieldErrors['times']),
    child: Wrap(
      spacing: 8,
      runSpacing: 4,
      children: [
        for (final time in times)
          InputChip(
            label: Text(time),
            deleteButtonTooltipMessage: 'Bỏ giờ $time',
            onDeleted: () => setState(() => times = times.where((t) => t != time).toList()),
          ),
        if (times.length < maxTimes)
          ActionChip(avatar: const Icon(Icons.add, size: 18), label: const Text('Thêm giờ'), onPressed: addTime),
      ],
    ),
  );

  // Ô chọn ngày; onClear có thì hiện nút x để bỏ chọn
  Widget dateField(String label, String text, VoidCallback onTap, {String? error, VoidCallback? onClear}) => InkWell(
    onTap: onTap,
    child: InputDecorator(
      decoration: InputDecoration(
        labelText: label,
        errorText: error,
        suffixIcon: onClear == null
            ? const Icon(Icons.calendar_today_outlined)
            : IconButton(icon: const Icon(Icons.close), tooltip: 'Bỏ ngày kết thúc', onPressed: onClear),
      ),
      child: Text(text),
    ),
  );
}
