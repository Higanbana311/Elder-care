// SCR-F14 — Nhịp tim (FR-42). API #30 GET /elders/:id/heart-rate/latest (mỗi 5 giây khi màn mở; máy NCT gửi mỗi CFG-04 = 10 giây)
// · #29 GET /elders/:id/heart-rate?range=1h|24h|7d (biểu đồ trung bình theo phút / 10 phút / giờ + dải ngưỡng; tải lại mỗi phút).
// Phần số lớn theo trạng thái vòng (HeartLive): Trực tiếp (tim đập theo nhịp, đỏ khi ngoài ngưỡng CFG-02) · Đang đo · Chưa đeo vòng ·
// Mất kết nối · Chưa ghép vòng. Không bao giờ hiện số cũ như số đang đo. SpO2 chữ nhỏ, không tô đỏ (D-56; bỏ chữ "tham khảo" theo chủ dự án 2026-12-14).
// Biểu đồ vẽ tay bằng CustomPainter (một đường, không cần chú thích); số liệu đọc được ở dòng "thấp nhất / cao nhất" bên dưới.
import 'dart:async';
import 'dart:math';

import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';

const _ranges = {'1h': '1 giờ', '24h': '24 giờ', '7d': '7 ngày'};
const _binMinutes = {'1h': 1, '24h': 10, '7d': 60}; // mỗi điểm của #29 gộp bao nhiêu phút

class HeartRateScreen extends StatefulWidget {
  const HeartRateScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<HeartRateScreen> createState() => _HeartRateScreenState();
}

// Trạng thái phần số lớn, xét theo thứ tự
enum HeartLive { noBand, offline, notWorn, measuring, live }

// Số đo "còn mới" khi bản ghi mới nhất cách lần cuối máy NCT gửi ≤ 30 giây. So hai mốc giờ của server nên đồng hồ
// điện thoại người thân lệch cũng không sai.
HeartLive heartLiveOf(Map<String, dynamic> l) {
  final w = l['wearable'];
  if (w == null) return HeartLive.noBand;
  if (w['state'] != 'ONLINE') return HeartLive.offline;
  if (w['worn'] != true) return HeartLive.notWorn;
  if (l['bpm'] == null || l['time'] == null || w['lastSeenAt'] == null) return HeartLive.measuring;
  final gap = DateTime.parse(w['lastSeenAt']).difference(DateTime.parse(l['time']));
  return gap.inSeconds <= 30 ? HeartLive.live : HeartLive.measuring;
}

class _HeartRateScreenState extends State<HeartRateScreen> with SecureScreen, SingleTickerProviderStateMixin {
  Map<String, dynamic>? latest;
  Map<String, dynamic>? chart;
  String range = '1h';
  int? picked; // điểm đang chạm trên biểu đồ
  ApiError? error;
  final timers = <Timer>[];
  late final AnimationController beat = AnimationController(vsync: this);

  @override
  void initState() {
    super.initState();
    loadLatest();
    loadChart();
    timers.addAll([
      Timer.periodic(const Duration(seconds: 5), (_) => loadLatest()),
      Timer.periodic(const Duration(minutes: 1), (_) => loadChart()), // đường biểu đồ dài thêm theo thời gian
      Timer.periodic(const Duration(seconds: 1), (_) => setState(() {})), // chữ "cập nhật n giây trước"
    ]);
  }

  @override
  void dispose() {
    for (final t in timers) {
      t.cancel();
    }
    beat.dispose();
    super.dispose();
  }

  // Tim đập đúng theo nhịp đang đo; tắt khi không có số trực tiếp hoặc máy bật giảm chuyển động
  void syncBeat(HeartLive s, int? bpm) {
    if (s == HeartLive.live && bpm != null && !MediaQuery.of(context).disableAnimations) {
      final d = Duration(milliseconds: 60000 ~/ bpm);
      if (beat.duration != d || !beat.isAnimating) {
        beat.duration = d;
        beat.repeat();
      }
    } else if (beat.isAnimating) {
      beat.stop();
      beat.value = 0;
    }
  }

