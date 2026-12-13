// SCR-F08 — Hồ sơ y tế (FR-11), theo Giấy khám sức khỏe Mẫu số 03.
// API #12 GET /elders/:id (tiền sử bệnh) · #18 GET /elders/:id/medical-records (các lần khám)
//
// Bố cục từ trên xuống:
//   1. Thẻ "Tiền sử bệnh": nhóm máu, bệnh bản thân, tiền sử gia đình, đang điều trị / thuốc. Nút "Sửa" → F05.
//   2. "Các lần khám sức khỏe", mới nhất trước. Mỗi thẻ: ngày, nơi khám, nhãn phân loại sức khỏe,
//      các chỉ số chính (huyết áp — đỏ khi cao, mạch, BMI, đường máu), kết luận, 📎 nếu có ảnh giấy khám.
//      Chạm thẻ → F09 sửa. Nút "Thêm lần khám" → F09 thêm.
//
// Mở từ: F06 (trang người cao tuổi) → mục "Hồ sơ y tế".
//
// Luồng chính:
//   Bước 1: Mở màn → tải tiền sử bệnh và các lần khám cùng lúc (hiện vòng xoay trong lúc chờ).
//   Bước 2: Lỗi → khung lỗi + nút "Thử lại".
//   Bước 3: Hiện thẻ tiền sử rồi danh sách lần khám; chưa có lần khám → lời mời + nút thêm. Kéo xuống để tải lại.
//   Bước 4: Quay về từ F05 / F09 → tự tải lại.
//
// Màn này có dữ liệu nhạy cảm nên dùng SecureScreen: chặn chụp / quay màn hình.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';
import 'f05_elder_form_screen.dart';
import 'f09_medical_record_form_screen.dart';

class MedicalRecordsScreen extends StatefulWidget {
  const MedicalRecordsScreen({super.key, required this.elderId});

  final String elderId; // id người già đang xem

  @override
  State<MedicalRecordsScreen> createState() => _MedicalRecordsScreenState();
}

// "with SecureScreen": gắn thêm khả năng chặn chụp màn hình khi màn này đang mở.
class _MedicalRecordsScreenState extends State<MedicalRecordsScreen> with SecureScreen {
  // ---------- Trạng thái của màn hình ----------
  Map<String, dynamic>? elder; // NCT (có tiền sử bệnh). null = chưa tải xong
  List<dynamic>? records; // các lần khám, mới trước (backend). null = chưa tải xong
  ApiError? error; // lỗi khi tải. null = không có lỗi

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  // Tải NCT + các lần khám cùng lúc. Chạy khi mở màn, "Thử lại", kéo xuống, quay về từ F05 / F09.
  Future<void> load() async {
    try {
      final results = await Future.wait([
        callApi('GET', '/elders/${widget.elderId}'),
        callApi('GET', '/elders/${widget.elderId}/medical-records'),
      ]);
      if (mounted) {
        setState(() {
          elder = results[0];
          records = results[1];
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      if (mounted) setState(() => error = apiError);
    }
  }

  // ---------- Chuyển màn ----------

  // Mở một màn (F05 / F09), quay về thì tải lại
  Future<void> openScreen(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  void openExamForm([Map<String, dynamic>? record]) =>
      openScreen(MedicalRecordFormScreen(elderId: widget.elderId, record: record));

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final elder = this.elder;
    final records = this.records;
    return Scaffold(
      appBar: AppBar(title: const Text('Hồ sơ y tế')),
      floatingActionButton: records == null || records.isEmpty
          ? null
          : FloatingActionButton.extended(
              onPressed: openExamForm,
              icon: const Icon(Icons.add),
              label: const Text('Thêm lần khám'),
            ),
      body: elder == null || records == null
          ? Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load))
          : RefreshIndicator(
              onRefresh: load,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
                children: [
                  historyCard(elder),
                  const SizedBox(height: 20),
                  sectionTitle(records.isEmpty ? 'Các lần khám sức khỏe' : 'Các lần khám sức khỏe (${records.length})'),
                  if (records.isEmpty) emptyExams(),
                  for (final record in records) examCard(record),
                ],
              ),
            ),
    );
  }

