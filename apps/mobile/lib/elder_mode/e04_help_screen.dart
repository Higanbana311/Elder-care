// SCR-E04 — Trạng thái trợ giúp (FR-32, FR-34, FR-55). API #43 GET /device/me (hỏi lại mỗi 10 giây)
// Việc gửi SOS (#45) nằm ở sos.dart; màn này nghe sosState rồi hiện chữ rất to + đọc giọng nói mỗi khi trạng thái đổi:
//   Đang gửi… → Đã gửi (có gói) / Phát hiện ngã — đã báo trung tâm / Đã báo người thân (không gói)
//   → Người hỗ trợ đang đến (có nhiệm vụ) → sự cố đóng: về E03. Không tự gọi điện (D-52).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'sos.dart';

const _messages = {
  'sending': 'Đang gửi yêu cầu trợ giúp…',
  'sent': 'Đã gửi. Trung tâm ElderCare đang xem.',
  'fallSent': 'Phát hiện ngã — đã báo trung tâm.',
  'noPlan': 'Đã báo người thân.',
  'coming': 'Người hỗ trợ đang đến',
  'failed': 'Chưa gửi được. Hãy bấm SOS lại.',
};

class HelpScreen extends StatefulWidget {
  // Mở sau triggerSos() (nút SOS / vòng tay) hoặc từ push INCIDENT_DISPATCHED (sosState rỗng → chỉ theo dõi)
  const HelpScreen({super.key});

  static bool isOpen = false; // vòng tay báo SOS khi E04 đang mở → không mở thêm màn nữa

  @override
  State<HelpScreen> createState() => _HelpScreenState();
}

class _HelpScreenState extends State<HelpScreen> {
  final tts = FlutterTts();
  String state = 'sending';
  bool hadIncident = false; // đã thấy sự cố mở → khi nó biến mất là sự cố đã đóng
  bool fromPush = false; // mở từ push, không có SOS đang gửi
  Timer? timer;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    HelpScreen.isOpen = true;
    tts.setLanguage('vi-VN');
    sosState.addListener(onSos);
    final v = sosState.value;
    fromPush = v == null;
    if (v == null || v == 'sent' || v == 'fallSent') watch(); // mở từ push: chỉ theo dõi
    if (v == null) {
      state = 'sent';
    } else {
      speak(v);
    }
    sub = pushEvents.stream.listen((_) => watch()); // INCIDENT_DISPATCHED / INCIDENT_CLOSED → hỏi lại ngay
  }

  @override
  void dispose() {
    HelpScreen.isOpen = false;
    sosState.removeListener(onSos);
    if (sosState.value != 'sending') sosState.value = null; // SOS lần sau bắt đầu lại từ đầu
    timer?.cancel();
    sub?.cancel();
    tts.stop();
    super.dispose();
  }

  void onSos() {
    final v = sosState.value;
    if (v == null) return;
    if (v != state) speak(v);
    if (v == 'sent' || v == 'fallSent') watch();
  }

  void speak(String newState) {
    if (!mounted) return;
    setState(() => state = newState);
    tts.speak(_messages[newState]!);
  }

  // Hỏi lại #43 mỗi 10 giây: có nhiệm vụ → "Người hỗ trợ đang đến"; sự cố đóng → về E03
  Future<void> watch() async {
    timer ??= Timer.periodic(const Duration(seconds: 10), (_) => watch());
    try {
      final open = (await callApi('GET', '/device/me'))['openIncident'];
      if (!mounted) return;
      if (open == null) {
        // fromPush: push lạc / trễ mà máy không có sự cố mở → đóng ngay, không để "Đã gửi" khi chưa gửi gì
        if (hadIncident || fromPush) {
          // push + nhịp 10 giây có thể cùng tới: chỉ pop 1 lần, pop 2 lần làm mất luôn E03 (màn đen)
          hadIncident = false;
          fromPush = false;
          Navigator.pop(context);
        }
        return;
      }
      hadIncident = true;
      if (open['mission'] != null && state != 'coming') speak('coming');
    } on ApiError {
      // mất mạng: lần sau hỏi lại
    }
  }

  @override
  Widget build(BuildContext context) => Theme(data: elderTheme, child: Builder(builder: buildScreen));

  Widget buildScreen(BuildContext context) {
    return PopScope(
      canPop: state != 'sending', // nút Back của máy cũng bị khóa khi đang gửi
      child: Scaffold(
        backgroundColor: state == 'coming' ? const Color(0xFFD7F0DD) : const Color(0xFFFDECEA),
        body: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              children: [
                const Spacer(),
                if (state == 'sending') const CircularProgressIndicator(),
                const SizedBox(height: 24),
                Text(
                  _messages[state]!,
                  textAlign: TextAlign.center,
                  style: const TextStyle(fontSize: 40, fontWeight: FontWeight.bold),
                ),
                const Spacer(),
                FilledButton(
                  style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(96), textStyle: const TextStyle(fontSize: 26)),
                  // Đang gửi thì khóa: rời màn sẽ dừng việc thử lại. Đã gửi rồi thì về E03 được, sự cố vẫn mở.
                  onPressed: state == 'sending' ? null : () => Navigator.pop(context),
                  child: const Text('Về màn hình chính'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
