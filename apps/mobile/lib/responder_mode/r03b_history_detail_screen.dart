// Chi tiết 1 mục lịch sử cứu hộ (mở từ R03). API #49 GET /missions/:id — chỉ đọc, không có nút thao tác.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/theme.dart';
import 'r01_responder_home.dart' show missionStatusLabels;

class HistoryDetailScreen extends StatefulWidget {
  const HistoryDetailScreen({super.key, required this.missionId});

  final String missionId;

  @override
  State<HistoryDetailScreen> createState() => _HistoryDetailScreenState();
}

class _HistoryDetailScreenState extends State<HistoryDetailScreen> {
  Map<String, dynamic>? mission;
  ApiError? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/missions/${widget.missionId}');
      if (mounted) setState(() => mission = data);
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  @override
  Widget build(BuildContext context) {
    final m = mission;
    return Scaffold(
      appBar: AppBar(title: const Text('Chi tiết nhiệm vụ')),
      body: m == null
          ? Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load))
          : ListView(
              padding: const EdgeInsets.all(16),
              children: [
                Text(m['elder']['fullName'], style: Theme.of(context).textTheme.headlineSmall),
                Text(m['elder']['address']),
                const SizedBox(height: 16),

                Text('Trạng thái: ${missionStatusLabels[m['status']]}', style: Theme.of(context).textTheme.titleMedium),
                Text('Giao: ${formatDateTime(m['assignedAt'])}'),
                if (m['handlingAt'] != null) Text('Bắt đầu: ${formatDateTime(m['handlingAt'])}'),
                if (m['completedAt'] != null) Text('Hoàn tất: ${formatDateTime(m['completedAt'])}'),
                if (m['cancelledAt'] != null) Text('Hủy lúc: ${formatDateTime(m['cancelledAt'])}'),
                if (m['cancelReason'] != null) Text('Lý do hủy: ${m['cancelReason']}'),
                const SizedBox(height: 16),

                Text('Người giao việc: ${m['assignedBy']?['fullName'] ?? '—'}'),

                if (m['note'] != null) ...[
                  const SizedBox(height: 16),
                  Text('Ghi chú', style: Theme.of(context).textTheme.titleMedium),
                  Text(m['note']),
                ],

                if (m['photoUrl'] != null) ...[
                  const SizedBox(height: 16),
                  Text('Ảnh bằng chứng', style: Theme.of(context).textTheme.titleMedium),
                  const SizedBox(height: 8),
                  ClipRRect(borderRadius: BorderRadius.circular(8), child: Image.network(m['photoUrl'])),
                ],
              ],
            ),
    );
  }
}
