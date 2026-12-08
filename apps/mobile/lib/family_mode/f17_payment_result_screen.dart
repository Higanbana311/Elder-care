// SCR-F17 — Kết quả thanh toán (FR-21, FR-22). API #34 GET /payments/:id mỗi 2 giây, tối đa 60 giây.
// Gói chỉ kích hoạt khi cổng gửi IPN cho backend; màn này chỉ hỏi lại kết quả.
import 'dart:async';

import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

class PaymentResultScreen extends StatefulWidget {
  const PaymentResultScreen({super.key, required this.paymentId, required this.packageName});

  final String paymentId;
  final String packageName;

  @override
  State<PaymentResultScreen> createState() => _PaymentResultScreenState();
}

class _PaymentResultScreenState extends State<PaymentResultScreen> {
  String status = 'PENDING'; // PENDING | PAID | FAILED | EXPIRED | TIMEOUT (hết 60 giây vẫn chờ)
  Timer? timer;
  final startedAt = DateTime.now();

  @override
  void initState() {
    super.initState();
    check();
    timer = Timer.periodic(const Duration(seconds: 2), (_) => check());
  }

  @override
  void dispose() {
    timer?.cancel();
    super.dispose();
  }

  Future<void> check() async {
    try {
      final p = await callApi('GET', '/payments/${widget.paymentId}');
      if (!mounted) return;
      var next = p['status'];
      if (next == 'PENDING' && DateTime.now().difference(startedAt).inSeconds >= 60) next = 'TIMEOUT';
      if (next != 'PENDING') timer?.cancel();
      setState(() => status = next);
    } on ApiError {
      // Mất mạng thoáng qua: lần hỏi sau thử lại
    }
  }

  // Về trang NCT (F06): bỏ F17, F16, F15
  void backToElder() {
    var count = 0;
    Navigator.of(context).popUntil((_) => count++ >= 3);
  }

  @override
  Widget build(BuildContext context) {
    final Widget body;
    if (status == 'PENDING') {
      body = const Column(
        mainAxisSize: MainAxisSize.min,
        children: [CircularProgressIndicator(), SizedBox(height: 16), Text('Đang xác nhận thanh toán…')],
      );
    } else if (status == 'PAID') {
      body = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.check_circle, color: Color(0xFF1B7F3B), size: 72),
          const SizedBox(height: 16),
          Text('Đăng ký thành công — ${widget.packageName}', textAlign: TextAlign.center),
          const SizedBox(height: 24),
          FilledButton(onPressed: backToElder, child: const Text('Về trang người cao tuổi')),
        ],
      );
    } else if (status == 'TIMEOUT') {
      body = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Text('Chưa nhận được kết quả. Chúng tôi sẽ thông báo khi có kết quả.', textAlign: TextAlign.center),
          const SizedBox(height: 24),
          FilledButton(onPressed: backToElder, child: const Text('Về trang người cao tuổi')),
        ],
      );
    } else {
      // FAILED / EXPIRED
      body = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.error, color: danger, size: 72),
          const SizedBox(height: 16),
          const Text('Thanh toán chưa thành công'),
          const SizedBox(height: 24),
          FilledButton(onPressed: () => Navigator.pop(context), child: const Text('Thử lại')), // → F16 giữ lựa chọn
        ],
      );
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Kết quả thanh toán'), automaticallyImplyLeading: status != 'PENDING'),
      body: Center(child: Padding(padding: const EdgeInsets.all(24), child: body)),
    );
  }
}
