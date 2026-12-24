// SCR-F16 — Đăng ký gói (FR-21). API #33 POST /elders/:id/subscriptions
// Tóm tắt → chọn mã giảm giá ở F29 (không bắt buộc) → tick 2 ô đồng ý → chọn VNPay / MoMo → "Thanh toán" → mở trang cổng (Custom Tabs) → F17.
import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../shared/api_client.dart';
import '../shared/terms.dart';
import '../shared/theme.dart';
import 'f15_packages_screen.dart';
import 'f17_payment_result_screen.dart';
import 'f29_vouchers_screen.dart';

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
  Map<String, dynamic>? voucher; // mã đã chọn ở F29; null = không dùng mã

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

  // Mở F29 → người dùng chạm một mã thì nhận lại mã đó; bấm quay lại thì nhận null, giữ lựa chọn cũ
  Future<void> chooseVoucher() async {
    final chosen = await Navigator.push<Map<String, dynamic>>(
      context,
      MaterialPageRoute(builder: (_) => VouchersScreen(packageId: widget.package['id'])),
    );
    if (chosen != null && mounted) setState(() => voucher = chosen);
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
        if (voucher != null) 'voucherCode': voucher!['code'], // chỉ gửi chữ của mã, backend tự tính tiền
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
        if (e.code == 'VOUCHER_INVALID') voucher = null; // mã vừa hết hạn / hết lượt → bỏ mã, về giá gốc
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
    final v = voucher;
    final payAmount = v == null ? p['price'] : v['finalAmount']; // không có mã → giá gốc; có mã → giá sau giảm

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
                  if (v != null) ...[
                    Text('Giá gốc: ${formatMoney(p['price'])}'),
                    Text('Giảm: -${formatMoney(v['discount'])}'),
                  ],
                  Text('Phải trả: ${formatMoney(payAmount)}', style: Theme.of(context).textTheme.titleMedium),
                ],
              ),
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.local_offer_outlined),
              title: Text(v == null ? 'Chọn mã giảm giá' : 'Mã giảm giá: ${v['code']}'),
              subtitle: v == null ? null : Text(v['description']),
              onTap: loading ? null : chooseVoucher,
              trailing: v == null
                  ? const Icon(Icons.chevron_right)
                  : IconButton(
                      tooltip: 'Bỏ mã',
                      icon: const Icon(Icons.close),
                      onPressed: loading ? null : () => setState(() => voucher = null),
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
                : Text('Thanh toán ${formatMoney(payAmount)}'),
          ),
        ],
      ),
    );
  }
}
