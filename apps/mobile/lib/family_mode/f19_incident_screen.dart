// SCR-F19 — Chi tiết sự cố & phản hồi (FR-45, FR-46). API #39 GET /incidents/:id · #81 POST /incidents/:id/family-response
// Tải lại khi vào, khi có push, và mỗi 10 giây khi sự cố còn mở. Người thân không nhận ghi chú / lịch sử nội bộ từ server,
// nên dòng thời gian dựng từ các mốc giờ của sự cố và nhiệm vụ cứu hộ.
// Phần 5 — khối đánh giá: sự cố "Đã cứu hộ" → #122 GET /incidents/:id/review. Chưa đánh giá: nút mở F33; rồi: số sao, nhận xét.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/secure_screen.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'f33_review_screen.dart';

const _unitLabels = {'AMBULANCE_115': 'Cấp cứu 115', 'HOSPITAL': 'Bệnh viện', 'OTHER': 'Đơn vị khác'};

class IncidentScreen extends StatefulWidget {
  const IncidentScreen({super.key, required this.incidentId});

  final String incidentId;

  @override
  State<IncidentScreen> createState() => _IncidentScreenState();
}

class _IncidentScreenState extends State<IncidentScreen> with SecureScreen {
  Map<String, dynamic>? inc;
  ApiError? error;
  bool sending = false;
  bool showReview = false; // hiện khối đánh giá: chỉ khi hỏi #122 thành công
  Map<String, dynamic>? review; // đánh giá đã gửi · null = chưa đánh giá
  Timer? timer;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    load();
    timer = Timer.periodic(const Duration(seconds: 10), (_) {
      if (inc != null && inc!['status'] != 'CLOSED') load();
    });
    sub = pushEvents.stream.listen((_) => load());
  }

  @override
  void dispose() {
    timer?.cancel();
    sub?.cancel();
    super.dispose();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/incidents/${widget.incidentId}');
      if (mounted) {
        setState(() {
          inc = data;
          error = null;
        });
        if (data['status'] == 'CLOSED' && data['result'] == 'RESCUED') loadReview();
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  // Phần 5: hỏi sự cố này đã được đánh giá chưa (#122). Lỗi thì ẩn khối đánh giá, phần còn lại của màn vẫn dùng được.
  Future<void> loadReview() async {
    try {
      final data = await callApi('GET', '/incidents/${widget.incidentId}/review');
      if (mounted) {
        setState(() {
          review = data;
          showReview = true;
        });
      }
    } on ApiError {
      if (mounted) setState(() => showReview = false);
    }
  }

  // Phần 5: mở F33, quay về thì hỏi lại để đổi nút thành số sao
  Future<void> openReview() async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => ReviewScreen(incidentId: widget.incidentId)));
    loadReview();
  }

  Future<void> respond(String response) async {
    if (response == 'SELF_HANDLE') {
      final ok = await showDialog<bool>(
        context: context,
        builder: (_) => AlertDialog(
          content: const Text('Trung tâm sẽ dừng hỗ trợ sự cố này. Tiếp tục?'),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Không')),
            TextButton(onPressed: () => Navigator.pop(context, true), child: const Text('Tiếp tục')),
          ],
        ),
      );
      if (ok != true) return;
    }
    setState(() => sending = true);
    try {
      final data = await callApi('POST', '/incidents/${widget.incidentId}/family-response', {'response': response});
      if (mounted) setState(() => inc = data);
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.code == 'INCIDENT_CLOSED' ? 'Sự cố đã đóng' : e.message);
      load();
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  // Các mốc: Phát hiện → Người thân trả lời → NV bắt đầu xử lý → Đã điều … → Đang xử lý → Hoàn tất / Hủy → Kết quả
  List<(String, String)> timeline(Map<String, dynamic> i) {
    final rows = <(String, String)>[];
    void add(String? at, String text) {
      if (at != null) rows.add((at, text));
    }

    add(i['createdAt'], 'Phát hiện: ${sourceLabels[i['source']] ?? i['source']}');
    add(
      i['familyRespondedAt'],
      i['familyResponse'] == 'NEED_HELP' ? 'Bạn trả lời: Cần trung tâm hỗ trợ' : 'Bạn trả lời: Tự xử lý được',
    );
    add(i['startedAt'], 'Nhân viên bắt đầu xử lý');
    for (final m in i['missions'] as List) {
      final name = m['responder']['fullName'] ?? 'nhân viên hiện trường';
      add(m['assignedAt'], 'Đã điều $name');
      add(m['handlingAt'], '$name đang xử lý tại chỗ');
      add(m['completedAt'], '$name đã hoàn tất');
      add(m['cancelledAt'], 'Hủy nhiệm vụ của $name');
    }
    if (i['status'] == 'CLOSED') add(i['closedAt'], resultText(i));
    rows.sort((a, b) => a.$1.compareTo(b.$1)); // ISO cùng định dạng → so chuỗi là đúng thứ tự
    return rows;
  }

  String resultText(Map<String, dynamic> i) {
    if (i['result'] == 'EXTERNAL') {
      final unit = _unitLabels[i['externalCall']?['unit']] ?? '';
      return 'Đã gọi xe bên ngoài: $unit';
    }
    if (i['result'] == 'FAMILY_HANDLED') return 'Người thân đã tự xử lý';
    if (i['result'] == 'NO_ACTION') return 'Đóng — không cần xử lý';
    return resultLabels[i['result']] ?? 'Đã đóng';
  }

  // Thẻ trên cùng, ghim — không cuộn theo danh sách (FSD SCR-F19): còn mở → phản hồi (FR-46); đã đóng → kết quả
  Widget topCard(Map<String, dynamic> i, bool open) {
    return open
        ? Card(
            color: const Color(0xFFFDECEA),
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    i['familyResponse'] == 'NEED_HELP'
                        ? 'Trung tâm đang hỗ trợ'
                        : 'Bạn có tự xử lý được sự cố này không?',
                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16),
                  ),
                  const SizedBox(height: 12),
                  if (i['familyResponse'] == null) ...[
                    FilledButton(
                      onPressed: sending ? null : () => respond('NEED_HELP'),
                      child: const Text('Cần trung tâm hỗ trợ'),
                    ),
                    const SizedBox(height: 8),
                    OutlinedButton(
                      onPressed: sending ? null : () => respond('SELF_HANDLE'),
                      child: const Text('Tôi tự xử lý được'),
                    ),
                  ] else
                    TextButton(
                      onPressed: sending ? null : () => respond('SELF_HANDLE'),
                      child: const Text('Tôi tự xử lý được'),
                    ),
                ],
              ),
            ),
          )
        : Card(
            child: ListTile(
              leading: const Icon(Icons.check_circle_outline, color: primary),
              title: Text(resultText(i)),
              subtitle: Text('Đóng lúc ${formatDateTime(i['closedAt'])}'),
            ),
          );
  }

  // Phần 5: khối đánh giá. Chưa đánh giá → nút "Đánh giá"; đã đánh giá → số sao + nhận xét
  Widget reviewCard() {
    final sent = review;
    if (sent == null) {
      return FilledButton.icon(onPressed: openReview, icon: const Icon(Icons.star_outline), label: const Text('Đánh giá'));
    }
    final int rating = sent['rating'];
    return Card(
      child: ListTile(
        title: const Text('Đánh giá của bạn'),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '★' * rating + '☆' * (5 - rating), // 4 sao → "★★★★☆"
              semanticsLabel: '$rating trên 5 sao',
              style: TextStyle(fontSize: 20, color: Colors.amber.shade800),
            ),
            if (sent['comment'] != null) Text(sent['comment']),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final i = inc;
    if (i == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Sự cố')),
        body: Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load)),
      );
    }

    final open = i['status'] != 'CLOSED';
    final media = (i['media'] as List).where((m) => m['url'] != null).toList();
    final location = i['location'];
    final series = i['heartRateSeries'] as List;
    return Scaffold(
      appBar: AppBar(title: Text('Sự cố — ${i['elder']['fullName']}')),
      body: Column(
        children: [
          Padding(padding: const EdgeInsets.fromLTRB(16, 16, 16, 0), child: topCard(i, open)),
          Expanded(
            child: RefreshIndicator(
              onRefresh: load,
              child: ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  if (showReview) reviewCard(),
                  const SizedBox(height: 8),

                  Text(
                    (i['sources'] as List).map((s) => sourceLabels[s] ?? s).join(', '),
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  Text(formatDateTime(i['createdAt']), style: const TextStyle(color: textMuted)),
                  if (series.isNotEmpty) Text('Nhịp tim lúc phát hiện: ${series.last['bpm']} nhịp/phút'),
                  const SizedBox(height: 8),

                  // Ảnh / clip từ camera
                  for (final m in media)
                    if (m['type'] == 'IMAGE')
                      Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: ClipRRect(borderRadius: BorderRadius.circular(8), child: Image.network(m['url'])),
                      )
                    else
                      OutlinedButton.icon(
                        onPressed: () => launchUrl(Uri.parse(m['url']), mode: LaunchMode.externalApplication),
                        icon: const Icon(Icons.play_circle_outline),
                        label: const Text('Xem clip'),
                      ),

                  if (location != null)
                    OutlinedButton.icon(
                      onPressed: () => launchUrl(
                        Uri.parse(
                          'https://www.google.com/maps/search/?api=1&query=${location['lat']},${location['lng']}',
                        ),
                        mode: LaunchMode.externalApplication,
                      ),
                      icon: const Icon(Icons.place_outlined),
                      label: const Text('Xem vị trí trên bản đồ'),
                    ),
                  const SizedBox(height: 16),

                  const Text('Diễn biến', style: TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  for (final (at, text) in timeline(i))
                    ListTile(
                      dense: true,
                      contentPadding: EdgeInsets.zero,
                      leading: const Icon(Icons.circle, size: 10, color: primary),
                      title: Text(text),
                      subtitle: Text(formatDateTime(at)),
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
