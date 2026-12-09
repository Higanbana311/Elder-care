// SCR-F17 — Kết quả thanh toán (FR-21, FR-22). API #34 GET /payments/:id mỗi 2 giây, tối đa 60 giây.
// Gói chỉ kích hoạt khi cổng gửi IPN cho backend; màn này chỉ hỏi lại kết quả.
// 60 giây tính từ lúc người dùng quay lại app (SRS FR-21 bước 5): F17 mở ngay khi trang cổng vừa bật, người dùng có thể trả
// tiền lâu hơn 60 giây — mỗi lần app trở lại màn hình thì đếm lại từ đầu.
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

class _PaymentResultScreenState extends State<PaymentResultScreen> with WidgetsBindingObserver {
  String status = 'PENDING'; // PENDING | PAID | FAILED | EXPIRED | TIMEOUT (hết 60 giây vẫn chờ)
  Timer? timer;
  var startedAt = DateTime.now();
  String? planEndDate; // PAID: "… hiệu lực đến dd/MM/yyyy"

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    check();
    timer = Timer.periodic(const Duration(seconds: 2), (_) => check());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    timer?.cancel();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && status == 'PENDING') startedAt = DateTime.now();
  }

  Future<void> check() async {
    try {
      final p = await callApi('GET', '/payments/${widget.paymentId}');
      if (!mounted) return;
      var next = p['status'];
      if (next == 'PENDING' && DateTime.now().difference(startedAt).inSeconds >= 60) next = 'TIMEOUT';
      if (next != 'PENDING') timer?.cancel();
      setState(() {
        status = next;
        planEndDate = p['planEndDate'];
      });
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
          Text(
            'Đăng ký thành công — ${widget.packageName}'
            '${planEndDate != null ? ' hiệu lực đến ${formatDate(planEndDate)}' : ''}',
            textAlign: TextAlign.center,
          ),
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
