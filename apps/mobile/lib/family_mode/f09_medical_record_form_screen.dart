// SCR-F09 — Thêm / sửa một lần khám sức khỏe (FR-11).
// Các ô theo Giấy khám sức khỏe Mẫu số 03: I. Khám thể lực · II. Khám lâm sàng · III. Khám cận lâm sàng · IV. Kết luận.
// Mọi ô kết quả đều không bắt buộc: chép ô nào có trên giấy khám, hoặc chỉ cần chụp ảnh giấy khám.
// API #19 POST /elders/:id/medical-records · #20 PUT /medical-records/:id · #21 DELETE /medical-records/:id (multipart)
// Tệp JPG / PNG / PDF ≤ 5 MB: chụp ảnh hoặc chọn tệp; tệp hiện có mở bằng URL có chữ ký (hạn 1 giờ).
//
// Mở từ: F08 (hồ sơ y tế) → nút "Thêm lần khám" (thêm mới) hoặc chạm một lần khám (sửa).
//
// Luồng chính:
//   Bước 1: Chọn ngày khám (bỏ trống = hôm nay), nơi khám, (tùy chọn) chụp ảnh giấy khám.
//   Bước 2: Nhập kết quả. Nhập chiều cao + cân nặng thì BMI tự tính ngay.
//   Bước 3: Bấm "Lưu" → gửi lên máy chủ. Thành công → báo "Đã lưu" và quay về F08.
//   Bước 4: Máy chủ báo sai ô nào → chữ đỏ dưới ô đó (nhóm đang thu gọn sẽ tự mở). Không nhập gì → khung đỏ đầu màn.
//   Khi sửa: có thêm nút "Xóa lần khám" → hỏi lại → xóa → quay về F08.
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

const maxFileBytes = 5 * 1024 * 1024; // V-FILE

// ---------- Nhãn các ô (trùng EXAM_NUMBERS, EXAM_TEXTS ở backend) — F08 dùng chung ----------

// II. Khám lâm sàng
const clinicalLabels = {
  'circulatory': 'Tuần hoàn',
  'respiratory': 'Hô hấp',
  'digestive': 'Tiêu hóa',
  'urogenital': 'Thận - tiết niệu - sinh dục',
  'endocrine': 'Nội tiết',
  'musculoskeletal': 'Cơ - xương - khớp',
  'neuro': 'Thần kinh',
  'mental': 'Tâm thần',
  'surgery': 'Ngoại khoa',
  'skin': 'Da liễu',
  'eye': 'Mắt (thị lực, bệnh về mắt)',
  'ent': 'Tai - mũi - họng',
  'dental': 'Răng - hàm - mặt',
};

// III. Khám cận lâm sàng: nhãn → gợi ý cách ghi
const labLabels = {
  'bloodCount': ('Huyết học (công thức máu)', 'VD: Bình thường'),
  'glucose': ('Đường máu', 'VD: 5,6 mmol/L'),
  'urea': ('Urê', 'VD: 5,2 mmol/L'),
  'creatinine': ('Creatinin', 'VD: 90 µmol/L'),
  'got': ('ASAT (GOT)', 'VD: 25 U/L'),
  'gpt': ('ALAT (GPT)', 'VD: 30 U/L'),
  'urine': ('Nước tiểu', 'VD: Bình thường'),
  'xray': ('X-quang tim phổi', 'VD: Tim phổi bình thường'),
  'otherTests': ('Cận lâm sàng khác', 'Điện tim, siêu âm...'),
};

// IV. Phân loại sức khỏe theo Bộ Y tế
const healthClassLabels = {'I': 'Rất khỏe', 'II': 'Khỏe', 'III': 'Trung bình', 'IV': 'Yếu', 'V': 'Rất yếu'};

/// Màu nhãn phân loại: I–II xanh, III cam, IV–V đỏ
Color healthClassColor(String healthClass) => switch (healthClass) {
  'I' || 'II' => const Color(0xFF2E9E5B),
  'III' => const Color(0xFFB26A00),
  _ => danger,
};

/// Phân loại BMI cho người châu Á (WHO): < 18,5 gầy · < 23 bình thường · < 25 thừa cân · còn lại béo phì
String bmiCategory(num bmi) => bmi < 18.5
    ? 'Gầy'
    : bmi < 23
    ? 'Bình thường'
    : bmi < 25
    ? 'Thừa cân'
    : 'Béo phì';

