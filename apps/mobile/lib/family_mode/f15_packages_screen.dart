// SCR-F15 — Gói dịch vụ (FR-20, FR-22). API #31 GET /packages · #32 GET /elders/:id/subscriptions
// (1) Gói hiện tại · (2) so sánh Basic / Advanced · (3) gói đang bán, nút "Chọn" → F16 · (4) lịch sử đăng ký.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'f16_subscribe_screen.dart';

const tierLabels = {'BASIC': 'Basic', 'ADVANCED': 'Advanced'};
const providerLabels = {'VNPAY': 'VNPay', 'MOMO': 'MoMo'};
const paymentStatusLabels = {
  'PENDING': 'Đang chờ',
  'PAID': 'Đã thanh toán',
  'FAILED': 'Không thành công',
  'EXPIRED': 'Hết hạn',
};

class PackagesScreen extends StatefulWidget {
  const PackagesScreen({super.key, required this.elderId, required this.elderName});

  final String elderId;
  final String elderName;

  @override
  State<PackagesScreen> createState() => _PackagesScreenState();
}

class _PackagesScreenState extends State<PackagesScreen> with RefreshOnPush {
  List<dynamic>? packages;
  Map<String, dynamic>? subs; // { plan, nextStartDate, items }
  String? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  Future<void> load() async {
    try {
      final results = await Future.wait([
        callApi('GET', '/packages'),
        callApi('GET', '/elders/${widget.elderId}/subscriptions'),
      ]);
      if (mounted) {
        setState(() {
          packages = results[0];
          subs = results[1];
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> choose(Map<String, dynamic> pkg) async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => SubscribeScreen(
          elderId: widget.elderId,
          elderName: widget.elderName,
          package: pkg,
          startDate: subs!['nextStartDate'],
        ),
      ),
    );
    load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Gói dịch vụ')),
      body: buildBody(),
    );
  }

  Widget buildBody() {
    if (packages == null || subs == null) {
      return Center(
        child: error == null
            ? const CircularProgressIndicator()
            : Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(error!),
                  TextButton(onPressed: load, child: const Text('Thử lại')),
                ],
              ),
      );
    }
    final plan = subs!['plan'];
    final List items = subs!['items'];
    final title = Theme.of(context).textTheme.titleMedium;

    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // (1) Gói hiện tại
          Card(
            child: ListTile(
              title: Text(widget.elderName),
              subtitle: Text(
                plan == null
                    ? 'Chưa có gói — người cao tuổi chưa được trung tâm theo dõi'
                    : 'Gói ${tierLabels[plan['tier']]} · hết hạn ${formatDate(plan['endDate'])} · còn ${plan['daysLeft']} ngày',
              ),
              trailing: planChip(plan),
            ),
          ),
          const SizedBox(height: 16),

          // (2) So sánh 2 loại gói (BRD §1)
          Text('So sánh gói', style: title),
          const SizedBox(height: 8),
          Table(
            border: TableBorder.all(color: Colors.black12),
            columnWidths: const {0: FlexColumnWidth(1.1)},
            children: const [
              TableRow(children: [_Cell(''), _Cell('Basic', bold: true), _Cell('Advanced', bold: true)]),
              TableRow(children: [_Cell('Phát hiện'), _Cell('Camera AI phát hiện ngã, SOS'), _Cell('Như Basic + vòng tay: ngã, nút SOS')]),
              TableRow(children: [_Cell('Xử lý sự cố'), _Cell('Trung tâm theo dõi, điều nhân viên hiện trường'), _Cell('Như Basic')]),
              TableRow(children: [_Cell('Sức khỏe'), _Cell('Hồ sơ y tế'), _Cell('Hồ sơ y tế + nhịp tim, SpO2 (tham khảo)')]),
            ],
          ),
          const SizedBox(height: 16),

          // (3) Gói đang bán — khác loại gói còn hạn thì khóa (QT-04)
          Text('Chọn gói', style: title),
          for (final p in packages!)
            Card(
              child: ListTile(
                title: Text('${p['name']} · ${tierLabels[p['tier']]}'),
                subtitle: Text(
                  [
                    '${p['durationDays']} ngày · ${formatMoney(p['price'])}',
                    if (p['description'] != null) p['description'],
                    if (plan != null && plan['tier'] != p['tier']) 'Gia hạn được khi gói hiện tại hết hạn',
                  ].join('\n'),
                ),
                isThreeLine: p['description'] != null,
                trailing: FilledButton(
                  style: FilledButton.styleFrom(minimumSize: const Size(72, 40)),
                  onPressed: plan != null && plan['tier'] != p['tier'] ? null : () => choose(p),
                  child: const Text('Chọn'),
                ),
              ),
            ),
          const SizedBox(height: 16),

          // (4) Lịch sử đăng ký
          Text('Lịch sử đăng ký', style: title),
          if (items.isEmpty) const Padding(padding: EdgeInsets.all(8), child: Text('Chưa đăng ký gói nào')),
          for (final s in items)
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text('${s['packageName'] ?? tierLabels[s['tier']]} · ${formatMoney(s['amount'])}'),
              subtitle: Text(
                [
                  s['startDate'] != null
                      ? '${formatDate(s['startDate'])} → ${formatDate(s['endDate'])}'
                      : 'Đăng ký lúc ${formatDateTime(s['createdAt'])}',
                  if (s['payment'] != null)
                    '${providerLabels[s['payment']['provider']]} · ${paymentStatusLabels[s['payment']['status']]}',
                ].join('\n'),
              ),
            ),
        ],
      ),
    );
  }
}

class _Cell extends StatelessWidget {
  const _Cell(this.text, {this.bold = false});

  final String text;
  final bool bold;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.all(8),
        child: Text(text, style: TextStyle(fontWeight: bold ? FontWeight.bold : null)),
      );
}
