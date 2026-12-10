// SCR-F05 — Thêm / sửa NCT (FR-10). API #11 POST /elders · #13 PUT /elders/:id · #14 DELETE /elders/:id
// Kiểm dữ liệu do backend làm (lỗi trả về theo từng ô).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';
import 'f06_elder_screen.dart';


class ElderFormScreen extends StatefulWidget {
  const ElderFormScreen({super.key, this.elder});

  final Map<String, dynamic>? elder; // null = thêm mới, có = sửa

  @override
  State<ElderFormScreen> createState() => _ElderFormScreenState();
}

class _ElderFormScreenState extends State<ElderFormScreen> {
  late final nameController = TextEditingController(text: widget.elder?['fullName']);
  late final addressController = TextEditingController(text: widget.elder?['address']);
  late final phoneController = TextEditingController(text: widget.elder?['phone']);
  late final noteController = TextEditingController(text: widget.elder?['note']);
  late String? dob = widget.elder?['dob']; // "YYYY-MM-DD"
  late String? gender = widget.elder?['gender'];
  late String? bloodType = widget.elder?['bloodType'];
  late final Set<String> conditions = {...?(widget.elder?['conditions'] as List?)?.cast<String>()};
  bool loading = false;
  Map<String, String?> errors = {}; // lỗi dưới từng ô, theo tên trường của API

  bool get isEdit => widget.elder != null;

  Future<void> pickDob() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: dob != null ? DateTime.parse(dob!) : DateTime(1950),
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    if (picked != null) setState(() => dob = picked.toIso8601String().substring(0, 10));
  }

  // LUỒNG LƯU (F05):
  // Bước 1: gửi form lên backend → POST /elders (thêm) hoặc PUT /elders/:id (sửa)
  // Bước 2: thêm mới → mở F06 của NCT vừa tạo; sửa → quay về F06
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô
  Future<void> save() async {
    setState(() {
      loading = true;
      errors = {};
    });
    final body = {
      'fullName': nameController.text.trim(),
      'dob': dob,
      'gender': gender,
      'address': addressController.text.trim(),
      'phone': phoneController.text.trim(),
      'note': noteController.text.trim(),
      'bloodType': bloodType,
      'conditions': conditions.toList(),
    };
    try {
      if (isEdit) {
        await callApi('PUT', '/elders/${widget.elder!['id']}', body);
        if (mounted) Navigator.pop(context);
      } else {
        final elder = await callApi('POST', '/elders', body);
        if (!mounted) return;
        showToast(context, 'Đã thêm người cao tuổi', success: true);
        Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => ElderScreen(elderId: elder['id'])));
      }
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'VALIDATION_ERROR') {
        errors = {
          for (final f in ['fullName', 'dob', 'gender', 'address', 'phone', 'note', 'bloodType', 'conditions']) f: e.fieldError(f),
        };
      } else {
        showToast(context, e.message);
      }
    }
    if (mounted) setState(() => loading = false);
  }

  // Xóa hồ sơ: hỏi xác nhận (câu FR-10) → DELETE → về F04
  Future<void> delete() async {
    final name = widget.elder!['fullName'];
    final ok = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Xóa hồ sơ'),
        content: Text('Xóa hồ sơ $name? Máy NCT sẽ bị gỡ, camera và hồ sơ y tế bị xóa.'),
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
      await callApi('DELETE', '/elders/${widget.elder!['id']}');
      if (!mounted) return;
      showToast(context, 'Đã xóa hồ sơ', success: true);
      Navigator.of(context).popUntil((route) => route.isFirst); // về F04
    } on ApiError catch (e) {
      if (!mounted) return;
      // ELDER_HAS_ACTIVE_SUBSCRIPTION → dialog (FSD SCR-F05)
      showDialog(
        context: context,
        builder: (_) => AlertDialog(
          content: Text(e.message),
          actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(isEdit ? 'Sửa thông tin' : 'Thêm người cao tuổi')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          TextField(
            controller: nameController,
            decoration: InputDecoration(labelText: 'Họ tên *', errorText: errors['fullName']),
          ),
          const SizedBox(height: 16),
          InkWell(
            onTap: pickDob,
            child: InputDecorator(
              decoration: InputDecoration(labelText: 'Ngày sinh *', errorText: errors['dob']),
              child: Text(dob == null ? 'Chọn ngày' : formatDate(dob)),
            ),
          ),
          const SizedBox(height: 16),
          DropdownButtonFormField<String>(
            initialValue: gender,
            decoration: InputDecoration(labelText: 'Giới tính', errorText: errors['gender']),
            items: [for (final g in genderLabels.entries) DropdownMenuItem(value: g.key, child: Text(g.value))],
            onChanged: (v) => setState(() => gender = v),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: addressController,
            maxLength: 300,
            decoration: InputDecoration(labelText: 'Địa chỉ *', errorText: errors['address']),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: phoneController,
            keyboardType: TextInputType.phone,
            decoration: InputDecoration(labelText: 'Số điện thoại người cao tuổi', errorText: errors['phone']),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: noteController,
            maxLines: 3,
            maxLength: 1000,
            decoration: InputDecoration(labelText: 'Ghi chú cho trung tâm', errorText: errors['note']),
          ),
          const SizedBox(height: 16),
          DropdownButtonFormField<String>(
            initialValue: bloodType,
            decoration: InputDecoration(labelText: 'Nhóm máu', errorText: errors['bloodType']),
            items: [
              const DropdownMenuItem(value: null, child: Text('Chưa rõ')),
              for (final b in bloodTypes) DropdownMenuItem(value: b, child: Text(b)),
            ],
            onChanged: (v) => setState(() => bloodType = v),
          ),
          const SizedBox(height: 16),
          InputDecorator(
            decoration: InputDecoration(labelText: 'Bệnh đang mắc hoặc đã mắc', errorText: errors['conditions']),
            child: Wrap(
              spacing: 8,
              children: [
                for (final c in conditionLabels.entries)
                  FilterChip(
                    label: Text(c.value),
                    selected: conditions.contains(c.key),
                    onSelected: (on) => setState(() => on ? conditions.add(c.key) : conditions.remove(c.key)),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 16),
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
              child: const Text('Xóa hồ sơ'),
            ),
          ],
        ],
      ),
    );
  }
}
