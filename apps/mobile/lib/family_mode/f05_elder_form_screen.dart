// SCR-F05 — Thêm / sửa người cao tuổi (FR-10).
// Mở từ:
//   - F04 (nút "+" hoặc "Thêm người cao tuổi") → thêm mới, không truyền elder.
//   - F06 (nút "Sửa") → sửa, truyền elder đang xem.
// API: #11 POST /elders · #13 PUT /elders/:id · #14 DELETE /elders/:id
// Kiểm dữ liệu do backend làm (lỗi trả về theo từng ô).
//
// Luồng chính:
//   Bước 1: Mở màn. Nếu là sửa thì các ô điền sẵn thông tin cũ.
//   Bước 2: Người dùng nhập các ô rồi bấm "Lưu".
//   Bước 3: Gửi lên máy chủ: thêm → POST /elders, sửa → PUT /elders/:id.
//   Bước 4: Thành công: thêm → mở F06 của người vừa tạo; sửa → quay về F06.
//   Bước 5: Sai dữ liệu → câu lỗi đỏ dưới từng ô. Lỗi khác → thông báo nhỏ (toast).
//   Xóa hồ sơ (chỉ khi sửa): hỏi xác nhận → DELETE /elders/:id → về F04.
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
  // ---------- Trạng thái của màn hình ----------

  // Controller giữ chữ đang gõ trong từng ô. Khi sửa: điền sẵn giá trị cũ.
  // late = chỉ tạo khi dùng lần đầu (lúc đó mới đọc được widget.elder).
  late final nameController = TextEditingController(text: widget.elder?['fullName']);
  late final addressController = TextEditingController(text: widget.elder?['address']);
  late final phoneController = TextEditingController(text: widget.elder?['phone']);
  late final noteController = TextEditingController(text: widget.elder?['note']);
  late String? dateOfBirth = widget.elder?['dob']; // ngày sinh dạng "YYYY-MM-DD" · null = chưa chọn
  late String? gender = widget.elder?['gender']; // mã giới tính · null = chưa chọn
  late String? bloodType = widget.elder?['bloodType']; // nhóm máu · null = "Chưa rõ"
  // Mã các bệnh đang tick (VD: 'HYPERTENSION'). Khi sửa: lấy từ danh sách cũ.
  late final Set<String> conditions = {...?(widget.elder?['conditions'] as List?)?.cast<String>()};
  bool saving = false; // true = đang lưu → nút Lưu hiện vòng xoay, 2 nút bị khóa
  Map<String, String?> fieldErrors = {}; // lỗi dưới từng ô, theo tên trường của API

  // Có elder truyền vào = đang sửa; không có = đang thêm mới
  bool get isEdit => widget.elder != null;

  // ---------- Chọn ngày sinh ----------

  // Bấm ô "Ngày sinh" → mở lịch chọn ngày → lưu lại dạng "YYYY-MM-DD"
  Future<void> pickDateOfBirth() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: dateOfBirth != null ? DateTime.parse(dateOfBirth!) : DateTime(1950),
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    // setState(): đổi dữ liệu rồi báo Flutter vẽ lại màn
    if (picked != null) setState(() => dateOfBirth = picked.toIso8601String().substring(0, 10));
  }

  // ---------- Gọi máy chủ ----------

  // Bấm "Lưu": gửi form lên máy chủ (thêm hoặc sửa)
  // LUỒNG LƯU (F05):
  // Bước 1: gửi form lên backend → POST /elders (thêm) hoặc PUT /elders/:id (sửa)
  // Bước 2: thêm mới → mở F06 của NCT vừa tạo; sửa → quay về F06
  // Lỗi:   VALIDATION_ERROR → câu lỗi dưới từng ô
  // async/await: chờ máy chủ trả lời xong mới chạy dòng tiếp theo, app không bị đứng.
  Future<void> saveElder() async {
    setState(() {
      saving = true;
      fieldErrors = {};
    });
    final body = {
      'fullName': nameController.text.trim(),
      'dob': dateOfBirth,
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
        // mounted = màn còn đang mở. Navigator.pop: đóng màn này, quay về màn trước (F06).
        if (mounted) Navigator.pop(context);
      } else {
        final createdElder = await callApi('POST', '/elders', body);
        if (!mounted) return;
        showToast(context, 'Đã thêm người cao tuổi', success: true);
        // pushReplacement: mở F06 thay chỗ màn này → bấm Back sẽ về F04, không quay lại form
        Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => ElderScreen(elderId: createdElder['id'])));
      }
    } on ApiError catch (apiError) {
      // try / on ApiError catch: máy chủ báo lỗi thì nhảy vào đây thay vì làm app bị văng
      if (!mounted) return;
      if (apiError.code == 'VALIDATION_ERROR') {
        fieldErrors = {
          for (final field in ['fullName', 'dob', 'gender', 'address', 'phone', 'note', 'bloodType', 'conditions'])
            field: apiError.fieldError(field),
        };
      } else {
        showToast(context, apiError.message);
      }
    }
    if (mounted) setState(() => saving = false);
  }

  // Bấm "Xóa hồ sơ": hỏi xác nhận (câu FR-10) → DELETE → về F04
  Future<void> deleteElder() async {
    final name = widget.elder!['fullName'];
    // Hộp thoại trả về true khi bấm "Xóa", false khi bấm "Hủy", null khi chạm ra ngoài
    final confirmed = await showDialog<bool>(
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
    if (confirmed != true) return;
    try {
      await callApi('DELETE', '/elders/${widget.elder!['id']}');
      if (!mounted) return;
      showToast(context, 'Đã xóa hồ sơ', success: true);
      Navigator.of(context).popUntil((route) => route.isFirst); // đóng hết các màn phía trên → về F04
    } on ApiError catch (apiError) {
      if (!mounted) return;
      // ELDER_HAS_ACTIVE_SUBSCRIPTION → dialog (FSD SCR-F05)
      showDialog(
        context: context,
        builder: (_) => AlertDialog(
          content: Text(apiError.message),
          actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
        ),
      );
    }
  }

  // ---------- Giao diện ----------

  // build() vẽ lại màn mỗi khi gọi setState()
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(isEdit ? 'Sửa thông tin' : 'Thêm người cao tuổi')),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          nameField(),
          const SizedBox(height: 16),
          dateOfBirthField(),
          const SizedBox(height: 16),
          genderField(),
          const SizedBox(height: 16),
          addressField(),
          const SizedBox(height: 8),
          phoneField(),
          const SizedBox(height: 16),
          noteField(),
          const SizedBox(height: 16),
          bloodTypeField(),
          const SizedBox(height: 16),
          conditionsField(),
          const SizedBox(height: 16),
          saveButton(),
          if (isEdit) ...[
            const SizedBox(height: 16),
            deleteButton(),
          ],
        ],
      ),
    );
  }

  // Ô "Họ tên"
  Widget nameField() {
    return TextField(
      controller: nameController,
      decoration: InputDecoration(labelText: 'Họ tên *', errorText: fieldErrors['fullName']),
    );
  }

  // Ô "Ngày sinh": chạm vào mở lịch chọn ngày
  Widget dateOfBirthField() {
    return InkWell(
      onTap: pickDateOfBirth,
      child: InputDecorator(
        decoration: InputDecoration(labelText: 'Ngày sinh *', errorText: fieldErrors['dob']),
        child: Text(dateOfBirth == null ? 'Chọn ngày' : formatDate(dateOfBirth)),
      ),
    );
  }

  // Ô chọn "Giới tính"
  Widget genderField() {
    return DropdownButtonFormField<String>(
      initialValue: gender,
      decoration: InputDecoration(labelText: 'Giới tính', errorText: fieldErrors['gender']),
      items: [
        for (final genderOption in genderLabels.entries)
          DropdownMenuItem(value: genderOption.key, child: Text(genderOption.value)),
      ],
      onChanged: (value) => setState(() => gender = value),
    );
  }

  // Ô "Địa chỉ" (tối đa 300 ký tự)
  Widget addressField() {
    return TextField(
      controller: addressController,
      maxLength: 300,
      decoration: InputDecoration(labelText: 'Địa chỉ *', errorText: fieldErrors['address']),
    );
  }

  // Ô "Số điện thoại người cao tuổi"
  Widget phoneField() {
    return TextField(
      controller: phoneController,
      keyboardType: TextInputType.phone,
      decoration: InputDecoration(labelText: 'Số điện thoại người cao tuổi', errorText: fieldErrors['phone']),
    );
  }

  // Ô "Ghi chú cho trung tâm" (3 dòng, tối đa 1000 ký tự)
  Widget noteField() {
    return TextField(
      controller: noteController,
      maxLines: 3,
      maxLength: 1000,
      decoration: InputDecoration(labelText: 'Ghi chú cho trung tâm', errorText: fieldErrors['note']),
    );
  }

  // Ô chọn "Nhóm máu" (có lựa chọn "Chưa rõ" = null)
  Widget bloodTypeField() {
    return DropdownButtonFormField<String>(
      initialValue: bloodType,
      decoration: InputDecoration(labelText: 'Nhóm máu', errorText: fieldErrors['bloodType']),
      items: [
        const DropdownMenuItem(value: null, child: Text('Chưa rõ')),
        for (final type in bloodTypes) DropdownMenuItem(value: type, child: Text(type)),
      ],
      onChanged: (value) => setState(() => bloodType = value),
    );
  }

  // Các nút bệnh để tick: chạm 1 lần chọn, chạm lần nữa bỏ chọn
  Widget conditionsField() {
    return InputDecorator(
      decoration: InputDecoration(labelText: 'Bệnh đang mắc hoặc đã mắc', errorText: fieldErrors['conditions']),
      child: Wrap(
        spacing: 8,
        children: [
          for (final condition in conditionLabels.entries)
            FilterChip(
              label: Text(condition.value),
              selected: conditions.contains(condition.key),
              onSelected: (isSelected) =>
                  setState(() => isSelected ? conditions.add(condition.key) : conditions.remove(condition.key)),
            ),
        ],
      ),
    );
  }

  // Nút "Lưu": đang lưu thì khóa và hiện vòng xoay nhỏ
  Widget saveButton() {
    return FilledButton(
      onPressed: saving ? null : saveElder,
      child: saving
          ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
          : const Text('Lưu'),
    );
  }

  // Nút "Xóa hồ sơ" màu đỏ (chỉ hiện khi sửa)
  Widget deleteButton() {
    return OutlinedButton(
      onPressed: saving ? null : deleteElder,
      style: OutlinedButton.styleFrom(foregroundColor: danger, minimumSize: const Size.fromHeight(48)),
      child: const Text('Xóa hồ sơ'),
    );
  }
}
