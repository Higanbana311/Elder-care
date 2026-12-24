// SCR-F29 — Chọn mã giảm giá. API #117 GET /vouchers/available?packageId=
// Mở từ F16. Backend chỉ trả mã dùng được cho gói đang mua và đã tính sẵn số giảm, số phải trả.
//
// Luồng chính:
//   Bước 1: Mở màn → tải các mã dùng được cho gói.
//   Bước 2: Chạm một mã → đóng màn, đưa mã đó về F16 (Navigator.pop).
//   Bước 3: Bấm nút quay lại → về F16, không đổi gì.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/theme.dart';

class VouchersScreen extends StatefulWidget {
  const VouchersScreen({super.key, required this.packageId});

  final String packageId;

  @override
  State<VouchersScreen> createState() => _VouchersScreenState();
}

class _VouchersScreenState extends State<VouchersScreen> {
  List<dynamic>? vouchers; // null = đang tải
  ApiError? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/vouchers/available?packageId=${widget.packageId}');
      if (mounted) {
        setState(() {
          vouchers = data;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (!mounted) return;
      if (vouchers == null) {
        setState(() => error = e);
      } else {
        showToast(context, e.message); // đang có danh sách thì giữ lại, chỉ báo lỗi
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final list = vouchers;
    return Scaffold(
      appBar: AppBar(title: const Text('Chọn mã giảm giá')),
      body: list == null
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
          : RefreshIndicator(
              onRefresh: load,
              child: ListView(
                physics: const AlwaysScrollableScrollPhysics(),
                padding: const EdgeInsets.all(16),
                children: [
                  if (list.isEmpty)
                    const Padding(
                      padding: EdgeInsets.only(top: 48),
                      child: Text('Chưa có mã giảm giá nào dùng được cho gói này', textAlign: TextAlign.center),
                    ),
                  for (final v in list) voucherCard(v),
                ],
              ),
            ),
    );
  }

  Widget voucherCard(Map<String, dynamic> v) => Card(
    child: ListTile(
      leading: const Icon(Icons.local_offer_outlined),
      title: Text('${v['code']} · giảm ${formatMoney(v['discount'])}'),
      subtitle: Text('${v['description']}\nCòn phải trả ${formatMoney(v['finalAmount'])} · Hạn dùng ${formatDate(v['endDate'])}'),
      isThreeLine: true,
      onTap: () => Navigator.pop(context, v), // trả mã về F16
    ),
  );
}