/// 54.5 → "54,5" · 160 → "160"
String formatNumber(num v) => (v % 1 == 0 ? v.toInt().toString() : v.toString()).replaceAll('.', ',');

/// Huyết áp từ 140/90 trở lên = cao
bool isHighBloodPressure(Map record) => (record['bpSys'] ?? 0) >= 140 || (record['bpDia'] ?? 0) >= 90;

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

  // Một controller cho mỗi ô gõ chữ / số, theo tên trường của API. Khi sửa: điền sẵn giá trị cũ.
  late final Map<String, TextEditingController> inputs = {
    for (final key in [
      'place',
      'height',
      'weight',
      'pulse',
      'bpSys',
      'bpDia',
      ...clinicalLabels.keys,
      ...labLabels.keys,
      'conclusion',
    ])
      key: TextEditingController(text: textOf(widget.record?[key])),
  };
  late String? recordDate = widget.record?['recordDate']; // "YYYY-MM-DD"; null = hôm nay (backend)
  late String? healthClass = widget.record?['healthClass']; // 'I'…'V'; null = chưa phân loại
  late Map<String, dynamic>? currentFile =
      widget.record?['file']; // tệp đang lưu trên server. null = không có / đã bấm bỏ
  List<int>? newFileBytes; // tệp mới chọn, chưa gửi. null = chưa chọn tệp mới
  String? newFileName; // tên tệp mới chọn. null = chưa chọn tệp mới
  bool saving = false; // true = đang lưu (nút hiện vòng xoay, khóa nút Lưu và Xóa)
  Map<String, String?> fieldErrors = {}; // câu lỗi dưới từng ô, vd {'pulse': 'Nhập số từ 20 đến 250'}

  bool get isEdit => widget.record != null; // true = đang sửa, false = đang thêm mới

  // Giá trị từ API → chữ trong ô: null → '', 54.5 → '54,5'
  static String textOf(dynamic value) => value == null ? '' : (value is num ? formatNumber(value) : '$value');

  // BMI tính ngay từ 2 ô chiều cao, cân nặng (chưa đủ / sai số → null)
  num? get bmi {
    final height = num.tryParse(inputs['height']!.text.replaceAll(',', '.'));
    final weight = num.tryParse(inputs['weight']!.text.replaceAll(',', '.'));
    if (height == null || weight == null || height < 50) return null;
    return (weight / (height / 100 * height / 100) * 10).round() / 10;
  }

  // ---------- Chọn ngày, chọn tệp ----------

  // Mở lịch chọn ngày khám (không cho chọn ngày tương lai). Chạy khi chạm ô "Ngày khám".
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
      fieldErrors = {...fieldErrors, 'file': null, 'exam': null};
    });
  }

  // Mở camera chụp ảnh. Chạy khi bấm "Chụp ảnh".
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
    if (!opened && mounted) showToast(context, 'Không mở được tệp');
  }

  // Tệp mới → phần multipart; backend nhận loại tệp theo contentType (V-FILE)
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
      'recordDate': recordDate ?? '',
      for (final input in inputs.entries) input.key: input.value.text.trim(),
      'healthClass': healthClass ?? '',
      if (newFileBytes != null) 'file': makeUploadFile(),
      if (removeOldFile) 'removeFile': 'true',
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
    } on ApiError catch (apiError) {
      if (!mounted) return;
      if (apiError.code == 'VALIDATION_ERROR') {
        fieldErrors = {
          for (final field in [...inputs.keys, 'recordDate', 'healthClass', 'file', 'exam'])
            field: apiError.fieldError(field),
        };
        showToast(context, 'Vui lòng kiểm tra các ô báo đỏ');
      } else {
        showToast(context, apiError.message);
      }
    }
    if (mounted) setState(() => saving = false);
  }

  // Hỏi lại rồi xóa lần khám. Chạy khi bấm "Xóa lần khám" (chỉ có khi đang sửa).
  Future<void> deleteRecord() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Xóa lần khám'),
        content: Text('Xóa kết quả khám ngày ${formatDate(widget.record!['recordDate'])} và ảnh giấy khám?'),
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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(isEdit ? 'Sửa lần khám' : 'Thêm lần khám')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        children: [
          if (fieldErrors['exam'] != null) emptyExamBanner(),
          section(Icons.event_note_outlined, 'Thông tin lần khám', [
            dateField(),
            textInput('place', 'Nơi khám', hint: 'VD: Bệnh viện Nhân dân 115'),
          ]),
          section(Icons.photo_camera_outlined, 'Ảnh giấy khám', [
            fileField(),
          ], subtitle: 'Chụp lại giấy khám để giữ bản gốc. Đã có ảnh thì các ô bên dưới không bắt buộc.'),
          section(Icons.monitor_weight_outlined, 'I. Khám thể lực', [
            Row(
              children: [
                Expanded(child: numberInput('height', 'Chiều cao', 'cm', onChanged: () => setState(() {}))),
                const SizedBox(width: 12),
                Expanded(child: numberInput('weight', 'Cân nặng', 'kg', onChanged: () => setState(() {}))),
              ],
            ),
            bmiBox(),
            numberInput('pulse', 'Mạch', 'lần/phút'),
            Row(
              children: [
                Expanded(child: numberInput('bpSys', 'Huyết áp tâm thu', 'mmHg')),
                const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 8),
                  child: Text('/', style: TextStyle(fontSize: 24)),
                ),
                Expanded(child: numberInput('bpDia', 'Tâm trương', 'mmHg')),
              ],
            ),
          ]),
          collapsibleSection(
            Icons.medical_services_outlined,
            'II. Khám lâm sàng',
            'Nội khoa, ngoại khoa, mắt, tai mũi họng...',
            [for (final entry in clinicalLabels.entries) textInput(entry.key, entry.value, lines: 2)],
          ),
          collapsibleSection(Icons.science_outlined, 'III. Khám cận lâm sàng', 'Xét nghiệm máu, nước tiểu, X-quang', [
            for (final entry in labLabels.entries) textInput(entry.key, entry.value.$1, hint: entry.value.$2),
          ]),
          section(Icons.fact_check_outlined, 'IV. Kết luận', [
            healthClassField(),
            textInput(
              'conclusion',
              'Tình trạng sức khỏe, bệnh tật',
              hint: 'VD: Tăng huyết áp độ 1, đái tháo đường type 2',
              lines: 3,
            ),
          ]),
          if (isEdit) deleteButton(),
        ],
      ),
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

  // Thẻ thu gọn được (lâm sàng, cận lâm sàng — nhiều ô, ít khi đủ). Mở sẵn khi đã có dữ liệu hoặc có ô báo lỗi.
  Widget collapsibleSection(IconData icon, String title, String subtitle, List<TextField> fields) {
    final hasData = fields.any((field) => field.controller!.text.isNotEmpty);
    final hasError = fields.any((field) => field.decoration?.errorText != null);
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      clipBehavior: Clip.antiAlias,
      child: ExpansionTile(
        key: ValueKey('$title-$hasError'), // có lỗi mới → vẽ lại để tự mở ra
        initiallyExpanded: hasData || hasError,
        leading: Icon(icon, color: primary),
        title: Text(title, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
        subtitle: Text(subtitle, style: const TextStyle(color: textMuted)),
        childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        children: [for (final field in fields) Padding(padding: const EdgeInsets.only(top: 12), child: field)],
      ),
    );
  }

  // Khung đỏ đầu màn khi chưa nhập kết quả nào và cũng không có ảnh
  Widget emptyExamBanner() {
    return Card(
      color: const Color(0xFFFCE8E6),
      margin: const EdgeInsets.only(bottom: 12),
      child: ListTile(
        leading: const Icon(Icons.error_outline, color: danger),
        title: Text(fieldErrors['exam']!, style: const TextStyle(color: danger)),
      ),
    );
  }

  // Ô chữ theo tên trường API
  TextField textInput(String key, String label, {String? hint, int lines = 1}) {
    return TextField(
      controller: inputs[key],
      minLines: 1,
      maxLines: lines,
      decoration: InputDecoration(labelText: label, hintText: hint, errorText: fieldErrors[key]),
    );
  }

  // Ô số có đơn vị ở cuối; bàn phím số có dấu thập phân
  Widget numberInput(String key, String label, String unit, {VoidCallback? onChanged}) {
    return TextField(
      controller: inputs[key],
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      onChanged: onChanged == null ? null : (_) => onChanged(),
      decoration: InputDecoration(labelText: label, suffixText: unit, errorText: fieldErrors[key]),
    );
  }

  // BMI tự tính + phân loại; chưa đủ chiều cao, cân nặng thì nhắc
  Widget bmiBox() {
    final value = bmi;
    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: const Color(0xFFD3ECEE), borderRadius: BorderRadius.circular(12)),
      child: Row(
        children: [
          const Icon(Icons.calculate_outlined, color: primary),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              value == null
                  ? 'BMI tự tính khi nhập chiều cao và cân nặng'
                  : 'BMI ${formatNumber(value)} · ${bmiCategory(value)}',
              style: TextStyle(fontWeight: value == null ? null : FontWeight.bold),
            ),
          ),
        ],
      ),
    );
  }

  // Ô ngày khám: chạm để mở lịch; chưa chọn thì hiện "Hôm nay".
  Widget dateField() {
    return InkWell(
      onTap: pickDate,
      child: InputDecorator(
        decoration: InputDecoration(
          labelText: 'Ngày khám',
          errorText: fieldErrors['recordDate'],
          suffixIcon: const Icon(Icons.calendar_month_outlined),
        ),
        child: Text(recordDate == null ? 'Hôm nay' : formatDate(recordDate)),
      ),
    );
  }

  // Phân loại sức khỏe: 5 nút Loại I…V, chạm lại nút đang chọn để bỏ chọn
  Widget healthClassField() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          fieldErrors['healthClass'] ?? 'Phân loại sức khỏe (theo Bộ Y tế)',
          style: TextStyle(color: fieldErrors['healthClass'] == null ? textMuted : danger, fontWeight: FontWeight.w500),
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 4,
          children: [
            for (final option in healthClassLabels.entries)
              ChoiceChip(
                label: Text('Loại ${option.key} · ${option.value}'),
                selected: healthClass == option.key,
                onSelected: (isSelected) => setState(() => healthClass = isSelected ? option.key : null),
              ),
          ],
        ),
      ],
    );
  }

  // Ô tệp đính kèm: dòng tệp (mới chọn / đang có / chưa có) + 2 nút "Chụp ảnh", "Chọn tệp".
  Widget fileField() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (newFileName != null)
          fileRow(
            newFileName!,
            onRemove: () => setState(() {
              newFileBytes = null;
              newFileName = null;
            }),
          )
        else if (currentFile != null)
          fileRow(
            currentFile!['originalName'] ?? 'Xem tệp',
            onOpen: openCurrentFile,
            onRemove: () => setState(() => currentFile = null),
          )
        else
          const Text('Chưa có ảnh (JPG, PNG hoặc PDF ≤ 5 MB)', style: TextStyle(color: textMuted)),
        if (fieldErrors['file'] != null) Text(fieldErrors['file']!, style: const TextStyle(color: danger)),
        const SizedBox(height: 8),
        Row(
          children: [
            Expanded(
              child: OutlinedButton.icon(
                onPressed: takePhoto,
                icon: const Icon(Icons.photo_camera),
                label: const Text('Chụp ảnh'),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: OutlinedButton.icon(
                onPressed: chooseFile,
                icon: const Icon(Icons.folder_open),
                label: const Text('Chọn tệp'),
              ),
            ),
          ],
        ),
      ],
    );
  }

  // Dòng một tệp: tên (chạm để mở nếu đã lưu trên server) + nút ✕ để bỏ (xóa thật khi bấm Lưu)
  Widget fileRow(String name, {VoidCallback? onOpen, required VoidCallback onRemove}) {
    return Row(
      children: [
        const Icon(Icons.attach_file),
        Expanded(
          child: onOpen == null
              ? Text(name, overflow: TextOverflow.ellipsis)
              : TextButton(
                  onPressed: onOpen,
                  style: TextButton.styleFrom(alignment: Alignment.centerLeft),
                  child: Text(name, overflow: TextOverflow.ellipsis),
                ),
        ),
        IconButton(tooltip: 'Bỏ tệp', icon: const Icon(Icons.close), onPressed: onRemove),
      ],
    );
  }

  // Nút "Lưu": khi đang lưu thì khóa nút và hiện vòng xoay.
  Widget saveButton() {
    return FilledButton(
      onPressed: saving ? null : saveRecord,
      child: saving
          ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
          : const Text('Lưu kết quả khám'),
    );
  }

  // Nút "Xóa lần khám" màu đỏ (chỉ hiện khi đang sửa).
  Widget deleteButton() {
    return OutlinedButton.icon(
      onPressed: saving ? null : deleteRecord,
      icon: const Icon(Icons.delete_outline),
      label: const Text('Xóa lần khám'),
      style: OutlinedButton.styleFrom(foregroundColor: danger, minimumSize: const Size.fromHeight(48)),
    );
  }
}
