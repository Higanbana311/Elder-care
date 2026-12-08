// SCR-F18 — Lịch sử sự cố (FR-45). API #38 GET /incidents?elderId=&from=&to= (mới trước)
// Mở từ F06 nên đã lọc sẵn theo NCT. Mỗi dòng: nguồn, thời gian, kết quả. Chạm → F19.
// shortcut: chỉ tải trang đầu (50 sự cố gần nhất) — thêm cuộn tải tiếp khi lịch sử dài.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';
import 'f19_incident_screen.dart';

const _sourceIcons = {
  'CAMERA': Icons.videocam_outlined,
  'HEART_RATE': Icons.favorite_border,
  'SOS': Icons.sos,
  'WEARABLE_FALL': Icons.watch_outlined,
  'MANUAL': Icons.support_agent,
};

class IncidentHistoryScreen extends StatefulWidget {
  const IncidentHistoryScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<IncidentHistoryScreen> createState() => _IncidentHistoryScreenState();
}

class _IncidentHistoryScreenState extends State<IncidentHistoryScreen> {
  List<dynamic>? items;
  String? error;
  DateTimeRange? range;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    var path = '/incidents?size=50&elderId=${widget.elderId}';
    if (range != null) {
      final to = range!.end.add(const Duration(days: 1)); // tới hết ngày cuối
      path += '&from=${range!.start.toUtc().toIso8601String()}&to=${to.toUtc().toIso8601String()}';
    }
    try {
      final data = await callApi('GET', path);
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

  Future<void> pickRange() async {
    final now = DateTime.now();
    final picked = await showDateRangePicker(
      context: context,
      firstDate: DateTime(now.year - 2),
      lastDate: now,
      initialDateRange: range,
    );
    if (picked == null) return;
    setState(() => range = picked);
    load();
  }

  Future<void> open(String id) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => IncidentScreen(incidentId: id)));
    load();
  }

  @override
  Widget build(BuildContext context) {
    final list = items;
    String day(DateTime d) => formatDate(d.toIso8601String());
    return Scaffold(
      appBar: AppBar(title: const Text('Lịch sử sự cố')),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
            child: Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: pickRange,
                    icon: const Icon(Icons.date_range),
                    label: Text(range == null ? 'Mọi thời gian' : '${day(range!.start)} – ${day(range!.end)}'),
                  ),
                ),
                if (range != null)
                  IconButton(
                    tooltip: 'Bỏ lọc',
                    icon: const Icon(Icons.close),
                    onPressed: () {
                      setState(() => range = null);
                      load();
                    },
                  ),
              ],
            ),
          ),
          Expanded(
            child: list == null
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
                                child: Text('Chưa có sự cố', textAlign: TextAlign.center),
                              ),
                            ],
                          )
                        : ListView(
                            padding: const EdgeInsets.all(16),
                            children: [
                              for (final i in list)
                                Card(
                                  child: ListTile(
                                    leading: Icon(_sourceIcons[i['source']] ?? Icons.warning_amber),
                                    title: Text(sourceLabels[i['source']] ?? i['source']),
                                    subtitle: Text(formatDateTime(i['createdAt'])),
                                    trailing: Text(
                                      i['status'] == 'CLOSED' ? resultLabels[i['result']] ?? '' : 'Đang xử lý',
                                      style: TextStyle(color: i['status'] == 'CLOSED' ? textMuted : danger),
                                    ),
                                    onTap: () => open(i['id']),
                                  ),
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