  Widget hero(Map<String, dynamic> l, Map<String, dynamic> c) {
    final s = heartLiveOf(l);
    final w = l['wearable'];
    final battery = w?['battery'] == null ? null : Text('Pin vòng ${w['battery']} %', style: const TextStyle(color: textMuted));
    final lastMeasured = l['bpm'] == null
        ? null
        : Text('Lần đo gần nhất: ${l['bpm']} lần/phút lúc ${formatDateTime(l['time'])}', style: const TextStyle(color: textMuted));

    Widget status(IconData icon, String title, List<Widget?> lines) => Padding(
          padding: const EdgeInsets.symmetric(vertical: 24),
          child: Column(children: [
            Icon(icon, size: 56, color: textMuted),
            const SizedBox(height: 8),
            Text(title, style: const TextStyle(fontSize: 28, color: textMuted)),
            const SizedBox(height: 4),
            ...lines.whereType<Widget>(),
          ]),
        );

    switch (s) {
      case HeartLive.noBand:
        return status(Icons.watch_outlined, 'Chưa ghép vòng tay', [const Text('Ghép vòng ở mục Vòng tay', style: TextStyle(color: textMuted))]);
      case HeartLive.offline:
        return status(Icons.bluetooth_disabled, 'Vòng mất kết nối', [
          if (w['lastSeenAt'] != null) Text('Lần cuối có tín hiệu: ${formatDateTime(w['lastSeenAt'])}', style: const TextStyle(color: textMuted)),
          lastMeasured,
        ]);
      case HeartLive.notWorn:
        return status(Icons.back_hand_outlined, 'Chưa đeo vòng', [
          const Text('Đeo vòng sát cổ tay để đo nhịp tim', style: TextStyle(color: textMuted)),
          lastMeasured,
          battery,
        ]);
      case HeartLive.measuring:
        return status(Icons.favorite_border, 'Đang đo…', [
          const Text('Giữ yên tay, khoảng 10 giây sẽ có số', style: TextStyle(color: textMuted)),
          battery,
        ]);
      case HeartLive.live:
        final abnormal = l['abnormal'] == true;
        final ago = DateTime.now().difference(DateTime.parse(w['lastSeenAt'])).inSeconds.clamp(0, 999);
        return Column(children: [
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            const Icon(Icons.circle, size: 10, color: Color(0xFF2E9E5B)),
            const SizedBox(width: 6),
            Text('Trực tiếp · cập nhật $ago giây trước', style: const TextStyle(color: textMuted)),
          ]),
          const SizedBox(height: 8),
          Row(mainAxisAlignment: MainAxisAlignment.center, children: [
            ScaleTransition(
              scale: TweenSequence([
                TweenSequenceItem(tween: Tween(begin: 1.0, end: 1.18), weight: 15),
                TweenSequenceItem(tween: Tween(begin: 1.18, end: 1.0), weight: 25),
                TweenSequenceItem(tween: ConstantTween(1.0), weight: 60),
              ]).animate(beat),
              child: Icon(Icons.favorite, size: 48, color: abnormal ? danger : const Color(0xFFE0322B)),
            ),
            const SizedBox(width: 12),
            Text('${l['bpm']}', style: TextStyle(fontSize: 72, fontWeight: FontWeight.bold, color: abnormal ? danger : primary)),
          ]),
          const Text('lần/phút', style: TextStyle(fontSize: 18)),
          if (abnormal) Text('Ngoài ngưỡng ${c['low']}–${c['high']}', style: const TextStyle(color: danger, fontWeight: FontWeight.bold)),
          if (l['spo2'] != null) Text('SpO2 ${l['spo2']} %', style: const TextStyle(color: textMuted)),
          ?battery,
        ]);
    }
  }

  // Phần lịch sử: chọn khoảng → 3 ô tóm tắt → biểu đồ (chạm để xem từng điểm) → chú thích → kết luận ngoài ngưỡng
  Widget history(Map<String, dynamic> c) {
    final points = c['points'] as List;
    final int low = c['low'], high = c['high'];
    final int count = c['outOfRangeCount'];
    final label = _ranges[range]!;
    Widget tile(String title, String value, {Color? color}) => Expanded(
          child: Container(
            padding: const EdgeInsets.symmetric(vertical: 12),
            decoration: BoxDecoration(color: const Color(0xFFEFF4F5), borderRadius: BorderRadius.circular(12)),
            child: Column(children: [
              Text(title, style: const TextStyle(color: textMuted)),
              Text(value, style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold, color: color ?? primary)),
              const Text('lần/phút', style: TextStyle(fontSize: 12, color: textMuted)),
            ]),
          ),
        );
    Widget legend(Widget mark, String text) => Row(mainAxisSize: MainAxisSize.min, children: [mark, const SizedBox(width: 6), Text(text, style: const TextStyle(fontSize: 13, color: textMuted))]);

    final children = <Widget>[
      Text('Diễn biến $label qua', style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
      const SizedBox(height: 12),
      SegmentedButton<String>(
        segments: [for (final e in _ranges.entries) ButtonSegment(value: e.key, label: Text(e.value))],
        selected: {range},
        onSelectionChanged: (v) {
          setState(() {
            range = v.first;
            picked = null;
          });
          loadChart();
        },
      ),
      const SizedBox(height: 16),
    ];
    if (points.isEmpty) {
      children.add(const Padding(
        padding: EdgeInsets.all(32),
        child: Text('Chưa có số đo nào trong khoảng này.\nĐeo vòng để bắt đầu đo.', textAlign: TextAlign.center, style: TextStyle(color: textMuted)),
      ));
      return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children);
    }
    final lo = points.map((p) => p['min'] as int).reduce(min);
    final hi = points.map((p) => p['max'] as int).reduce(max);
    final avg = (points.map((p) => p['avg'] as int).reduce((a, b) => a + b) / points.length).round();
    final sel = picked != null && picked! < points.length ? points[picked!] : null;
    children.addAll([
      Row(children: [
        tile('Trung bình', '$avg'),
        const SizedBox(width: 8),
        tile('Thấp nhất', '$lo', color: lo < low ? danger : null),
        const SizedBox(width: 8),
        tile('Cao nhất', '$hi', color: hi > high ? danger : null),
      ]),
      const SizedBox(height: 16),
      // Dòng chi tiết điểm đang chạm (hoặc hướng dẫn)
      Text(
        sel == null
            ? 'Chạm vào biểu đồ để xem từng thời điểm'
            : sel['min'] == sel['max']
                ? '${_timeLabel(sel['time'], withDay: range == '7d')}: ${sel['avg']} lần/phút'
                : '${_timeLabel(sel['time'], withDay: range == '7d')}: trung bình ${sel['avg']} · '
                    'thấp ${sel['min']} · cao ${sel['max']} lần/phút',
        textAlign: TextAlign.center,
        style: TextStyle(color: sel == null ? textMuted : null, fontWeight: sel == null ? null : FontWeight.bold),
      ),
      const SizedBox(height: 8),
      Semantics(
        label: 'Biểu đồ nhịp tim $label qua: trung bình $avg, thấp nhất $lo, cao nhất $hi lần/phút',
        child: LayoutBuilder(
          builder: (context, box) {
            void pick(Offset at) {
              final xs = _HeartRatePainter.xs(points, box.maxWidth);
              var i = 0;
              for (var j = 1; j < xs.length; j++) {
                if ((xs[j] - at.dx).abs() < (xs[i] - at.dx).abs()) i = j;
              }
              setState(() => picked = i);
            }

            return GestureDetector(
              onTapDown: (d) => pick(d.localPosition),
              onHorizontalDragUpdate: (d) => pick(d.localPosition),
              child: SizedBox(
                height: 240,
                child: CustomPaint(
                  size: Size.infinite,
                  painter: _HeartRatePainter(points, low: low, high: high, picked: picked, withDay: range == '7d', binMinutes: _binMinutes[range]!),
                ),
              ),
            );
          },
        ),
      ),
      const SizedBox(height: 12),
      Wrap(spacing: 16, runSpacing: 6, alignment: WrapAlignment.center, children: [
        legend(Container(width: 14, height: 14, color: _normalBand), 'Bình thường $low–$high'),
        legend(Container(width: 18, height: 3, color: primary), 'Trung bình'),
        legend(Container(width: 4, height: 14, color: primary.withValues(alpha: 0.25)), 'Thấp – cao'),
        legend(const Icon(Icons.circle, size: 10, color: danger), 'Ngoài ngưỡng'),
      ]),
      const SizedBox(height: 16),
      Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: count > 0 ? danger.withValues(alpha: 0.08) : const Color(0xFF2E9E5B).withValues(alpha: 0.08),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(children: [
          Icon(count > 0 ? Icons.warning_amber_rounded : Icons.check_circle_outline, color: count > 0 ? danger : const Color(0xFF2E9E5B)),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              count > 0
                  ? 'Có $count lần đo ngoài khoảng bình thường ($low–$high) trong $label qua'
                  : 'Mọi lần đo trong $label qua đều trong khoảng bình thường',
              style: TextStyle(color: count > 0 ? danger : const Color(0xFF1E6B3F), fontWeight: FontWeight.w600),
            ),
          ),
        ]),
      ),
    ]);
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children);
  }

  Future<void> loadLatest() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate/latest');
      if (!mounted) return;
      setState(() => latest = data);
      syncBeat(heartLiveOf(data), data['bpm']);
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
    return Scaffold(
      appBar: AppBar(title: const Text('Nhịp tim')),
      body: RefreshIndicator(
        onRefresh: () async {
          await Future.wait([loadLatest(), loadChart()]);
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Số lớn theo trạng thái vòng
            Center(child: hero(l, c)),
            const SizedBox(height: 24),

            // Biểu đồ theo khoảng
            history(c),
          ],
        ),
      ),
    );
  }
}

