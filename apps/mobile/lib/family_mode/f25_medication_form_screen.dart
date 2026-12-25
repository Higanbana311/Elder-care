// SCR-F25 — Thêm / sửa thuốc (nhắc uống thuốc).
//
// Mở từ: F24 → "Thêm thuốc" (form trống) hoặc chạm một thuốc (form điền sẵn).
//
// Mỗi nút làm gì:
//   Nút "Thêm giờ"     → addTime()        → mở đồng hồ, thêm giờ vào danh sách times
//   Dấu x cạnh giờ     → removeTime()     → bỏ giờ đó
//   Ô ngày bắt đầu     → pickStartDate()  → mở lịch
//   Ô ngày kết thúc    → pickEndDate()    → mở lịch; dấu x = bỏ ngày kết thúc (uống lâu dài)
//   Nút "Lưu"          → save()           → thêm mới: API #95 POST /elders/:id/medications
//                                           sửa:      API #96 PUT /medications/:id
//
// Máy chủ kiểm dữ liệu. Sai ô nào thì chữ đỏ hiện dưới ô đó (biến errors).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';

const maxTimes = 6; // mỗi thuốc tối đa 6 giờ uống một ngày (giống MEDICATION_MAX_TIMES ở backend)

class MedicationFormScreen extends StatefulWidget {
  const MedicationFormScreen({super.key, required this.elderId, this.medication});

  final String elderId;
  final Map<String, dynamic>? medication; // null = thêm mới, có giá trị = sửa thuốc này

  @override
  State<MedicationFormScreen> createState() => _MedicationFormScreenState();
}

class _MedicationFormScreenState extends State<MedicationFormScreen> with SecureScreen {
  // ---------- Dữ liệu của form ----------
  final nameController = TextEditingController(); // chữ trong ô "Tên thuốc"
  final doseController = TextEditingController(); // chữ trong ô "Liều mỗi lần"
  final noteController = TextEditingController(); // chữ trong ô "Ghi chú"
  List<String> times = []; // giờ uống, ví dụ ["08:00", "20:00"]
  DateTime startDate = DateTime.now();
  DateTime? endDate; // null = uống lâu dài

  bool saving = false; // đang gửi lên máy chủ → khóa nút "Lưu"
  Map<String, String?> errors = {}; // câu lỗi của từng ô, ví dụ {'name': 'Tên thuốc bắt buộc'}

  // Chạy một lần khi mở màn. Sửa thuốc → điền sẵn dữ liệu cũ vào form.
  @override
  void initState() {
    super.initState();
    final old = widget.medication;
    if (old == null) return; // thêm mới → để trống

    nameController.text = old['name'];
    doseController.text = old['dose'];
    noteController.text = old['note'] ?? ''; // ?? '' : không có ghi chú thì để trống
    times = List<String>.from(old['times']);
    startDate = DateTime.parse(old['startDate']);
    if (old['endDate'] != null) endDate = DateTime.parse(old['endDate']);
  }

  // Chạy khi đóng màn: dọn các ô nhập chữ
  @override
  void dispose() {
    nameController.dispose();
    doseController.dispose();
    noteController.dispose();
    super.dispose();
  }

  // ---------- Giờ uống ----------

  Future<void> addTime() async {
    final TimeOfDay? picked = await showTimePicker(
      context: context,
      initialTime: const TimeOfDay(hour: 8, minute: 0),
      helpText: 'Chọn giờ uống',
      cancelText: 'Hủy',
      confirmText: 'Chọn',
      // Đồng hồ 24 giờ, không dùng AM / PM
      builder: (context, clock) => MediaQuery(
        data: MediaQuery.of(context).copyWith(alwaysUse24HourFormat: true),
        child: clock!,
      ),
    );
    if (picked == null) return; // bấm "Hủy"

    // 8 giờ 5 phút → "08:05"
    final hour = picked.hour.toString().padLeft(2, '0');
    final minute = picked.minute.toString().padLeft(2, '0');
    final time = '$hour:$minute';
    if (times.contains(time)) return; // giờ này có rồi

    setState(() {
      times.add(time);
      times.sort(); // giờ sớm đứng trước
      errors['times'] = null; // đã có giờ → xóa câu lỗi cũ
    });
  }

  void removeTime(String time) {
    setState(() => times.remove(time));
  }

  // ---------- Ngày uống ----------

  Future<void> pickStartDate() async {
    final picked = await openCalendar(startDate);
    if (picked != null) setState(() => startDate = picked);
  }

  Future<void> pickEndDate() async {
    final picked = await openCalendar(endDate ?? startDate); // chưa có ngày kết thúc → mở lịch ở ngày bắt đầu
    if (picked != null) setState(() => endDate = picked);
  }

  void clearEndDate() {
    setState(() => endDate = null);
  }

