// SCR-E04 — Trạng thái trợ giúp (FR-32, FR-55). API #45 POST /device/sos · #43 GET /device/me (hỏi lại mỗi 10 giây)
// Chữ rất to + giọng nói đọc mỗi khi trạng thái đổi:
//   Đang gửi… → Đã gửi (có gói) / Đã báo người thân (không gói) → Người hỗ trợ đang đến (có nhiệm vụ) → sự cố đóng: về E03.
// Không tự gọi điện (D-52).
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:geolocator/geolocator.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/theme.dart';

const _messages = {
  'sending': 'Đang gửi yêu cầu trợ giúp…',
  'sent': 'Đã gửi. Trung tâm ElderCare đang xem.',
  'noPlan': 'Đã báo người thân.',
  'coming': 'Người hỗ trợ đang đến',
};

class HelpScreen extends StatefulWidget {
  // send = true: vừa giữ nút SOS → gửi #45. false: mở từ push INCIDENT_DISPATCHED → chỉ theo dõi.
  const HelpScreen({super.key, this.send = false});

  final bool send;

  @override
  State<HelpScreen> createState() => _HelpScreenState();
}

class _HelpScreenState extends State<HelpScreen> {
  final tts = FlutterTts();
  String state = 'sending';
  bool hadIncident = false; // đã thấy sự cố mở → khi nó biến mất là sự cố đã đóng
  Timer? timer;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    tts.setLanguage('vi-VN');
    if (widget.send) {
      speak('sending');
      sendSos();
    } else {
      watch();
    }
    sub = pushEvents.stream.listen((_) => watch()); // INCIDENT_DISPATCHED / INCIDENT_CLOSED → hỏi lại ngay
  }

  @override
  void dispose() {
    timer?.cancel();
    sub?.cancel();
    tts.stop();
    super.dispose();
  }

  void speak(String newState) {
    if (!mounted) return;
    setState(() => state = newState);
    tts.speak(_messages[newState]!);
  }

  // GPS chờ tối đa 10 giây; không có quyền / không lấy được → gửi không vị trí (FR-32)
  Future<Map<String, dynamic>?> currentLocation() async {
    try {
      final permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return null;
      final p = await Geolocator.getCurrentPosition(
        locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 10)),
      );
      return {'lat': p.latitude, 'lng': p.longitude, 'accuracyM': p.accuracy, 'at': p.timestamp.toUtc().toIso8601String()};
    } catch (_) {
      return null;
    }
  }

  // LUỒNG SOS (E04):
  // Bước 1: lấy GPS (≤ 10 giây)
  // Bước 2: POST /device/sos; mất mạng → giữ "Đang gửi…", thử lại mỗi 10 giây
  // Bước 3: có gói → "Đã gửi" rồi theo dõi sự cố; không gói → "Đã báo người thân"
  Future<void> sendSos() async {
    final location = await currentLocation();
    while (mounted) {
      try {
        final data = await callApi('POST', '/device/sos', {'location': location});
        if (data['noPlan'] == true) {
          speak('noPlan');
        } else {
          speak('sent');
          watch();
        }
        return;
      } on ApiError catch (e) {
        if (e.code != 'NETWORK') {
          if (mounted) showToast(context, e.message);
          return;
        }
        await Future.delayed(const Duration(seconds: 10));
      }
    }
  }

  // Hỏi lại #43 mỗi 10 giây: có nhiệm vụ → "Người hỗ trợ đang đến"; sự cố đóng → về E03
  Future<void> watch() async {
    timer ??= Timer.periodic(const Duration(seconds: 10), (_) => watch());
    try {
      final open = (await callApi('GET', '/device/me'))['openIncident'];
      if (!mounted) return;
      if (open == null) {
        if (hadIncident) Navigator.pop(context);
        return;
      }
      hadIncident = true;
      if (open['mission'] != null && state != 'coming') speak('coming');
    } on ApiError {
      // mất mạng: lần sau hỏi lại
    }
  }

  @override
  Widget build(BuildContext context) {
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
                  style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(64), textStyle: const TextStyle(fontSize: 22)),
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
