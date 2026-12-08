// SCR-R03 — Lịch sử cứu hộ (FR-53). API #48 GET /responder/missions?status=history (mới trước)
// Mỗi dòng: NCT, địa chỉ, ngày, kết quả (Hoàn tất / Bị hủy), thời gian giao → hoàn tất.
// shortcut: chỉ tải trang đầu (20 nhiệm vụ gần nhất) — thêm cuộn tải tiếp khi lịch sử dài.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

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

  // "35 phút" từ lúc giao tới lúc hoàn tất
  String duration(Map m) {
    if (m['completedAt'] == null) return '';
    final minutes = DateTime.parse(m['completedAt']).difference(DateTime.parse(m['assignedAt'])).inMinutes;
    return ' · $minutes phút';
  }

  @override
  Widget build(BuildContext context) {
    final list = items;
    return Scaffold(
      appBar: AppBar(title: const Text('Lịch sử cứu hộ')),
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
                              title: Text(m['elder']['fullName']),
                              subtitle: Text(
                                '${m['elder']['address']}\n'
                                '${formatDateTime(m['assignedAt'])}${duration(m)}'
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
