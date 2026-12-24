// SCR-F27 — Lịch sử giao dịch. API #115 GET /payments?status=&page=&size= (đơn của mình, mới trước)
// Mở từ F03 (Tài khoản) → mục "Tiện ích". Chạm một đơn → F28.
//
// Luồng chính:
//   Bước 1: Mở màn → tải trang 1 (20 đơn mới nhất).
//   Bước 2: Chọn trạng thái ở hàng trên cùng → tải lại từ trang 1 theo trạng thái đó.
//   Bước 3: Cuộn gần tới cuối → tải trang tiếp theo, nối vào danh sách. Đủ tổng số đơn thì thôi.
//   Bước 4: Kéo xuống, có push, hoặc quay về từ F28 → tải lại từ trang 1.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'f15_packages_screen.dart'; // paymentStatusLabels, providerLabels, tierLabels
import 'f28_payment_detail_screen.dart';

class PaymentsScreen extends StatefulWidget {
  const PaymentsScreen({super.key});

  @override
  State<PaymentsScreen> createState() => _PaymentsScreenState();
}

class _PaymentsScreenState extends State<PaymentsScreen> with RefreshOnPush {
  List<dynamic>? items; // null = đang tải lần đầu
  int page = 1; // trang đã tải gần nhất
  int total = 0; // tổng số đơn theo bộ lọc, để biết còn trang sau không
  String? status; // trạng thái đang lọc, null = tất cả
  bool loadingMore = false; // đang tải trang tiếp theo
  ApiError? error;
  final scroll = ScrollController(); // theo dõi vị trí cuộn

  @override
  void initState() {
    super.initState();
    scroll.addListener(() {
      // Còn cách cuối danh sách dưới 200 điểm ảnh → tải thêm
      if (scroll.position.pixels >= scroll.position.maxScrollExtent - 200) loadMore();
    });
    load();
  }

  @override
  void dispose() {
    scroll.dispose();
    super.dispose();
  }

  // Gọi #115 cho một trang, theo trạng thái đang chọn
  Future<dynamic> fetchPage(int p) {
    final filter = status == null ? '' : '&status=$status';
    return callApi('GET', '/payments?page=$p&size=20$filter');
  }

  // Tải lại từ trang 1
  @override
  Future<void> load() async {
    final askedStatus = status;
    try {
      final data = await fetchPage(1);
      if (!mounted || askedStatus != status) return; // đã đổi bộ lọc trong lúc chờ → bỏ kết quả cũ
      setState(() {
        items = data['items'];
        total = data['total'];
        page = 1;
        error = null;
      });
    } on ApiError catch (e) {
      if (!mounted || askedStatus != status) return;
      if (items == null) {
        setState(() => error = e); // chưa có gì để hiện → khung lỗi
      } else {
        showToast(context, e.message); // đang có danh sách → giữ lại, chỉ báo lỗi
      }
    }
  }

  // Tải trang tiếp theo và nối vào cuối danh sách
  Future<void> loadMore() async {
    if (loadingMore || items == null) return; // đang tải rồi thì thôi
    if (items!.length >= total) return; // đã hiện đủ mọi đơn
    final before = items; // nhớ danh sách lúc bắt đầu gọi
    setState(() => loadingMore = true);
    try {
      final data = await fetchPage(page + 1);
      // items còn đúng là danh sách lúc nãy thì mới nối. Khác = đã tải lại từ trang 1 trong lúc chờ → bỏ trang này.
      if (mounted && items == before) {
        setState(() {
          items = [...before!, ...data['items']]; // đơn cũ + đơn của trang mới
          total = data['total'];
          page = page + 1;
        });
      }
    } on ApiError catch (e) {
      if (mounted) showToast(context, e.message); // cuộn lại xuống cuối để thử lại
    }
    if (mounted) setState(() => loadingMore = false);
  }

  // Bấm một trạng thái ở hàng trên cùng
  void changeStatus(String? value) {
    setState(() {
      status = value;
      items = null;
      error = null;
    });
    load();
  }

  // Nút "Thử lại" ở khung lỗi
  void retry() {
    setState(() => error = null);
    load();
  }

  // Chạm một đơn → F28; quay về thì tải lại
  Future<void> open(String id) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => PaymentDetailScreen(paymentId: id)));
    load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Lịch sử giao dịch')),
      body: Column(
        children: [
          // Hàng chọn trạng thái: Tất cả · Chờ thanh toán · Đã thanh toán · …
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(
              children: [
                filterChip('Tất cả', null),
                for (final entry in paymentStatusLabels.entries) filterChip(entry.value, entry.key),
              ],
            ),
          ),
          Expanded(child: buildList()),
        ],
      ),
    );
  }

  Widget filterChip(String label, String? value) => Padding(
    padding: const EdgeInsets.only(right: 8),
    child: ChoiceChip(label: Text(label), selected: status == value, onSelected: (_) => changeStatus(value)),
  );

  // Ba trường hợp: tải lỗi · đang tải · có dữ liệu
  Widget buildList() {
    if (error != null) return Center(child: ErrorView(error!, onRetry: retry));
    if (items == null) return const Center(child: CircularProgressIndicator());
    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        controller: scroll,
        physics: const AlwaysScrollableScrollPhysics(), // ít đơn vẫn kéo xuống tải lại được
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        children: [
          if (items!.isEmpty)
            Padding(
              padding: const EdgeInsets.all(48),
              child: Text(
                status == null ? 'Chưa có giao dịch nào' : 'Không có giao dịch ở trạng thái này',
                textAlign: TextAlign.center,
              ),
            ),
          for (final p in items!) paymentCard(p),
          if (loadingMore)
            const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            ),
        ],
      ),
    );
  }

  // Một đơn: tên gói, người cao tuổi, thời gian · bên phải là số tiền và trạng thái
  Widget paymentCard(Map<String, dynamic> p) => Card(
    child: ListTile(
      title: Text(p['packageName'] ?? tierLabels[p['tier']] ?? 'Gói dịch vụ'),
      subtitle: Text('${p['elderName'] ?? '—'}\n${formatDateTime(p['createdAt'])}'),
      isThreeLine: true,
      trailing: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.end,
        children: [
          Text(formatMoney(p['amount']), style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold)),
          const SizedBox(height: 4),
          Text(paymentStatusLabels[p['status']] ?? p['status'], style: TextStyle(color: paymentStatusColor(p['status']))),
        ],
      ),
      onTap: () => open(p['id']),
    ),
  );
}
