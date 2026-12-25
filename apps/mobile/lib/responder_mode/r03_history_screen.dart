// SCR-R03 — Lịch sử cứu hộ (FR-53). API #48 GET /responder/missions?status=history (mới trước)
// Mỗi dòng: NCT, địa chỉ, ngày, kết quả (Hoàn tất / Bị hủy), thời gian giao → hoàn tất.
// Nút "Đánh giá" trên thanh tiêu đề → R05 (phần 5).
// shortcut: chỉ tải trang đầu (20 nhiệm vụ gần nhất) — thêm cuộn tải tiếp khi lịch sử dài.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';
import 'r03b_history_detail_screen.dart';
import 'r05_my_reviews_screen.dart';

class HistoryScreen extends StatefulWidget {
  const HistoryScreen({super.key});

  @override
  State<HistoryScreen> createState() => _HistoryScreenState();
}

class _HistoryScreenState extends State<HistoryScreen> {
  List<dynamic>? items;
  String? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/responder/missions?status=history');
      if (mounted) {
        setState(() {
          items = data['items'];
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  // FR-53: mốc giao / bắt đầu / hoàn tất + "35 phút" từ lúc giao tới lúc hoàn tất
  String times(Map m) {
    String hm(String iso) => formatDateTime(iso).substring(11); // "HH:mm"
    var text = 'Giao ${formatDateTime(m['assignedAt'])}';
    if (m['handlingAt'] != null) text += ' · bắt đầu ${hm(m['handlingAt'])}';
    if (m['completedAt'] != null) {
      final minutes = DateTime.parse(m['completedAt']).difference(DateTime.parse(m['assignedAt'])).inMinutes;
      text += ' · xong ${hm(m['completedAt'])} ($minutes phút)';
    }
    return text;
  }

  @override
  Widget build(BuildContext context) {
    final list = items;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Lịch sử cứu hộ'),
        actions: [
          TextButton.icon(
            onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const MyReviewsScreen())),
            icon: const Icon(Icons.star_outline),
            label: const Text('Đánh giá'),
          ),
        ],
      ),
      body: list == null
          ? Center(
              child: error == null
                  ? const CircularProgressIndicator()
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(error!),
                        TextButton(onPressed: load, child: const Text('Thử lại')),
                      ],
                    ),
            )
          : RefreshIndicator(
              onRefresh: load,
              child: list.isEmpty
                  ? ListView(
                      children: const [
                        Padding(
                          padding: EdgeInsets.all(48),
                          child: Text('Chưa có lịch sử', textAlign: TextAlign.center),
                        ),
                      ],
                    )
                  : ListView(
                      padding: const EdgeInsets.all(16),
                      children: [
                        for (final m in list)
                          Card(
                            child: ListTile(
                              onTap: () => Navigator.push(
                                context,
                                MaterialPageRoute(builder: (_) => HistoryDetailScreen(missionId: m['id'])),
                              ),
                              title: Text(m['elder']['fullName']),
                              subtitle: Text(
                                '${m['elder']['address']}\n'
                                '${times(m)}'
                                '${m['cancelReason'] != null ? '\nLý do hủy: ${m['cancelReason']}' : ''}',
                              ),
                              isThreeLine: true,
                              trailing: Text(
                                m['status'] == 'COMPLETED' ? 'Hoàn tất' : 'Bị hủy',
                                style: TextStyle(color: m['status'] == 'COMPLETED' ? primary : danger),
                              ),
                            ),
                          ),
                      ],
                    ),
            ),
    );
  }
}
