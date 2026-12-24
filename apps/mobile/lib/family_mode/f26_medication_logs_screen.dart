// SCR-F26 — Lịch sử uống thuốc theo ngày (nhắc uống thuốc).
// API #98 GET /elders/:id/medication-logs?date=YYYY-MM-DD
//
// Mở từ: F24 → "Lịch sử uống", hoặc chạm thông báo "chưa uống thuốc" (MEDICATION_MISSED).
//
// Luồng chính:
//   Bước 1: Mở màn → tải các liều của hôm nay, theo giờ tăng dần.
//   Bước 2: Bấm mũi tên trái / phải hoặc chạm ngày để xem ngày khác (không xem được ngày tương lai).
//   Bước 3: Mỗi liều hiện: Đã uống (kèm giờ bấm), Chờ uống, hoặc Bỏ liều.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/push.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';

class MedicationLogsScreen extends StatefulWidget {
  const MedicationLogsScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<MedicationLogsScreen> createState() => _MedicationLogsScreenState();
}

// RefreshOnPush: đang mở mà có thông báo bỏ liều → tự tải lại
class _MedicationLogsScreenState extends State<MedicationLogsScreen> with SecureScreen, RefreshOnPush {
  // ---------- Trạng thái của màn hình ----------
  DateTime day = DateUtils.dateOnly(DateTime.now()); // ngày đang xem
  List<dynamic>? logs; // null = đang tải
  ApiError? error;

  bool get isToday => !day.isBefore(DateUtils.dateOnly(DateTime.now()));

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  @override
  Future<void> load() async {
    final asked = day; // bấm đổi ngày nhanh: chỉ nhận kết quả của ngày đang xem
    try {
      final loaded = await callApi('GET', '/elders/${widget.elderId}/medication-logs?date=${day.toIso8601String().substring(0, 10)}');
      if (mounted && asked == day) {
        setState(() {
          logs = loaded;
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      if (mounted && asked == day) setState(() => error = apiError);
    }
  }

  void showDay(DateTime newDay) {
    setState(() {
      day = DateUtils.dateOnly(newDay);
      logs = null;
      error = null;
    });
    load();
  }

  Future<void> pickDay() async {
    final picked = await showDatePicker(context: context, initialDate: day, firstDate: DateTime(2020), lastDate: DateTime.now());
    if (picked != null) showDay(picked);
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final logs = this.logs;
    return Scaffold(
      appBar: AppBar(title: const Text('Lịch sử uống thuốc')),
      body: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              IconButton(
                tooltip: 'Ngày trước',
                icon: const Icon(Icons.chevron_left),
                onPressed: () => showDay(DateUtils.addDaysToDate(day, -1)),
              ),
              TextButton(
                onPressed: pickDay,
                child: Text(
                  isToday ? 'Hôm nay' : formatDate(day.toIso8601String()),
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                ),
              ),
              IconButton(
                tooltip: 'Ngày sau',
                icon: const Icon(Icons.chevron_right),
                onPressed: isToday ? null : () => showDay(DateUtils.addDaysToDate(day, 1)),
              ),
            ],
          ),
          Expanded(
            child: logs == null
                ? Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load))
                : RefreshIndicator(
                    onRefresh: load,
                    child: ListView(
                      padding: const EdgeInsets.all(16),
                      children: [
                        if (logs.isEmpty)
                          const Padding(
                            padding: EdgeInsets.all(32),
                            child: Text(
                              'Không có liều nào trong ngày này. Liều chưa tới giờ sẽ hiện khi đến giờ uống.',
                              textAlign: TextAlign.center,
                              style: TextStyle(color: textMuted),
                            ),
                          ),
                        for (final log in logs) logCard(log),
                      ],
                    ),
                  ),
          ),
        ],
      ),
    );
  }

  // Một liều: giờ phải uống, tên thuốc, trạng thái có màu
  Widget logCard(Map<String, dynamic> log) {
    final (IconData icon, String text, Color color) = switch (log['status']) {
      'TAKEN' => (Icons.check_circle_outline, 'Đã uống lúc ${clock(log['takenAt'])}', const Color(0xFF2E9E5B)),
      'MISSED' => (Icons.cancel_outlined, 'Bỏ liều', danger),
      _ => (Icons.schedule, 'Chờ uống', const Color(0xFFB26A00)),
    };
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        leading: Text(clock(log['scheduledAt']), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        title: Text(log['name']),
        subtitle: Text('${log['dose']}\n$text', style: TextStyle(color: color)),
        isThreeLine: true,
        trailing: Icon(icon, color: color),
      ),
    );
  }

  // "2026-12-23T01:00:00.000Z" → "08:00"
  String clock(String iso) => formatDateTime(iso).split(' ').last;
}
