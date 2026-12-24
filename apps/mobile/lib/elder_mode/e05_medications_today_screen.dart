// SCR-E05 — Thuốc hôm nay, trên máy người cao tuổi (nhắc uống thuốc).
//
// Mở từ: E03 (tự mở khi có thuốc đến giờ, hoặc bấm "Thuốc hôm nay"), hoặc chạm thông báo "Đến giờ uống thuốc".
//
// Mỗi nút làm gì:
//   Mở màn         → load()       → API #99 GET /device/medications/today. Tự gọi lại mỗi 30 giây.
//   Nút "Đã uống"  → markTaken()  → API #100 POST /device/medication-logs/:id/taken
//
// Trạng thái (status) của một liều:
//   PENDING  = đã đến giờ, chờ bấm "Đã uống"
//   TAKEN    = đã uống
//   MISSED   = quá 30 phút không bấm
//   UPCOMING = chưa tới giờ
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/theme.dart';

class MedicationsTodayScreen extends StatefulWidget {
  const MedicationsTodayScreen({super.key});

  static bool isOpen = false; // màn này đang mở → thông báo không mở thêm màn thứ hai

  @override
  State<MedicationsTodayScreen> createState() => _MedicationsTodayScreenState();
}

// RefreshOnPush: có thông báo mới thì tự gọi load()
class _MedicationsTodayScreenState extends State<MedicationsTodayScreen> with RefreshOnPush {
  // ---------- Dữ liệu của màn hình ----------
  bool loading = true;
  String? error; // câu lỗi, null = không có lỗi
  List<dynamic> doses = []; // các liều thuốc hôm nay
  bool sending = false; // đang gửi "Đã uống" → khóa nút

  final voice = FlutterTts(); // đọc chữ thành tiếng
  final spokenIds = <String>[]; // id các liều đã đọc nhắc rồi, để không đọc lại
  Timer? timer; // đồng hồ tự tải lại

  // Chạy một lần khi mở màn
  @override
  void initState() {
    super.initState();
    MedicationsTodayScreen.isOpen = true;
    voice.setLanguage('vi-VN');
    load();
    timer = Timer.periodic(const Duration(seconds: 30), (_) => load());
  }

  // Chạy khi đóng màn
  @override
  void dispose() {
    MedicationsTodayScreen.isOpen = false;
    timer?.cancel();
    voice.stop();
    super.dispose();
  }

  // ---------- Gọi máy chủ ----------

  // Tải thuốc hôm nay (API #99)
  @override
  Future<void> load() async {
    try {
      final result = await callApi('GET', '/device/medications/today');
      if (!mounted) return;
      setState(() {
        doses = result;
        error = null;
        loading = false;
      });
      speakNewDoses();
    } on ApiError catch (e) {
      if (!mounted) return;
      setState(() {
        error = e.message; // vẫn giữ danh sách cũ trên màn hình
        loading = false;
      });
    }
  }

  // Đọc to các liều vừa đến giờ, mỗi liều chỉ đọc một lần
  void speakNewDoses() {
    final names = <String>[]; // ví dụ ["Amlodipin 5 mg, 1 viên"]
    for (final dose in doses) {
      if (dose['status'] != 'PENDING') continue; // chỉ đọc liều đang chờ uống
      if (spokenIds.contains(dose['logId'])) continue; // đã đọc rồi
      spokenIds.add(dose['logId']);
      names.add('${dose['name']}, ${dose['dose']}');
    }
    if (names.isEmpty) return;
    voice.speak('Đến giờ uống thuốc. ${names.join('. ')}'); // join: nối các tên lại, cách nhau bằng dấu chấm
  }

  // Bấm "Đã uống" (API #100)
  Future<void> markTaken(String logId) async {
    setState(() => sending = true);
    String? failMessage;
    try {
      await callApi('POST', '/device/medication-logs/$logId/taken');
      voice.speak('Đã ghi nhận');
    } on ApiError catch (e) {
      failMessage = e.message; // ví dụ "Đã quá giờ xác nhận liều này"
    }

    await load(); // tải lại để liều này đổi sang "Đã uống" (hoặc "Đã quá giờ")
    if (!mounted) return;
    setState(() {
      sending = false;
      if (failMessage != null) error = failMessage;
    });
  }