  Widget sectionTitle(String text) => Padding(
    padding: const EdgeInsets.only(left: 4, bottom: 8),
    child: Text(
      text,
      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: textMuted),
    ),
  );

  // 1. Thẻ tiền sử bệnh (khai ở F05)
  Widget historyCard(Map<String, dynamic> elder) {
    final names = conditionNames(elder);
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 8, 8, 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                const Icon(Icons.healing_outlined, color: primary),
                const SizedBox(width: 8),
                const Expanded(
                  child: Text('Tiền sử bệnh', style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
                ),
                TextButton.icon(
                  icon: const Icon(Icons.edit_outlined, size: 18),
                  label: const Text('Sửa'),
                  onPressed: () => openScreen(ElderFormScreen(elder: elder)),
                ),
              ],
            ),
            historyRow('Nhóm máu', elder['bloodType'] ?? 'Chưa rõ'),
            Padding(
              padding: const EdgeInsets.only(top: 8, right: 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Bản thân', style: TextStyle(color: textMuted)),
                  const SizedBox(height: 4),
                  if (names.isEmpty)
                    const Text('Chưa khai bệnh nào')
                  else
                    Wrap(spacing: 6, runSpacing: 6, children: [for (final name in names) conditionChip(name)]),
                ],
              ),
            ),
            historyRow('Gia đình', elder['familyHistory'] ?? 'Không có'),
            historyRow('Đang điều trị', elder['treatment'] ?? 'Không'),
          ],
        ),
      ),
    );
  }

  // Một dòng nhãn xám + nội dung
  Widget historyRow(String label, String value) => Padding(
    padding: const EdgeInsets.only(top: 8, right: 8),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(color: textMuted)),
        const SizedBox(height: 2),
        Text(value, style: const TextStyle(fontSize: 15)),
      ],
    ),
  );

  Widget conditionChip(String name) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    decoration: BoxDecoration(color: const Color(0xFFFCE8E6), borderRadius: BorderRadius.circular(16)),
    child: Text(name, style: const TextStyle(color: danger)),
  );

  // Chưa có lần khám nào: lời giải thích + nút thêm
  Widget emptyExams() {
    return Card(
      margin: EdgeInsets.zero,
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            const Icon(Icons.assignment_outlined, size: 48, color: primary),
            const SizedBox(height: 12),
            const Text(
              'Chưa có lần khám nào. Chụp hoặc chép kết quả từ giấy khám sức khỏe để trung tâm '
              'nắm rõ tình trạng của ông (bà) khi có sự cố.',
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            FilledButton.icon(onPressed: openExamForm, icon: const Icon(Icons.add), label: const Text('Thêm lần khám')),
          ],
        ),
      ),
    );
  }

  // 2. Thẻ một lần khám. Chạm → F09 sửa.
  Widget examCard(Map<String, dynamic> record) {
    final String? healthClass = record['healthClass'];
    final num? bmi = record['bmi'];
    final metrics = [
      if (record['bpSys'] != null && record['bpDia'] != null)
        metric('Huyết áp ${record['bpSys']}/${record['bpDia']}', alert: isHighBloodPressure(record)),
      if (record['pulse'] != null) metric('Mạch ${formatNumber(record['pulse'])}'),
      if (bmi != null) metric('BMI ${formatNumber(bmi)} · ${bmiCategory(bmi)}', alert: bmi < 18.5 || bmi >= 25),
      if (record['glucose'] != null) metric('Đường máu ${record['glucose']}'),
    ];
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => openExamForm(record),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.event_note_outlined, color: primary, size: 20),
                  const SizedBox(width: 6),
                  Text(
                    formatDate(record['recordDate']),
                    style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold),
                  ),
                  const Spacer(),
                  if (healthClass != null) classBadge(healthClass),
                ],
              ),
              if (record['place'] != null) ...[
                const SizedBox(height: 2),
                Text(record['place'], style: const TextStyle(color: textMuted)),
              ],
              if (metrics.isNotEmpty) ...[
                const SizedBox(height: 10),
                Wrap(spacing: 6, runSpacing: 6, children: metrics),
              ],
              if (record['conclusion'] != null) ...[
                const SizedBox(height: 10),
                Text(record['conclusion'], maxLines: 2, overflow: TextOverflow.ellipsis),
              ],
              if (record['file'] != null) ...[
                const SizedBox(height: 8),
                const Row(
                  children: [
                    Icon(Icons.attach_file, size: 16, color: textMuted),
                    SizedBox(width: 4),
                    Text('Có ảnh giấy khám', style: TextStyle(color: textMuted)),
                  ],
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }

  // Ô chỉ số nhỏ; alert = ngoài ngưỡng bình thường → nền đỏ nhạt
  Widget metric(String text, {bool alert = false}) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
    decoration: BoxDecoration(
      color: alert ? const Color(0xFFFCE8E6) : const Color(0xFFEEF2F3),
      borderRadius: BorderRadius.circular(8),
    ),
    child: Text(
      text,
      style: TextStyle(color: alert ? danger : null, fontWeight: FontWeight.w500),
    ),
  );

  // Nhãn "Loại III · Trung bình" theo màu phân loại
  Widget classBadge(String healthClass) {
    final color = healthClassColor(healthClass);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(color: color.withValues(alpha: 0.12), borderRadius: BorderRadius.circular(16)),
      child: Text(
        'Loại $healthClass · ${healthClassLabels[healthClass]}',
        style: TextStyle(color: color, fontWeight: FontWeight.bold),
      ),
    );
  }
}
