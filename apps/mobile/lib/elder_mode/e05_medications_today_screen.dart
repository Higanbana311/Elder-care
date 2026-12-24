// SCR-E05 — Thuốc hôm nay, trên máy người cao tuổi (nhắc uống thuốc).
// API #99 GET /device/medications/today · #100 POST /device/medication-logs/:id/taken
//
// Mở từ: E03 (tự mở khi có liều đến giờ, hoặc bấm "Thuốc hôm nay"), hoặc chạm thông báo "Đến giờ uống thuốc".
//
// Luồng chính:
//   Bước 1: Mở màn → tải thuốc hôm nay. Có liều đang chờ → máy đọc to "Đến giờ uống thuốc…".
//   Bước 2: Liều đang chờ nằm trên cùng với nút lớn "Đã uống". Bấm → máy chủ ghi giờ uống, máy đọc "Đã ghi nhận".
//   Bước 3: Các liều khác hiện bên dưới: đã uống, bỏ liều, sắp tới giờ.
//   Bước 4: Tự tải lại mỗi 30 giây và khi có push. Mất mạng → câu lỗi, giữ danh sách cũ.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/theme.dart';

class MedicationsTodayScreen extends StatefulWidget {
  const MedicationsTodayScreen({super.key});

  static bool isOpen = false; // đang mở thì push / E03 không mở thêm màn thứ hai (như HelpScreen)

  @override
  State<MedicationsTodayScreen> createState() => _MedicationsTodayScreenState();
}

class _MedicationsTodayScreenState extends State<MedicationsTodayScreen> with RefreshOnPush {
  // ---------- Trạng thái của màn hình ----------
  final tts = FlutterTts();
  List<dynamic>? items; // null = chưa tải xong
  String? error;
  String? savingId; // liều đang gửi "Đã uống" (khóa nút)
  final spoken = <String>{}; // liều đã đọc nhắc rồi, tải lại không đọc nữa
  Timer? timer;

  @override
  void initState() {
    super.initState();
    MedicationsTodayScreen.isOpen = true;
    tts.setLanguage('vi-VN');
    load();
    timer = Timer.periodic(const Duration(seconds: 30), (_) => load());
  }

  @override
  void dispose() {
    MedicationsTodayScreen.isOpen = false;
    timer?.cancel();
    tts.stop();
    super.dispose();
  }

  // ---------- Gọi máy chủ ----------

  @override
  Future<void> load() async {
    try {
      final loaded = await callApi('GET', '/device/medications/today') as List;
      if (!mounted) return;
      setState(() {
        items = loaded;
        error = null;
      });
      // Đọc nhắc các liều đang chờ chưa đọc lần nào
      final fresh = loaded.where((i) => i['status'] == 'PENDING' && spoken.add(i['logId'])).toList();
      if (fresh.isNotEmpty) {
        tts.speak('Đến giờ uống thuốc. ${fresh.map((i) => '${i['name']}, ${i['dose']}').join('. ')}');
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  // Bấm "Đã uống" → #100, xong thì tải lại danh sách
  Future<void> markTaken(Map<String, dynamic> item) async {
    setState(() => savingId = item['logId']);
    try {
      await callApi('POST', '/device/medication-logs/${item['logId']}/taken');
      tts.speak('Đã ghi nhận');
      await load();
    } on ApiError catch (e) {
      await load(); // MEDICATION_LOG_CLOSED: liều vừa quá giờ → danh sách mới hiện "Bỏ liều"
      if (mounted) setState(() => error = e.message);
    }
    if (mounted) setState(() => savingId = null);
  }

  // ---------- Giao diện (chữ to, chế độ người cao tuổi) ----------

  @override
  Widget build(BuildContext context) => Theme(data: elderTheme, child: Builder(builder: buildScreen));

  Widget buildScreen(BuildContext context) {
    final list = items;
    final pending = [...?list?.where((i) => i['status'] == 'PENDING')];
    final others = [...?list?.where((i) => i['status'] != 'PENDING')];
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: ListView(
                padding: const EdgeInsets.all(24),
                children: [
                  const Text('Thuốc hôm nay', textAlign: TextAlign.center, style: TextStyle(fontSize: 36, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 16),
                  if (error != null) ...[
                    Text(error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 24, color: emergency)),
                    TextButton(onPressed: load, child: const Text('Thử lại', style: TextStyle(fontSize: 24))),
                  ],
                  if (list == null && error == null) const Center(child: CircularProgressIndicator()),
                  if (list != null && list.isEmpty)
                    const Text('Hôm nay không có thuốc.', textAlign: TextAlign.center, style: TextStyle(fontSize: 28)),
                  for (final item in pending) pendingCard(item),
                  for (final item in others) otherRow(item),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
              child: OutlinedButton(
                style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(72), textStyle: const TextStyle(fontSize: 26)),
                onPressed: () => Navigator.pop(context),
                child: const Text('Về màn hình chính'),
              ),
            ),
          ],
        ),
      ),
    );
  }

  // Liều đang chờ: khung viền đậm + nút lớn "Đã uống"
  Widget pendingCard(Map<String, dynamic> item) => Container(
    margin: const EdgeInsets.only(bottom: 16),
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: const Color(0xFFE3F1F2),
      border: Border.all(color: primaryStrong, width: 3),
      borderRadius: BorderRadius.circular(16),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(item['time'], style: const TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
        Text(item['name'], style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold)),
        Text(item['dose'], style: const TextStyle(fontSize: 28)),
        if (item['note'] != null) Text(item['note'], style: const TextStyle(fontSize: 24)),
        const SizedBox(height: 16),
        FilledButton(
          style: FilledButton.styleFrom(
            backgroundColor: elderOk,
            minimumSize: const Size.fromHeight(88),
            textStyle: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold),
          ),
          onPressed: savingId == null ? () => markTaken(item) : null,
          child: const Text('Đã uống'),
        ),
      ],
    ),
  );

  // Liều đã uống / bỏ liều / sắp tới giờ: một dòng, không có nút
  Widget otherRow(Map<String, dynamic> item) {
    final (IconData icon, String text, Color color) = switch (item['status']) {
      'TAKEN' => (Icons.check_circle, 'Đã uống', elderOk),
      'MISSED' => (Icons.cancel, 'Đã quá giờ', emergency),
      _ => (Icons.schedule, 'Chưa tới giờ', textElder),
    };
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 36, color: color),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${item['time']} · ${item['name']}', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
                Text('${item['dose']} · $text', style: TextStyle(fontSize: 24, color: color)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
