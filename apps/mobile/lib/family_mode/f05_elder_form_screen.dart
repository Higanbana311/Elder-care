// SCR-F05 — Thêm / sửa người cao tuổi (FR-10).
// Các ô theo Giấy khám sức khỏe Mẫu số 03: phần hành chính (họ tên, giới tính, ngày sinh, CCCD, nhóm máu, nơi ở)
// và phần "Tiền sử bệnh" (tiền sử bản thân, tiền sử gia đình, đang điều trị / thuốc đang dùng).
// Mở từ:
//   - F04 (nút "+" hoặc "Thêm người cao tuổi") → thêm mới, không truyền elder.
//   - F06 (nút "Sửa") hoặc F08 (nút "Sửa" ở thẻ Tiền sử bệnh) → sửa, truyền elder đang xem.
// API: #11 POST /elders · #13 PUT /elders/:id · #14 DELETE /elders/:id
// Kiểm dữ liệu do backend làm (lỗi trả về theo từng ô).
//
// Bố cục: 6 thẻ đánh số từ trên xuống, nút "Lưu" luôn nằm ở đáy màn.
//   1. Thông tin cá nhân · 2. Nơi ở và liên lạc · 3. Tiền sử bản thân · 4. Tiền sử gia đình
//   5. Đang điều trị · 6. Ghi chú cho trung tâm
//
// Luồng chính:
//   Bước 1: Mở màn. Nếu là sửa thì các ô điền sẵn thông tin cũ.
//   Bước 2: Người dùng nhập các ô rồi bấm "Lưu".
//   Bước 3: Gửi lên máy chủ: thêm → POST /elders, sửa → PUT /elders/:id.
//   Bước 4: Thành công: thêm → mở F06 của người vừa tạo; sửa → quay về màn trước.
//   Bước 5: Sai dữ liệu → câu lỗi đỏ dưới từng ô + thông báo nhỏ nhắc kiểm tra. Lỗi khác → thông báo nhỏ (toast).
//   Xóa hồ sơ (chỉ khi sửa): hỏi xác nhận → DELETE /elders/:id → về F04.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';
import 'f06_elder_screen.dart';

