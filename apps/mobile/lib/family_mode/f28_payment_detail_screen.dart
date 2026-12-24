// SCR-F28 — Chi tiết giao dịch. API #34 GET /payments/:id (cùng API F17 dùng để hỏi kết quả)
// Mở từ F27. Chỉ xem, không có nút sửa.
//
// Luồng chính:
//   Bước 1: Mở màn → tải đơn theo paymentId.
//   Bước 2: Hiện trạng thái và số phải trả ở trên cùng, rồi tới gói, tiền, thanh toán.
//   Bước 3: Kéo xuống hoặc có push → tải lại (đơn đang chờ có thể vừa được cổng xác nhận).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'f15_packages_screen.dart'; // paymentStatusLabels, providerLabels, tierLabels

/// Màu chữ của trạng thái đơn (F27, F28): xanh = đã trả, cam = đang chờ, đỏ = không thành công, xám = hết hạn
Color paymentStatusColor(String status) => switch (status) {
  'PAID' => const Color(0xFF1B7F3B),
  'PENDING' => const Color(0xFFB26A00),
  'FAILED' => danger,
  _ => textMuted,
};

class PaymentDetailScreen extends StatefulWidget {
  const PaymentDetailScreen({super.key, required this.paymentId});

  final String paymentId;

  @override
  State<PaymentDetailScreen> createState() => _PaymentDetailScreenState();
}

class _PaymentDetailScreenState extends State<PaymentDetailScreen> with RefreshOnPush {
  Map<String, dynamic>? payment; // null = đang tải
  ApiError? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  Future<void> load() async {
    try {
      final data = await callApi('GET', '/payments/${widget.paymentId}');
      if (mounted) {
        setState(() {
          payment = data;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (!mounted) return;
      if (payment == null) {
        setState(() => error = e);
      } else {
        showToast(context, e.message);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = payment;
    return Scaffold(
      appBar: AppBar(title: const Text('Chi tiết giao dịch')),
      body: p == null
          ? Center(
              child: error == null
                  ? const CircularProgressIndicator()
                  : ErrorView(
                      error!,
                      onRetry: () {
                        setState(() => error = null);
                        load();
                      },
                    ),
            )
          : RefreshIndicator(onRefresh: load, child: buildDetail(p)),
    );
  }

  Widget buildDetail(Map<String, dynamic> p) {
    final int discount = p['discount'];
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.all(16),
      children: [
        // Trạng thái và số phải trả
        Center(
          child: Text(
            paymentStatusLabels[p['status']] ?? p['status'],
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: paymentStatusColor(p['status'])),
          ),
        ),
        const SizedBox(height: 4),
        Center(
          child: Text(formatMoney(p['amount']), style: const TextStyle(fontSize: 30, fontWeight: FontWeight.bold)),
        ),
        const SizedBox(height: 16),

        section([
          row('Gói', p['packageName'] ?? '—'),
          row('Loại gói', tierLabels[p['tier']] ?? '—'),
          if (p['durationDays'] != null) row('Thời hạn', '${p['durationDays']} ngày'),
          row('Người cao tuổi', p['elderName'] ?? '—'),
          if (p['planEndDate'] != null) row('Hiệu lực đến', formatDate(p['planEndDate'])),
        ]),
        section([
          row('Giá gốc', formatMoney(p['originalAmount'])),
          row('Giảm', discount > 0 ? '-${formatMoney(discount)}' : formatMoney(0)),
          if (p['voucherCode'] != null) row('Mã giảm giá', p['voucherCode']),
          row('Phải trả', formatMoney(p['amount']), bold: true),
        ]),
        section([
          row('Mã đơn', p['orderId'], copyable: true),
          row('Cổng thanh toán', providerLabels[p['provider']] ?? p['provider']),
          row('Tạo lúc', formatDateTime(p['createdAt'])),
          if (p['paidAt'] != null) row('Thanh toán lúc', formatDateTime(p['paidAt'])),
        ]),
      ],
    );
  }

  Widget section(List<Widget> rows) => Card(
    margin: const EdgeInsets.only(bottom: 12),
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Column(children: rows),
    ),
  );

  // Một dòng: nhãn xám bên trái, nội dung bên phải. copyable = giữ để chép (mã đơn)
  Widget row(String label, String value, {bool bold = false, bool copyable = false}) {
    final style = TextStyle(fontSize: 15, fontWeight: bold ? FontWeight.bold : null);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: const TextStyle(color: textMuted)),
          const SizedBox(width: 16),
          Expanded(
            child: copyable
                ? SelectableText(value, textAlign: TextAlign.end, style: style)
                : Text(value, textAlign: TextAlign.end, style: style),
          ),
        ],
      ),
    );
  }
}
