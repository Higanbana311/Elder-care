// SCR-F26 — Lịch sử uống thuốc theo ngày (nhắc uống thuốc).
//
// Mở từ: F24 → "Lịch sử uống", hoặc chạm thông báo "chưa uống thuốc" (MEDICATION_MISSED).
//
// Mỗi nút làm gì:
//   Mở màn              → load()          → API #98 GET /elders/:id/medication-logs?date=2026-12-24
//   Mũi tên trái / phải → changeDay()     → lùi / tiến một ngày rồi load() lại
//   Chạm vào ngày       → pickDay()       → mở lịch rồi load() lại
//
// Mỗi dòng là một liều: "Đã uống lúc …", "Chờ uống" hoặc "Bỏ liều".
// RefreshOnPush: đang mở màn mà có thông báo mới thì tự gọi load().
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

class _MedicationLogsScreenState extends State<MedicationLogsScreen> with SecureScreen, RefreshOnPush {
  // ---------- Dữ liệu của màn hình ----------
  DateTime day = DateUtils.dateOnly(DateTime.now()); // ngày đang xem (dateOnly: bỏ phần giờ phút)
  bool loading = true;
  ApiError? error;
  List<dynamic> logs = []; // các liều trong ngày

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  @override
  Future<void> load() async {
    final askedDay = day; // nhớ ngày lúc bắt đầu hỏi
    final date = askedDay.toIso8601String().substring(0, 10); // "2026-12-24"
    try {
      final result = await callApi('GET', '/elders/${widget.elderId}/medication-logs?date=$date');
      if (!mounted) return;
      if (askedDay != day) return; // trong lúc chờ, người dùng đã chuyển sang ngày khác → bỏ kết quả này
      setState(() {
        logs = result;
        error = null;
        loading = false;
      });
    } on ApiError catch (e) {
      if (!mounted) return;
      if (askedDay != day) return;
      setState(() {
        error = e;
        loading = false;
      });
    }
  }

  // ---------- Đổi ngày ----------

  void changeDay(DateTime newDay) {
    setState(() {
      day = newDay;
      loading = true;
    });
    load();
  }

  Future<void> pickDay() async {
    final picked = await showDatePicker(
      context: context,
      initialDate: day,
      firstDate: DateTime(2020),
      lastDate: DateTime.now(), // không xem được ngày tương lai
    );
    if (picked != null) changeDay(picked);
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Lịch sử uống thuốc')),
      body: Column(
        children: [
          buildDayBar(),
          Expanded(child: buildBody()),
        ],
      ),
    );
  }

  // Hàng chọn ngày:  <  Hôm nay  >
  Widget buildDayBar() {
    final isToday = day == DateUtils.dateOnly(DateTime.now());
    final previousDay = DateTime(day.year, day.month, day.day - 1);
    final nextDay = DateTime(day.year, day.month, day.day + 1);

    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        IconButton(
          tooltip: 'Ngày trước',
          icon: const Icon(Icons.chevron_left),
          onPressed: () => changeDay(previousDay),
        ),
        TextButton(
          onPressed: pickDay,
          child: Text(isToday ? 'Hôm nay' : formatDate(day.toIso8601String()), style: const TextStyle(fontSize: 18)),
        ),
        IconButton(
          tooltip: 'Ngày sau',
          icon: const Icon(Icons.chevron_right),
          onPressed: isToday ? null : () => changeDay(nextDay), // đang ở hôm nay → khóa nút
        ),
      ],
    );
  }

  // Phần dưới hàng chọn ngày: đang tải, lỗi, trống, hoặc danh sách
  Widget buildBody() {
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error != null) return ErrorView(error!, onRetry: load);

    return RefreshIndicator(
      onRefresh: load, // kéo xuống để tải lại
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (logs.isEmpty)
            const Text(
              'Không có liều nào trong ngày này. Liều chưa tới giờ sẽ hiện khi đến giờ uống.',
              textAlign: TextAlign.center,
            ),
          for (final log in logs) buildLogCard(log),
        ],
      ),
    );
  }

  // Một liều: giờ phải uống, tên thuốc, liều, trạng thái
  Widget buildLogCard(Map<String, dynamic> log) {
    // Mặc định là đang chờ uống (PENDING), rồi đổi theo trạng thái thật
    String statusText = 'Chờ uống';
    Color statusColor = Colors.orange.shade800;
    if (log['status'] == 'TAKEN') {
      statusText = 'Đã uống lúc ${timeOf(log['takenAt'])}';
      statusColor = Colors.green.shade700;
    }
    if (log['status'] == 'MISSED') {
      statusText = 'Bỏ liều';
      statusColor = danger;
    }

    return Card(
      child: ListTile(
        leading: Text(timeOf(log['scheduledAt']), style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
        title: Text('${log['name']} · ${log['dose']}'),
        subtitle: Text(statusText, style: TextStyle(color: statusColor, fontWeight: FontWeight.bold)),
      ),
    );
  }

  // Lấy giờ phút từ thời điểm máy chủ trả về, ví dụ → "08:00"
  String timeOf(String moment) {
    final dateAndTime = formatDateTime(moment); // "24/12/2026 08:00"
    return dateAndTime.split(' ')[1]; // cắt ở dấu cách, lấy phần sau
  }
}