const _normalBand = Color(0x1F2E9E5B); // xanh lá nhạt: vùng bình thường

// "HH:mm" (hoặc "dd/MM HH:mm" cho 7 ngày) theo giờ máy
String _timeLabel(String iso, {bool withDay = false}) {
  final t = DateTime.parse(iso).toLocal();
  String two(int n) => n.toString().padLeft(2, '0');
  final hm = '${two(t.hour)}:${two(t.minute)}';
  return withDay ? '${two(t.day)}/${two(t.month)} $hm' : hm;
}

// Biểu đồ: lưới + trục số (mỗi 20), vùng bình thường xanh nhạt, mỗi điểm một vạch thấp–cao, đường trung bình có chấm,
// chấm đỏ ở điểm có số ngoài ngưỡng, nhãn giờ ở trục dưới, vạch dọc ở điểm đang chạm.
// Trục ngang theo thời gian thật; đường bị ngắt ở chỗ trống quá 3 điểm (không đeo vòng) thay vì nối liền.
class _HeartRatePainter extends CustomPainter {
  _HeartRatePainter(this.points, {required this.low, required this.high, this.picked, this.withDay = false, this.binMinutes = 1});

  static const left = 34.0; // chỗ cho nhãn trục y
  static const right = 8.0;
  static const bottom = 22.0; // chỗ cho nhãn giờ

