// SCR-F24 — Danh sách thuốc của người cao tuổi (nhắc uống thuốc).
//
// Mở từ: F06 (trang người cao tuổi) → dòng "Thuốc".
//
// Mỗi nút làm gì:
//   Mở màn             → loadMedications()  → API #94 GET /elders/:id/medications
//   Nút "Thêm thuốc"   → openForm(null)     → mở F25 (form trống)
//   Chạm vào một thuốc → openForm(thuốc)    → mở F25 (form điền sẵn)
//   Nút "Ngừng thuốc"  → stopMedication()   → hỏi lại → API #97 POST /medications/:id/stop
//   Nút "Lịch sử uống" → openHistory()      → mở F26
//
// SecureScreen: chặn chụp màn hình, vì tên thuốc là dữ liệu sức khỏe (như F08).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';
import 'f25_medication_form_screen.dart';
import 'f26_medication_logs_screen.dart';

class MedicationsScreen extends StatefulWidget {
  const MedicationsScreen({super.key, required this.elderId});

  final String elderId; // id người cao tuổi đang xem

  @override
  State<MedicationsScreen> createState() => _MedicationsScreenState();
}

class _MedicationsScreenState extends State<MedicationsScreen> with SecureScreen {
  // ---------- Dữ liệu của màn hình ----------
  bool loading = true; // đang tải lần đầu
  ApiError? error; // lỗi khi tải, null = không có lỗi
  List<dynamic> medications = []; // danh sách thuốc máy chủ trả về

  // Chạy một lần khi mở màn
  @override
  void initState() {
    super.initState();
    loadMedications();
  }

  // ---------- Gọi máy chủ ----------

  // Tải danh sách thuốc (API #94)
  Future<void> loadMedications() async {
    try {
      final result = await callApi('GET', '/elders/${widget.elderId}/medications');
      if (!mounted) return; // người dùng đã thoát màn này → thôi
      setState(() {
        medications = result;
        error = null;
        loading = false;
      });
    } on ApiError catch (e) {
      if (!mounted) return;
      setState(() {
        error = e;
        loading = false;
      });
    }
  }

  // Bấm "Ngừng thuốc": hỏi lại, đồng ý thì gọi API #97
  Future<void> stopMedication(Map<String, dynamic> medication) async {
    final agreed = await askToStop(medication['name']);
    if (agreed != true) return;

    try {
      await callApi('POST', '/medications/${medication['id']}/stop');
      if (!mounted) return;
      showToast(context, 'Đã ngừng thuốc', success: true);
      loadMedications(); // tải lại để thuốc chuyển xuống nhóm "Đã ngừng"
    } on ApiError catch (e) {
      if (!mounted) return;
      showToast(context, e.message);
    }
  }

  // Hộp thoại hỏi lại. Trả true khi bấm "Ngừng thuốc".
  Future<bool?> askToStop(String name) {
    return showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Ngừng thuốc'),
        content: Text('Máy sẽ không nhắc uống $name nữa. Lịch sử uống vẫn được giữ.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Ngừng thuốc', style: TextStyle(color: danger)),
          ),
        ],
      ),
    );
  }

  // ---------- Mở màn khác ----------

  // Mở F25. medication = null là thêm mới, có medication là sửa. Quay về thì tải lại danh sách.
  Future<void> openForm(Map<String, dynamic>? medication) async {
    final screen = MedicationFormScreen(elderId: widget.elderId, medication: medication);
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    loadMedications();
  }

  // Mở F26
  void openHistory() {
    final screen = MedicationLogsScreen(elderId: widget.elderId);
    Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Thuốc'),
        actions: [TextButton(onPressed: openHistory, child: const Text('Lịch sử uống'))],
      ),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: () => openForm(null),
        icon: const Icon(Icons.add),
        label: const Text('Thêm thuốc'),
      ),
      body: buildBody(),
    );
  }

  // Phần giữa màn hình: đang tải, lỗi, trống, hoặc danh sách
  Widget buildBody() {
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error != null) return ErrorView(error!, onRetry: loadMedications);

    return RefreshIndicator(
      onRefresh: loadMedications, // kéo xuống để tải lại
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96), // 96: chừa chỗ cho nút "Thêm thuốc"
        children: [
          if (medications.isEmpty) buildEmptyMessage(),
          for (final medication in medications) buildMedicationCard(medication),
        ],
      ),
    );
  }

  Widget buildEmptyMessage() {
    return const Padding(
      padding: EdgeInsets.all(24),
      child: Text(
        'Chưa có thuốc nào. Thêm thuốc và giờ uống, điện thoại của ông (bà) sẽ nhắc khi đến giờ.',
        textAlign: TextAlign.center,
      ),
    );
  }

  // Thẻ của một thuốc
  Widget buildMedicationCard(Map<String, dynamic> medication) {
    final bool active = medication['active']; // false = đã ngừng
    final List<dynamic> times = medication['times']; // ví dụ ["08:00", "20:00"]
    final String? note = medication['note'];

    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: InkWell(
        onTap: active ? () => openForm(medication) : null, // thuốc đã ngừng thì không sửa được
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(medication['name'], style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
              Text('Mỗi lần ${medication['dose']}'),
              const SizedBox(height: 8),
              Text(
                'Giờ uống: ${times.join(', ')}',
                style: const TextStyle(color: primary, fontWeight: FontWeight.bold),
              ),
              const SizedBox(height: 8),
              Text(daysText(medication), style: const TextStyle(color: textMuted)),
              if (note != null) Text(note, style: const TextStyle(color: textMuted)),
              if (isFinished(medication)) const Text('Đã hết ngày uống', style: TextStyle(color: danger)),
              if (active == false) const Text('Đã ngừng', style: TextStyle(color: danger)),
              if (active)
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton(
                    onPressed: () => stopMedication(medication),
                    child: const Text('Ngừng thuốc', style: TextStyle(color: danger)),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  // Khoảng ngày uống, ví dụ "Từ 24/12/2026 đến 30/12/2026"
  String daysText(Map<String, dynamic> medication) {
    final start = formatDate(medication['startDate']);
    if (medication['endDate'] == null) return 'Từ $start, uống lâu dài';
    final end = formatDate(medication['endDate']);
    return 'Từ $start đến $end';
  }

  // Thuốc chưa bấm ngừng nhưng đã qua ngày kết thúc → máy không nhắc nữa
  bool isFinished(Map<String, dynamic> medication) {
    if (medication['active'] == false) return false;
    if (medication['endDate'] == null) return false;
    final today = DateUtils.dateOnly(DateTime.now()); // hôm nay lúc 0 giờ
    return DateTime.parse(medication['endDate']).isBefore(today);
  }
}
