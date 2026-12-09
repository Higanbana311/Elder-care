// SCR-F16 — Đăng ký gói (FR-21). API #33 POST /elders/:id/subscriptions
// Tóm tắt → tick 2 ô đồng ý → chọn VNPay / MoMo → "Thanh toán" → mở trang cổng (Custom Tabs) → F17.
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../shared/api_client.dart';
import '../shared/terms.dart';
import '../shared/theme.dart';
import 'f15_packages_screen.dart';
import 'f17_payment_result_screen.dart';

class SubscribeScreen extends StatefulWidget {
  const SubscribeScreen({
    super.key,
    required this.elderId,
    required this.elderName,
    required this.package,
    required this.startDate,
  });

  final String elderId;
  final String elderName;
  final Map<String, dynamic> package;
  final String startDate; // ngày bắt đầu dự kiến (QT-04), từ #32 nextStartDate

  @override
  State<SubscribeScreen> createState() => _SubscribeScreenState();
}

class _SubscribeScreenState extends State<SubscribeScreen> {
  bool acceptTerms = false;
  bool acceptCamera = false;
  String provider = 'VNPAY';
  bool loading = false;

  // Lỗi PACKAGE_INACTIVE / SUBSCRIPTION_TIER_CONFLICT → dialog → về F15
  Future<void> showBlockingError(String message) async {
    await showDialog(
      context: context,
      builder: (_) => AlertDialog(
        content: Text(message),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
      ),
    );
    if (mounted) Navigator.pop(context);
  }

  // LUỒNG THANH TOÁN (F16):
  // Bước 1: POST #33 → backend tạo đơn, trả payUrl của cổng
  // Bước 2: mở payUrl trong Custom Tabs; người thân trả tiền trên trang cổng
  // Bước 3: mở F17 ngay — F17 hỏi trạng thái đơn tới khi cổng báo kết quả (IPN). Thử lại ở F17 → về đây, giữ lựa chọn.
  Future<void> pay() async {
    setState(() => loading = true);
    try {
      final data = await callApi('POST', '/elders/${widget.elderId}/subscriptions', {
        'packageId': widget.package['id'],
        'provider': provider,
        'acceptTerms': acceptTerms,
        'acceptCamera': acceptCamera,
      });
      await launchUrl(Uri.parse(data['payUrl']), mode: LaunchMode.inAppBrowserView);
      if (!mounted) return;
      await Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => PaymentResultScreen(paymentId: data['paymentId'], packageName: widget.package['name'])),
      );
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'PACKAGE_INACTIVE' || e.code == 'SUBSCRIPTION_TIER_CONFLICT') {
        await showBlockingError(e.message);
      } else {
        showToast(context, e.message); // PAYMENT_GATEWAY_ERROR → bấm thanh toán lại
      }
    }
    if (mounted) setState(() => loading = false);
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.package;
    final start = DateTime.parse(widget.startDate).toLocal();
    final end = start.add(Duration(days: p['durationDays']));
    final startText = formatDate(start.toIso8601String());
    final endText = formatDate(end.toIso8601String());

    return Scaffold(
      appBar: AppBar(title: const Text('Đăng ký gói')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Người cao tuổi: ${widget.elderName}'),
                  Text('Gói: ${p['name']} (${tierLabels[p['tier']]})'),
                  Text('Thời hạn: ${p['durationDays']} ngày'),
                  Text('Hiệu lực dự kiến: $startText → $endText'),
                  const SizedBox(height: 8),
                  Text('Số tiền: ${formatMoney(p['price'])}', style: Theme.of(context).textTheme.titleMedium),
                ],
              ),
            ),
          ),
          const SizedBox(height: 8),
          CheckboxListTile(
            value: acceptTerms,
            onChanged: (v) => setState(() => acceptTerms = v!),
            controlAffinity: ListTileControlAffinity.leading,
            title: const Text('Đồng ý Điều khoản dịch vụ'),
          ),
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(onPressed: () => showTerms(context), child: const Text('Xem điều khoản')),
          ),
          CheckboxListTile(
            value: acceptCamera,
            onChanged: (v) => setState(() => acceptCamera = v!),
            controlAffinity: ListTileControlAffinity.leading,
            title: Text('Cho phép nhân viên trung tâm xem camera và dữ liệu sức khỏe của ${widget.elderName}'),
          ),
          const Divider(),
          const Text('Thanh toán qua'),
          RadioGroup<String>(
            groupValue: provider,
            onChanged: (v) => setState(() => provider = v!),
            child: const Column(
              children: [
                RadioListTile(value: 'VNPAY', title: Text('VNPay')),
                RadioListTile(value: 'MOMO', title: Text('Ví MoMo')),
              ],
            ),
          ),
          const SizedBox(height: 16),
          FilledButton(
            // Bật khi đã tick cả 2 ô (FR-21 bước 2)
            onPressed: loading || !acceptTerms || !acceptCamera ? null : pay,
            child: loading
                ? const SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2))
                : Text('Thanh toán ${formatMoney(p['price'])}'),
          ),
        ],
      ),
    );
  }
}