  final List points;
  final int low;
  final int high;
  final int? picked;
  final bool withDay;
  final int binMinutes;

  static List<DateTime> _times(List points) => [for (final p in points) DateTime.parse(p['time'])];

  // Hoành độ từng điểm theo thời gian giữa điểm đầu và điểm cuối (dùng chung cho vẽ và chạm)
  static List<double> xs(List points, double width) {
    final t = _times(points);
    final w = width - left - right;
    final span = t.last.difference(t.first).inSeconds;
    return [for (final ti in t) span == 0 ? left + w / 2 : left + ti.difference(t.first).inSeconds / span * w];
  }

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width - left - right;
    final h = size.height - bottom;
    double v(dynamic n) => (n as num).toDouble();
    final dataMin = points.map((p) => v(p['min'])).reduce(min);
    final dataMax = points.map((p) => v(p['max'])).reduce(max);
    final minY = (min(40.0, dataMin - 5) / 20).floor() * 20.0;
    final maxY = (max(140.0, dataMax + 5) / 20).ceil() * 20.0;
    double y(double n) => h - (n - minY) / (maxY - minY) * h;
    final px = xs(points, size.width);
    double x(int i) => px[i];
    final times = _times(points);
    void label(String text, Offset at, {bool center = false, Color color = textMuted, double size = 11}) {
      final tp = TextPainter(text: TextSpan(text: text, style: TextStyle(fontSize: size, color: color)), textDirection: TextDirection.ltr)..layout();
      tp.paint(canvas, at - Offset(center ? tp.width / 2 : 0, tp.height / 2));
    }