// Tên các trường của API có thể báo lỗi
const _fields = [
  'fullName', 'dob', 'gender', 'idNumber', 'bloodType', 'address', 'phone', //
  'conditions', 'otherCondition', 'familyHistory', 'treatment', 'note',
];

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
  late final idNumberController = TextEditingController(text: widget.elder?['idNumber']);
  late final addressController = TextEditingController(text: widget.elder?['address']);
  late final phoneController = TextEditingController(text: widget.elder?['phone']);
  late final otherConditionController = TextEditingController(text: widget.elder?['otherCondition']);
  late final familyHistoryController = TextEditingController(text: widget.elder?['familyHistory']);
  late final treatmentController = TextEditingController(text: widget.elder?['treatment']);
  late final noteController = TextEditingController(text: widget.elder?['note']);
  late String? dateOfBirth = widget.elder?['dob']; // ngày sinh dạng "YYYY-MM-DD" · null = chưa chọn
  late String? gender = widget.elder?['gender']; // mã giới tính · null = chưa chọn
  late String? bloodType = widget.elder?['bloodType']; // nhóm máu · null = "Chưa rõ"
  // Mã các bệnh đang tick (VD: 'HYPERTENSION'). Khi sửa: lấy từ danh sách cũ.
  late final Set<String> conditions = {...?(widget.elder?['conditions'] as List?)?.cast<String>()};
  // Câu hỏi Có / Không của Mẫu 03: có thì hiện ô ghi cụ thể
  late bool hasFamilyHistory = widget.elder?['familyHistory'] != null;
  late bool inTreatment = widget.elder?['treatment'] != null;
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
      initialDatePickerMode: DatePickerMode.year, // chọn năm trước cho nhanh (người cao tuổi sinh xa hiện tại)
    );
    // setState(): đổi dữ liệu rồi báo Flutter vẽ lại màn
    if (picked != null) setState(() => dateOfBirth = picked.toIso8601String().substring(0, 10));
  }

  // Tuổi tính từ ngày sinh đang chọn, hiện cạnh ô ngày sinh
  int? get age {
    if (dateOfBirth == null) return null;
    final dob = DateTime.parse(dateOfBirth!);
    final now = DateTime.now();
    final hadBirthday = now.month > dob.month || (now.month == dob.month && now.day >= dob.day);
    return now.year - dob.year - (hadBirthday ? 0 : 1);
  }

  // ---------- Gọi máy chủ ----------

  // Bấm "Lưu": gửi form lên máy chủ (thêm hoặc sửa)
  // LUỒNG LƯU (F05):
  // Bước 1: gửi form lên backend → POST /elders (thêm) hoặc PUT /elders/:id (sửa)
  // Bước 2: thêm mới → mở F06 của NCT vừa tạo; sửa → quay về màn trước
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
      'idNumber': idNumberController.text.trim(),
      'bloodType': bloodType,
      'address': addressController.text.trim(),
      'phone': phoneController.text.trim(),
      'conditions': conditions.toList(),
      'otherCondition': otherConditionController.text.trim(),
      // Chọn "Không" thì gửi rỗng = xóa nội dung cũ
      'familyHistory': hasFamilyHistory ? familyHistoryController.text.trim() : '',
      'treatment': inTreatment ? treatmentController.text.trim() : '',
      'note': noteController.text.trim(),
    };
    try {
      if (isEdit) {
        await callApi('PUT', '/elders/${widget.elder!['id']}', body);
        if (!mounted) return;
        showToast(context, 'Đã lưu thay đổi', success: true);
        // Navigator.pop: đóng màn này, quay về màn trước (F06 / F08).
        Navigator.pop(context);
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
        fieldErrors = {for (final field in _fields) field: apiError.fieldError(field)};
        showToast(context, 'Vui lòng kiểm tra các ô báo đỏ'); // ô sai có thể nằm khuất phía trên / dưới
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
      appBar: AppBar(title: Text(isEdit ? 'Sửa hồ sơ' : 'Thêm người cao tuổi')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        children: [
          if (!isEdit)
            const Padding(
              padding: EdgeInsets.fromLTRB(4, 0, 4, 12),
              child: Text(
                'Các mục theo Giấy khám sức khỏe (Mẫu số 03). Chỉ ô có dấu * là bắt buộc; '
                'khai càng đủ, trung tâm xử lý sự cố càng chính xác.',
                style: TextStyle(color: textMuted),
              ),
            ),
          section(Icons.person_outline, '1. Thông tin cá nhân', [
            nameField(),
            dateOfBirthField(),
            genderField(),
            idNumberField(),
            bloodTypeField(),
          ]),
          section(Icons.home_outlined, '2. Nơi ở và liên lạc', [addressField(), phoneField()]),
          section(Icons.healing_outlined, '3. Tiền sử bản thân', [
            conditionsField(),
            otherConditionField(),
          ], subtitle: 'Ông (bà) đã hoặc đang mắc bệnh nào dưới đây? Chạm để chọn.'),
          section(Icons.family_restroom, '4. Tiền sử gia đình', [familyHistoryField()]),
          section(Icons.medication_outlined, '5. Đang điều trị', [treatmentField()]),
          section(Icons.sticky_note_2_outlined, '6. Ghi chú cho trung tâm', [noteField()]),
          if (isEdit) deleteButton(),
        ],
      ),
      // Nút Lưu ghim ở đáy: form dài, không bắt người dùng cuộn xuống cuối mới lưu được
      bottomNavigationBar: SafeArea(
        child: Padding(padding: const EdgeInsets.fromLTRB(16, 8, 16, 12), child: saveButton()),
      ),
    );
  }

  // Một thẻ mục: biểu tượng + tiêu đề (+ dòng giải thích), các ô cách nhau 16
  Widget section(IconData icon, String title, List<Widget> children, {String? subtitle}) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(icon, color: primary),
                const SizedBox(width: 8),
                Expanded(child: Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold))),
              ],
            ),
            if (subtitle != null) ...[
              const SizedBox(height: 4),
              Text(subtitle, style: const TextStyle(color: textMuted)),
            ],
            for (final child in children) ...[const SizedBox(height: 16), child],
          ],
        ),
      ),
    );
  }

  // Nhãn nhỏ phía trên các nhóm nút chọn (giới tính, nhóm máu...)
  Widget label(String text, {String? error}) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Text(
      error ?? text,
      style: TextStyle(color: error == null ? textMuted : danger, fontWeight: FontWeight.w500),
    ),
  );

  // Ô "Họ tên"
  Widget nameField() {
    return TextField(
      controller: nameController,
      textCapitalization: TextCapitalization.words,
      decoration: InputDecoration(labelText: 'Họ và tên *', errorText: fieldErrors['fullName']),
    );
  }

  // Ô "Ngày sinh": chạm vào mở lịch chọn ngày; chọn rồi hiện thêm tuổi
  Widget dateOfBirthField() {
    return InkWell(
      onTap: pickDateOfBirth,
      child: InputDecorator(
        decoration: InputDecoration(
          labelText: 'Ngày sinh *',
          errorText: fieldErrors['dob'],
          suffixIcon: const Icon(Icons.calendar_month_outlined),
        ),
        child: Text(dateOfBirth == null ? 'Chọn ngày' : '${formatDate(dateOfBirth)}  ·  $age tuổi'),
      ),
    );
  }

  // Giới tính: 3 nút liền nhau, chạm lại nút đang chọn để bỏ chọn
  Widget genderField() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        label('Giới tính', error: fieldErrors['gender']),
        SizedBox(
          width: double.infinity,
          child: SegmentedButton<String>(
            segments: [
              for (final option in genderLabels.entries) ButtonSegment(value: option.key, label: Text(option.value)),
            ],
            selected: {?gender},
            emptySelectionAllowed: true,
            showSelectedIcon: false,
            onSelectionChanged: (selected) => setState(() => gender = selected.firstOrNull),
          ),
        ),
      ],
    );
  }

  // Ô "Số CCCD / hộ chiếu"
  Widget idNumberField() {
    return TextField(
      controller: idNumberController,
      keyboardType: TextInputType.number,
      decoration: InputDecoration(
        labelText: 'Số CCCD / hộ chiếu',
        helperText: 'Bệnh viện cần khi nhập viện cấp cứu',
        errorText: fieldErrors['idNumber'],
      ),
    );
  }

  // Nhóm máu: các nút chọn, có "Chưa rõ" = null
  Widget bloodTypeField() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        label('Nhóm máu', error: fieldErrors['bloodType']),
        Wrap(
          spacing: 8,
          children: [
            for (final type in [...bloodTypes, null])
              ChoiceChip(
                label: Text(type ?? 'Chưa rõ'),
                selected: bloodType == type,
                onSelected: (_) => setState(() => bloodType = type),
              ),
          ],
        ),
      ],
    );
  }

  // Ô "Địa chỉ" (tối đa 300 ký tự)
  Widget addressField() {
    return TextField(
      controller: addressController,
      maxLength: 300,
      maxLines: 2,
      minLines: 1,
      decoration: InputDecoration(
        labelText: 'Địa chỉ nơi ở hiện tại *',
        hintText: 'Số nhà, đường, phường/xã, tỉnh/thành',
        helperText: 'Nhân viên cứu hộ đến theo địa chỉ này',
        errorText: fieldErrors['address'],
      ),
    );
  }

  // Ô "Số điện thoại người cao tuổi"
  Widget phoneField() {
    return TextField(
      controller: phoneController,
      keyboardType: TextInputType.phone,
      decoration: InputDecoration(labelText: 'Số điện thoại của ông (bà)', errorText: fieldErrors['phone']),
    );
  }

  // Bệnh theo nhóm: mỗi nhóm một dòng tiêu đề nhỏ + các nút bệnh; chạm 1 lần chọn, chạm lần nữa bỏ chọn
  Widget conditionsField() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (fieldErrors['conditions'] != null) label('', error: fieldErrors['conditions']),
        for (final group in conditionGroups.entries) ...[
          label(group.key),
          Wrap(
            spacing: 8,
            runSpacing: 4,
            children: [
              for (final code in group.value)
                FilterChip(
                  label: Text(conditionLabels[code]!),
                  selected: conditions.contains(code),
                  onSelected: (isSelected) =>
                      setState(() => isSelected ? conditions.add(code) : conditions.remove(code)),
                ),
            ],
          ),
          const SizedBox(height: 12),
        ],
      ],
    );
  }

  // Mục 22 của Mẫu 03: "Bệnh khác (ghi rõ)"
  Widget otherConditionField() {
    return TextField(
      controller: otherConditionController,
      maxLines: 2,
      minLines: 1,
      decoration: InputDecoration(
        labelText: 'Bệnh khác (ghi rõ)',
        hintText: 'VD: Thoái hóa khớp gối, gút',
        errorText: fieldErrors['otherCondition'],
      ),
    );
  }

  // Câu hỏi Có / Không; chọn "Có" thì hiện ô ghi cụ thể bên dưới
  Widget yesNoField({
    required String question,
    required bool value,
    required ValueChanged<bool> onChanged,
    required TextEditingController controller,
    required String fieldLabel,
    required String hint,
    String? error,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(question),
        const SizedBox(height: 8),
        SegmentedButton<bool>(
          segments: const [
            ButtonSegment(value: false, label: Text('Không')),
            ButtonSegment(value: true, label: Text('Có')),
          ],
          selected: {value},
          showSelectedIcon: false,
          onSelectionChanged: (selected) => onChanged(selected.first),
        ),
        if (value) ...[
          const SizedBox(height: 12),
          TextField(
            controller: controller,
            maxLines: 4,
            minLines: 2,
            maxLength: 1000,
            decoration: InputDecoration(labelText: fieldLabel, hintText: hint, errorText: error),
          ),
        ],
      ],
    );
  }

  Widget familyHistoryField() {
    return yesNoField(
      question:
          'Trong gia đình có ai mắc bệnh truyền nhiễm, tim mạch, đái tháo đường, lao, hen, ung thư, động kinh, '
          'rối loạn tâm thần hoặc bệnh khác không?',
      value: hasFamilyHistory,
      onChanged: (value) => setState(() => hasFamilyHistory = value),
      controller: familyHistoryController,
      fieldLabel: 'Ghi cụ thể tên bệnh',
      hint: 'VD: Mẹ bị tai biến mạch máu não',
      error: fieldErrors['familyHistory'],
    );
  }

  Widget treatmentField() {
    return yesNoField(
      question: 'Ông (bà) có đang điều trị bệnh gì không?',
      value: inTreatment,
      onChanged: (value) => setState(() => inTreatment = value),
      controller: treatmentController,
      fieldLabel: 'Tên bệnh, thuốc đang dùng và liều lượng',
      hint: 'VD: Tăng huyết áp — Amlodipin 5 mg, 1 viên mỗi sáng',
      error: fieldErrors['treatment'],
    );
  }

  // Ô "Ghi chú cho trung tâm" (tối đa 1000 ký tự)
  Widget noteField() {
    return TextField(
      controller: noteController,
      maxLines: 4,
      minLines: 2,
      maxLength: 1000,
      decoration: InputDecoration(
        labelText: 'Ghi chú',
        hintText: 'Dị ứng thuốc, thói quen, lưu ý khi đến nhà (chó dữ, cửa khóa...)',
        errorText: fieldErrors['note'],
      ),
    );
  }

  // Nút "Lưu": đang lưu thì khóa và hiện vòng xoay nhỏ
  Widget saveButton() {
    return FilledButton(
      onPressed: saving ? null : saveElder,
      child: saving
          ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
          : Text(isEdit ? 'Lưu thay đổi' : 'Lưu hồ sơ'),
    );
  }

  // Nút "Xóa hồ sơ" màu đỏ (chỉ hiện khi sửa)
  Widget deleteButton() {
    return OutlinedButton.icon(
      onPressed: saving ? null : deleteElder,
      icon: const Icon(Icons.delete_outline),
      label: const Text('Xóa hồ sơ người cao tuổi'),
      style: OutlinedButton.styleFrom(foregroundColor: danger, minimumSize: const Size.fromHeight(48)),
    );
  }
}
