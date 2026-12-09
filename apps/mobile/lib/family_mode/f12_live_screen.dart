// SCR-F12 — Xem trực tiếp (FR-41). API #26 POST /cameras/:id/live → { hlsUrl, token, expiresAt } (phiên 5 phút, CFG-11)
// Khung video 16:9, tên camera, đồng hồ còn lại, nút toàn màn hình. Hết phiên → dừng, nút "Xem tiếp".
// LIVE_NOT_AVAILABLE (camera mất kết nối) → khối lỗi + "Thử lại".
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:video_player/video_player.dart';

import '../shared/api_client.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';

class LiveScreen extends StatefulWidget {
  const LiveScreen({super.key, required this.camera});

  final Map<String, dynamic> camera;

  @override
  State<LiveScreen> createState() => _LiveScreenState();
}

class _LiveScreenState extends State<LiveScreen> with SecureScreen {
  VideoPlayerController? player;
  DateTime? expiresAt;
  int left = 0;
  bool loading = true;
  String? error;
  Timer? timer;

  @override
  void initState() {
    super.initState();
    start();
  }

  @override
  void dispose() {
    timer?.cancel();
    player?.dispose();
    super.dispose();
  }

  // LUỒNG: xin phiên xem → phát HLS (token gửi ở header cho mọi yêu cầu) → đếm ngược → hết giờ thì dừng
  Future<void> start() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final data = await callApi('POST', '/cameras/${widget.camera['id']}/live');
      // hlsUrl theo địa chỉ công khai của backend; app dùng đúng máy chủ đang gọi API (khi dev: 10.0.2.2)
      final hls = Uri.parse(data['hlsUrl']);
      final url = Uri.parse(apiUrl).replace(path: hls.path, query: hls.query);
      final controller = VideoPlayerController.networkUrl(
        url,
        httpHeaders: {'Authorization': 'Bearer ${data['token']}'},
        formatHint: VideoFormat.hls,
      );
      await controller.initialize();
      await controller.setVolume(0);
      await controller.play();
      if (!mounted) {
        await controller.dispose();
        return;
      }
      player?.dispose();
      setState(() {
        player = controller;
        expiresAt = DateTime.parse(data['expiresAt']);
        loading = false;
      });
      timer?.cancel();
      timer = Timer.periodic(const Duration(seconds: 1), (_) => tick());
      tick();
    } on ApiError catch (e) {
      if (mounted) {
        setState(() {
          error = e.message;
          loading = false;
        });
      }
    } catch (_) {
      if (mounted) {
        setState(() {
          error = 'Không phát được video. Camera có thể vừa mất kết nối.';
          loading = false;
        });
      }
    }
  }

  void tick() {
    final s = expiresAt!.difference(DateTime.now()).inSeconds;
    if (s > 0) return setState(() => left = s);
    timer?.cancel();
    player?.dispose();
    setState(() => player = null); // hết phiên → hiện "Xem tiếp"
  }

  Future<void> fullScreen() async {
    await SystemChrome.setPreferredOrientations([DeviceOrientation.landscapeLeft, DeviceOrientation.landscapeRight]);
    if (!mounted) return;
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => Scaffold(
          backgroundColor: Colors.black,
          body: GestureDetector(
            onTap: () => Navigator.pop(context),
            child: Center(child: AspectRatio(aspectRatio: player!.value.aspectRatio, child: VideoPlayer(player!))),
          ),
        ),
      ),
    );
    await SystemChrome.setPreferredOrientations(DeviceOrientation.values);
  }

  @override
  Widget build(BuildContext context) {
    final p = player;
    return Scaffold(
      appBar: AppBar(title: Text(widget.camera['name'])),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          AspectRatio(
            aspectRatio: 16 / 9,
            child: Container(
              color: Colors.black,
              alignment: Alignment.center,
              child: loading
                  ? const CircularProgressIndicator()
                  : error != null
                  ? Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(error!, style: const TextStyle(color: Colors.white), textAlign: TextAlign.center),
                        TextButton(onPressed: start, child: const Text('Thử lại')),
                      ],
                    )
                  : p == null
                  ? Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Text('Phiên xem 5 phút đã hết', style: TextStyle(color: Colors.white)),
                        TextButton(onPressed: start, child: const Text('Xem tiếp')),
                      ],
                    )
                  : AspectRatio(aspectRatio: p.value.aspectRatio, child: VideoPlayer(p)),
            ),
          ),
          if (p != null)
            Row(
              children: [
                Text(
                  'Còn ${left ~/ 60}:${(left % 60).toString().padLeft(2, '0')}',
                  style: const TextStyle(color: textMuted),
                ),
                const Spacer(),
                IconButton(tooltip: 'Toàn màn hình', icon: const Icon(Icons.fullscreen), onPressed: fullScreen),
              ],
            ),
          Text(widget.camera['roomLocation'] ?? '', style: const TextStyle(color: textMuted)),
        ],
      ),
    );
  }
}
