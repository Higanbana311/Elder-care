// SCR-F24 — Danh sách thuốc của người cao tuổi (nhắc uống thuốc).
// API #94 GET /elders/:id/medications · #97 POST /medications/:id/stop
//
// Mở từ: F06 (trang người cao tuổi) → dòng "Thuốc".
//
// Luồng chính:
//   Bước 1: Mở màn → tải danh sách thuốc. Lỗi → khung lỗi + "Thử lại". Chưa có thuốc → lời mời + nút thêm.
//   Bước 2: Thuốc đang uống xếp trên, thuốc đã ngừng xếp dưới (máy chủ đã xếp sẵn).
//   Bước 3: Chạm thẻ hoặc bấm "Thêm thuốc" → F25. Bấm "Lịch sử uống" ở góc trên → F26. Quay về thì tải lại.
//   Bước 4: Bấm "Ngừng thuốc" → hỏi lại → máy chủ ngừng nhắc, lịch sử uống vẫn giữ.
//
// Tên thuốc là dữ liệu sức khỏe nên dùng SecureScreen: chặn chụp / quay màn hình (như F08).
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
  // ---------- Trạng thái của màn hình ----------
  List<dynamic>? medications; // null = chưa tải xong
  ApiError? error; // lỗi khi tải. null = không có lỗi

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  Future<void> load() async {
    try {
      final loaded = await callApi('GET', '/elders/${widget.elderId}/medications');
      if (mounted) {
        setState(() {
          medications = loaded;
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      if (mounted) setState(() => error = apiError);
    }
  }

  // Bấm "Ngừng thuốc": hỏi lại rồi gọi #97
  Future<void> stopMedication(Map<String, dynamic> medication) async {
    final agreed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Ngừng thuốc'),
        content: Text('Máy sẽ không nhắc uống ${medication['name']} nữa. Lịch sử uống vẫn được giữ.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: danger),
            child: const Text('Ngừng thuốc'),
          ),
        ],
      ),
    );
    if (agreed != true) return;
    try {
      await callApi('POST', '/medications/${medication['id']}/stop');
      if (mounted) showToast(context, 'Đã ngừng thuốc', success: true);
      load();
    } on ApiError catch (apiError) {
      if (mounted) showToast(context, apiError.message);
    }
  }

  // ---------- Chuyển màn ----------

  Future<void> openScreen(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  void openForm([Map<String, dynamic>? medication]) =>
      openScreen(MedicationFormScreen(elderId: widget.elderId, medication: medication));

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final medications = this.medications;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Thuốc'),
        actions: [
          TextButton.icon(
            onPressed: () => openScreen(MedicationLogsScreen(elderId: widget.elderId)),
            icon: const Icon(Icons.history, size: 18),
            label: const Text('Lịch sử uống'),
          ),
        ],
      ),
      floatingActionButton: medications == null || medications.isEmpty
          ? null
          : FloatingActionButton.extended(onPressed: openForm, icon: const Icon(Icons.add), label: const Text('Thêm thuốc')),
      body: medications == null
          ? Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load))
          : RefreshIndicator(
              onRefresh: load,
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 96), // chừa chỗ cho nút "Thêm thuốc"
                children: [
                  if (medications.isEmpty) emptyMessage(),
                  for (final medication in medications) medicationCard(medication),
                ],
              ),
            ),
    );
  }

  Widget emptyMessage() => Padding(
    padding: const EdgeInsets.all(24),
    child: Column(
      children: [
        const Icon(Icons.medication_outlined, size: 56, color: primary),
        const SizedBox(height: 12),
        const Text(
          'Chưa có thuốc nào. Thêm thuốc và giờ uống, điện thoại của ông (bà) sẽ nhắc khi đến giờ.',
          textAlign: TextAlign.center,
        ),
        const SizedBox(height: 16),
        FilledButton.icon(onPressed: openForm, icon: const Icon(Icons.add), label: const Text('Thêm thuốc')),
      ],
    ),
  );

  // Thẻ một thuốc: tên, liều, giờ uống, khoảng ngày. Thuốc đã ngừng: chữ xám, không sửa được.
  Widget medicationCard(Map<String, dynamic> medication) {
    final bool active = medication['active'];
    final color = active ? primary : textMuted;
    final end = medication['endDate'];
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: active ? () => openForm(medication) : null,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(Icons.medication_outlined, color: color),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      medication['name'],
                      style: TextStyle(fontSize: 17, fontWeight: FontWeight.bold, color: active ? null : textMuted),
                    ),
                  ),
                  if (!active) const Text('Đã ngừng', style: TextStyle(color: textMuted)),
                ],
              ),
              const SizedBox(height: 4),
              Text('Mỗi lần ${medication['dose']}'),
              const SizedBox(height: 10),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [
                  for (final time in medication['times'])
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                      decoration: BoxDecoration(color: color.withValues(alpha: 0.1), borderRadius: BorderRadius.circular(8)),
                      child: Text(time, style: TextStyle(color: color, fontWeight: FontWeight.bold)),
                    ),
                ],
              ),
              const SizedBox(height: 10),
              Text(
                end == null
                    ? 'Từ ${formatDate(medication['startDate'])}, uống lâu dài'
                    : 'Từ ${formatDate(medication['startDate'])} đến ${formatDate(end)}',
                style: const TextStyle(color: textMuted),
              ),
              if (medication['note'] != null) Text(medication['note'], style: const TextStyle(color: textMuted)),
              if (active)
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton(
                    onPressed: () => stopMedication(medication),
                    style: TextButton.styleFrom(foregroundColor: danger),
                    child: const Text('Ngừng thuốc'),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