  // Mở lịch để chọn ngày. Bấm hủy → trả null.
  Future<DateTime?> openCalendar(DateTime selectedDate) {
    return showDatePicker(
      context: context,
      initialDate: selectedDate,
      firstDate: DateTime(2020),
      lastDate: DateTime(2100),
    );
  }

  // Ngày → chữ gửi máy chủ, ví dụ "2026-12-24"
  String toText(DateTime date) {
    return date.toIso8601String().substring(0, 10);
  }

  // ---------- Lưu ----------

  Future<void> save() async {
    // Bước 1: khóa nút "Lưu", xóa các câu lỗi cũ
    setState(() {
      saving = true;
      errors = {};
    });

    // Bước 2: gom dữ liệu trong form
    final data = {
      'name': nameController.text.trim(),
      'dose': doseController.text.trim(),
      'times': times,
      'startDate': toText(startDate),
      'endDate': endDate == null ? null : toText(endDate!),
      'note': noteController.text.trim(),
    };

    try {
      // Bước 3: gửi lên máy chủ
      if (widget.medication == null) {
        await callApi('POST', '/elders/${widget.elderId}/medications', data); // thêm mới
      } else {
        await callApi('PUT', '/medications/${widget.medication!['id']}', data); // sửa
      }

      // Bước 4: thành công → báo "Đã lưu" và quay về F24
      if (!mounted) return;
      showToast(context, 'Đã lưu', success: true);
      Navigator.pop(context);
    } on ApiError catch (e) {
      // Có lỗi → mở lại nút "Lưu", hiện câu lỗi
      if (!mounted) return;
      setState(() => saving = false);
      if (e.code == 'VALIDATION_ERROR') {
        showFieldErrors(e); // nhập sai → chữ đỏ dưới từng ô
      } else {
        showToast(context, e.message); // lỗi khác, ví dụ mất mạng
      }
    }
  }

  // Lấy câu lỗi của từng ô từ máy chủ
  void showFieldErrors(ApiError e) {
    setState(() {
      errors = {
        'name': e.fieldError('name'),
        'dose': e.fieldError('dose'),
        'times': e.fieldError('times'),
        'startDate': e.fieldError('startDate'),
        'endDate': e.fieldError('endDate'),
        'note': e.fieldError('note'),
      };
    });
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(widget.medication == null ? 'Thêm thuốc' : 'Sửa thuốc')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          TextField(
            controller: nameController,
            maxLength: 100,
            decoration: InputDecoration(
              labelText: 'Tên thuốc *',
              hintText: 'VD: Amlodipin 5 mg',
              errorText: errors['name'],
            ),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: doseController,
            maxLength: 100,
            decoration: InputDecoration(
              labelText: 'Liều mỗi lần *',
              hintText: 'VD: 1 viên',
              errorText: errors['dose'],
            ),
          ),
          const SizedBox(height: 8),
          buildTimesBox(),
          const SizedBox(height: 16),
          buildStartDateBox(),
          const SizedBox(height: 16),
          buildEndDateBox(),
          const SizedBox(height: 16),
          TextField(
            controller: noteController,
            maxLines: 2,
            maxLength: 1000,
            decoration: InputDecoration(
              labelText: 'Ghi chú',
              hintText: 'VD: Uống sau ăn',
              errorText: errors['note'],
            ),
          ),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: saving ? null : save, // null = nút bị khóa
            child: Text(saving ? 'Đang lưu…' : 'Lưu'),
          ),
        ],
      ),
    );
  }

  // Ô giờ uống: các giờ đã chọn, rồi tới nút "Thêm giờ"
  Widget buildTimesBox() {
    return InputDecorator(
      decoration: InputDecoration(labelText: 'Giờ uống mỗi ngày *', errorText: errors['times']),
      child: Wrap(
        spacing: 8,
        children: [
          for (final time in times)
            InputChip(
              label: Text(time),
              deleteButtonTooltipMessage: 'Bỏ giờ $time',
              onDeleted: () => removeTime(time),
            ),
          if (times.length < maxTimes) ActionChip(label: const Text('+ Thêm giờ'), onPressed: addTime),
        ],
      ),
    );
  }

  Widget buildStartDateBox() {
    return InkWell(
      onTap: pickStartDate,
      child: InputDecorator(
        decoration: InputDecoration(labelText: 'Ngày bắt đầu *', errorText: errors['startDate']),
        child: Text(formatDate(toText(startDate))),
      ),
    );
  }

  Widget buildEndDateBox() {
    return InkWell(
      onTap: pickEndDate,
      child: InputDecorator(
        decoration: InputDecoration(
          labelText: 'Ngày kết thúc',
          errorText: errors['endDate'],
          // Đã chọn ngày thì hiện dấu x để bỏ
          suffixIcon: endDate == null
              ? null
              : IconButton(icon: const Icon(Icons.close), tooltip: 'Bỏ ngày kết thúc', onPressed: clearEndDate),
        ),
        child: Text(endDate == null ? 'Uống lâu dài' : formatDate(toText(endDate!))),
      ),
    );
  }
}
