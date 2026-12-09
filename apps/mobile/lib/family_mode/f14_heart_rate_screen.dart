// SCR-F14 — Nhịp tim (FR-42). API #30 GET /elders/:id/heart-rate/latest (mỗi CFG-04 = 10 giây khi màn mở)
// · #29 GET /elders/:id/heart-rate?range=1h|24h|7d (biểu đồ trung bình theo phút / 10 phút / giờ + dải ngưỡng).
// Số lớn đỏ khi ngoài ngưỡng CFG-02; xám "Chưa có dữ liệu" khi vòng mất kết nối. SpO2 chữ nhỏ "tham khảo", không tô đỏ (D-56).
// Biểu đồ vẽ tay bằng CustomPainter (một đường, không cần chú thích); số liệu đọc được ở dòng "thấp nhất / cao nhất" bên dưới.
import 'dart:async';

import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';

const _ranges = {'1h': '1 giờ', '24h': '24 giờ', '7d': '7 ngày'};

class HeartRateScreen extends StatefulWidget {
  const HeartRateScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<HeartRateScreen> createState() => _HeartRateScreenState();
}

class _HeartRateScreenState extends State<HeartRateScreen> with SecureScreen {
  Map<String, dynamic>? latest;
  Map<String, dynamic>? chart;
  String range = '1h';
  ApiError? error;
  Timer? timer;

  @override
  void initState() {
    super.initState();
    loadLatest();
    loadChart();
    timer = Timer.periodic(const Duration(seconds: 10), (_) => loadLatest());
  }

  @override
  void dispose() {
    timer?.cancel();
    super.dispose();
  }

  Future<void> loadLatest() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate/latest');
      if (mounted) setState(() => latest = data);
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  Future<void> loadChart() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate?range=$range');
      if (mounted) setState(() => chart = data);
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = latest;
    final c = chart;
    if (l == null || c == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Nhịp tim')),
        body: error == null
            ? const Center(child: CircularProgressIndicator())
            : ErrorView(error!, onRetry: () {
                setState(() => error = null);
                loadLatest();
                loadChart();
              }, elderId: widget.elderId),
      );
    }
    final connected = l['wearable']?['state'] == 'ONLINE';
    final hasValue = l['bpm'] != null && connected;
    final points = c['points'] as List;
    return Scaffold(
      appBar: AppBar(title: const Text('Nhịp tim')),
      body: RefreshIndicator(
        onRefresh: () async {
          await Future.wait([loadLatest(), loadChart()]);
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Số mới nhất
            Center(
              child: hasValue
                  ? Column(
                      children: [
                        Text(
                          '${l['bpm']}',
                          style: TextStyle(fontSize: 72, fontWeight: FontWeight.bold, color: l['abnormal'] ? danger : primary),
                        ),
                        const Text('lần/phút', style: TextStyle(fontSize: 18)),
                        Text('Đo lúc ${formatDateTime(l['time'])}', style: const TextStyle(color: textMuted)),
                        if (l['spo2'] != null) Text('SpO2 ${l['spo2']} % · tham khảo', style: const TextStyle(color: textMuted)),
                        if (l['abnormal'])
                          Text('Ngoài ngưỡng ${c['low']}–${c['high']}', style: const TextStyle(color: danger)),
                      ],
                    )
                  : const Padding(
                      padding: EdgeInsets.all(24),
                      child: Text('Chưa có dữ liệu', style: TextStyle(fontSize: 28, color: textMuted)),
                    ),
            ),
            const SizedBox(height: 24),

            // Biểu đồ theo khoảng
            SegmentedButton<String>(
              segments: [for (final e in _ranges.entries) ButtonSegment(value: e.key, label: Text(e.value))],
              selected: {range},
              onSelectionChanged: (v) {
                setState(() => range = v.first);
                loadChart();
              },
            ),
            const SizedBox(height: 16),
            if (points.isEmpty)
              const Padding(
                padding: EdgeInsets.all(32),
                child: Text('Chưa có dữ liệu trong khoảng này', textAlign: TextAlign.center, style: TextStyle(color: textMuted)),
              )
            else ...[
              Semantics(
                label: 'Biểu đồ nhịp tim ${_ranges[range]}, '
                    'thấp nhất ${points.map((p) => p['min'] as int).reduce((a, b) => a < b ? a : b)}, '
                    'cao nhất ${points.map((p) => p['max'] as int).reduce((a, b) => a > b ? a : b)} lần/phút',
                child: SizedBox(
                  height: 200,
                  child: CustomPaint(
                    size: Size.infinite,
                    painter: _HeartRatePainter(points, low: c['low'], high: c['high']),
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Text(
                'Thấp nhất ${points.map((p) => p['min'] as int).reduce((a, b) => a < b ? a : b)} · '
                'cao nhất ${points.map((p) => p['max'] as int).reduce((a, b) => a > b ? a : b)} lần/phút · '
                'vùng xanh: ${c['low']}–${c['high']}',
                style: const TextStyle(color: textMuted),
              ),
            ],
            const SizedBox(height: 8),
            Text(
              'Số lần ngoài ngưỡng trong ${_ranges[range]}: ${c['outOfRangeCount']}',
              style: TextStyle(color: c['outOfRangeCount'] > 0 ? danger : null, fontWeight: FontWeight.bold),
            ),
          ],
        ),
      ),
    );
  }
}