  // ---------- Giao diện (chữ to cho người cao tuổi) ----------

  @override
  Widget build(BuildContext context) {
    return Theme(
      data: elderTheme,
      child: Scaffold(
        body: SafeArea(
          child: Column(
            children: [
              Expanded(child: buildList()),
              buildBackButton(),
            ],
          ),
        ),
      ),
    );
  }

  Widget buildList() {
    return ListView(
      padding: const EdgeInsets.all(24),
      children: [
        const Text(
          'Thuốc hôm nay',
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 36, fontWeight: FontWeight.bold),
        ),
        const SizedBox(height: 16),
        if (loading) const Center(child: CircularProgressIndicator()),
        if (error != null) buildError(),
        if (!loading && error == null && doses.isEmpty)
          const Text('Hôm nay không có thuốc.', textAlign: TextAlign.center, style: TextStyle(fontSize: 28)),

        // Liều đang chờ nằm trên cùng, có nút "Đã uống"
        for (final dose in doses)
          if (dose['status'] == 'PENDING') buildPendingDose(dose),
        // Các liều còn lại nằm bên dưới, không có nút
        for (final dose in doses)
          if (dose['status'] != 'PENDING') buildOtherDose(dose),
      ],
    );
  }

  Widget buildError() {
    return Column(
      children: [
        Text(error!, textAlign: TextAlign.center, style: const TextStyle(fontSize: 24, color: emergency)),
        TextButton(onPressed: load, child: const Text('Thử lại', style: TextStyle(fontSize: 24))),
      ],
    );
  }

  // Liều đang chờ uống: khung to + nút xanh "Đã uống"
  Widget buildPendingDose(Map<String, dynamic> dose) {
    return Card(
      color: const Color(0xFFE3F1F2), // xanh nhạt cho nổi bật
      margin: const EdgeInsets.only(bottom: 16),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(dose['time'], style: const TextStyle(fontSize: 28, fontWeight: FontWeight.bold)),
            Text(dose['name'], style: const TextStyle(fontSize: 32, fontWeight: FontWeight.bold)),
            Text(dose['dose'], style: const TextStyle(fontSize: 28)),
            if (dose['note'] != null) Text(dose['note'], style: const TextStyle(fontSize: 24)),
            const SizedBox(height: 16),
            FilledButton(
              style: FilledButton.styleFrom(backgroundColor: elderOk, minimumSize: const Size.fromHeight(88)),
              onPressed: sending ? null : () => markTaken(dose['logId']),
              child: const Text('Đã uống', style: TextStyle(fontSize: 32, fontWeight: FontWeight.bold)),
            ),
          ],
        ),
      ),
    );
  }

  // Liều đã uống, đã quá giờ, hoặc chưa tới giờ: chỉ hiện chữ
  Widget buildOtherDose(Map<String, dynamic> dose) {
    String statusText = 'Chưa tới giờ';
    Color statusColor = textElder;
    if (dose['status'] == 'TAKEN') {
      statusText = 'Đã uống';
      statusColor = elderOk;
    }
    if (dose['status'] == 'MISSED') {
      statusText = 'Đã quá giờ';
      statusColor = emergency;
    }

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('${dose['time']} · ${dose['name']}', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
          Text('${dose['dose']} · $statusText', style: TextStyle(fontSize: 24, color: statusColor)),
        ],
      ),
    );
  }

  Widget buildBackButton() {
    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
      child: OutlinedButton(
        style: OutlinedButton.styleFrom(minimumSize: const Size.fromHeight(72)),
        onPressed: () => Navigator.pop(context),
        child: const Text('Về màn hình chính', style: TextStyle(fontSize: 26)),
      ),
    );
  }
}