    // Vùng bình thường + lưới, nhãn trục y mỗi 20
    canvas.drawRect(Rect.fromLTRB(left, y(high.toDouble()), size.width - right, y(low.toDouble())), Paint()..color = _normalBand);
    final grid = Paint()
      ..color = const Color(0xFFE3E7EA)
      ..strokeWidth = 1;
    for (var t = minY; t <= maxY; t += 20) {
      canvas.drawLine(Offset(left, y(t)), Offset(size.width - right, y(t)), grid);
      label(t.toInt().toString(), Offset(0, y(t)));
    }

    // Nhãn giờ: đầu, giữa, cuối khoảng có dữ liệu
    final mid = times.first.add(times.last.difference(times.first) ~/ 2);
    final ticks = times.length == 1
        ? [(times.first, left + w / 2)]
        : [(times.first, left), (mid, left + w / 2), (times.last, left + w)];
    for (final (t, at) in ticks) {
      label(_timeLabel(t.toIso8601String(), withDay: withDay), Offset(at.clamp(left + 22, size.width - right - 22), size.height - 8), center: true);
    }

    // Vạch thấp–cao từng điểm
    final range = Paint()
      ..color = primary.withValues(alpha: 0.25)
      ..strokeWidth = 4
      ..strokeCap = StrokeCap.round;
    for (var i = 0; i < points.length; i++) {
      canvas.drawLine(Offset(x(i), y(v(points[i]['min']))), Offset(x(i), y(v(points[i]['max']))), range);
    }

    // Đường trung bình + chấm
    final path = Path()..moveTo(x(0), y(v(points[0]['avg'])));
    for (var i = 1; i < points.length; i++) {
      final gap = times[i].difference(times[i - 1]).inMinutes > 3 * binMinutes; // không đeo vòng một lúc → ngắt đường
      gap ? path.moveTo(x(i), y(v(points[i]['avg']))) : path.lineTo(x(i), y(v(points[i]['avg'])));
    }
    canvas.drawPath(
      path,
      Paint()
        ..color = primary
        ..strokeWidth = 2.5
        ..style = PaintingStyle.stroke
        ..strokeJoin = StrokeJoin.round,
    );
    for (var i = 0; i < points.length; i++) {
      canvas.drawCircle(Offset(x(i), y(v(points[i]['avg']))), 3, Paint()..color = primary);
      // Chấm đỏ đặt đúng chỗ số vượt ngưỡng (cao nhất hoặc thấp nhất của điểm đó)
      if (v(points[i]['max']) > high) canvas.drawCircle(Offset(x(i), y(v(points[i]['max']))), 5, Paint()..color = danger);
      if (v(points[i]['min']) < low) canvas.drawCircle(Offset(x(i), y(v(points[i]['min']))), 5, Paint()..color = danger);
    }

    // Điểm đang chạm
    if (picked != null && picked! < points.length) {
      final sx = x(picked!);
      canvas.drawLine(Offset(sx, 0), Offset(sx, h), Paint()
        ..color = textMuted
        ..strokeWidth = 1);
      canvas.drawCircle(Offset(sx, y(v(points[picked!]['avg']))), 6, Paint()..color = primary);
      canvas.drawCircle(Offset(sx, y(v(points[picked!]['avg']))), 3, Paint()..color = Colors.white);
    }
  }

  @override
  bool shouldRepaint(_HeartRatePainter old) => old.points != points || old.picked != picked;
}