// Đường nhịp tim trung bình + dải ngưỡng bình thường. Trục y từ min(40, dữ liệu) tới max(150, dữ liệu).
class _HeartRatePainter extends CustomPainter {
  _HeartRatePainter(this.points, {required this.low, required this.high});

  final List points;
  final int low;
  final int high;

  @override
  void paint(Canvas canvas, Size size) {
    const left = 32.0; // chỗ cho nhãn trục y
    const right = 6.0; // chừa nửa chấm đỏ ở điểm cuối
    final w = size.width - left - right;
    final values = points.map((p) => (p['avg'] as num).toDouble()).toList();
    final minY = [40.0, ...points.map((p) => (p['min'] as num).toDouble())].reduce((a, b) => a < b ? a : b);
    final maxY = [150.0, ...points.map((p) => (p['max'] as num).toDouble())].reduce((a, b) => a > b ? a : b);
    double y(double v) => size.height - (v - minY) / (maxY - minY) * size.height;
    double x(int i) => left + (values.length == 1 ? w / 2 : i * w / (values.length - 1));

    // Dải bình thường (nhạt) + nhãn ngưỡng
    canvas.drawRect(Rect.fromLTRB(left, y(high.toDouble()), size.width, y(low.toDouble())), Paint()..color = primary.withValues(alpha: 0.08));
    final grid = Paint()
      ..color = const Color(0xFFD9D9D9)
      ..strokeWidth = 1;
    for (final v in [low, high]) {
      canvas.drawLine(Offset(left, y(v.toDouble())), Offset(size.width, y(v.toDouble())), grid);
      final tp = TextPainter(
        text: TextSpan(text: '$v', style: const TextStyle(fontSize: 11, color: textMuted)),
        textDirection: TextDirection.ltr,
      )..layout();
      tp.paint(canvas, Offset(0, y(v.toDouble()) - tp.height / 2));
    }

    // Đường trung bình 2px; điểm ngoài ngưỡng tô đỏ
    final path = Path()..moveTo(x(0), y(values[0]));
    for (var i = 1; i < values.length; i++) {
      path.lineTo(x(i), y(values[i]));
    }
    canvas.drawPath(
      path,
      Paint()
        ..color = primary
        ..strokeWidth = 2
        ..style = PaintingStyle.stroke
        ..strokeJoin = StrokeJoin.round,
    );
    for (var i = 0; i < values.length; i++) {
      if (values[i] < low || values[i] > high) canvas.drawCircle(Offset(x(i), y(values[i])), 4, Paint()..color = danger);
    }
  }

  @override
  bool shouldRepaint(_HeartRatePainter old) => old.points != points;
}
