// SCR-F30 — Danh sách yêu cầu hỗ trợ của người thân.
// API #103 GET /support-tickets
// Mở từ: F03 (Tài khoản) → mục "Tiện ích" → "Yêu cầu hỗ trợ".
//
// Luồng chính:
//   Bước 1: Mở màn → tải danh sách, yêu cầu có tin mới nhất nằm trên.
//   Bước 2: Đang tải → vòng xoay. Lỗi → câu lỗi + "Thử lại". Trống → lời mời tạo yêu cầu.
//   Bước 3: Bấm "Tạo yêu cầu" → F31. Gửi xong F31 trả về id yêu cầu mới → mở luôn F32.
//   Bước 4: Chạm một yêu cầu → F32.
//   Bước 5: Quay về, kéo xuống hoặc có push → tải lại.
//
// shortcut: chỉ tải 50 yêu cầu gần nhất (như F18, F20).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'f31_support_form_screen.dart';
import 'f32_support_ticket_screen.dart';

// Loại yêu cầu — trùng TICKET_CATEGORIES ở backend
const ticketCategoryLabels = {'TECHNICAL': 'Kỹ thuật', 'SERVICE': 'Dịch vụ', 'PAYMENT': 'Thanh toán', 'OTHER': 'Khác'};

// Nhãn + màu theo trạng thái — trùng TICKET_STATUS ở backend
Widget ticketStatusText(String status) {
  final (String label, Color color) = switch (status) {
    'NEW' => ('Chờ tiếp nhận', const Color(0xFFB26A00)),
    'IN_PROGRESS' => ('Đang xử lý', const Color(0xFF1F5AE0)),
    _ => ('Đã đóng', textMuted),
  };
  return Text(label, style: TextStyle(color: color, fontWeight: FontWeight.w600));
}

class SupportTicketsScreen extends StatefulWidget {
  const SupportTicketsScreen({super.key});

  @override
  State<SupportTicketsScreen> createState() => _SupportTicketsScreenState();
}

// RefreshOnPush: có push tới thì màn tự gọi load()
class _SupportTicketsScreenState extends State<SupportTicketsScreen> with RefreshOnPush {
  // ---------- Trạng thái của màn hình ----------
  List<dynamic>? tickets; // null = đang tải
  ApiError? error; // null = không có lỗi

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  @override
  Future<void> load() async {
    try {
      final data = await callApi('GET', '/support-tickets?size=50');
      if (mounted) {
        setState(() {
          tickets = data['items'];
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  // ---------- Chuyển màn ----------

  // Mở F31. Gửi thành công thì F31 đóng lại và trả về id yêu cầu mới; bấm quay lại thì trả về null.
  Future<void> createTicket() async {
    final newId = await Navigator.push<String>(context, MaterialPageRoute(builder: (_) => const SupportFormScreen()));
    if (newId != null && mounted) await openTicket(newId);
  }

  // Mở F32, quay về thì tải lại danh sách
  Future<void> openTicket(String id) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => SupportTicketScreen(ticketId: id)));
    load();
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Yêu cầu hỗ trợ')),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: createTicket,
        icon: const Icon(Icons.add),
        label: const Text('Tạo yêu cầu'),
      ),
      body: buildBody(),
    );
  }

  Widget buildBody() {
    if (error != null) return ErrorView(error!, onRetry: load);
    if (tickets == null) return const Center(child: CircularProgressIndicator());
    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96), // chừa chỗ cho nút ở góc dưới
        children: [
          if (tickets!.isEmpty) emptyMessage(),
          for (final ticket in tickets!) ticketCard(ticket),
        ],
      ),
    );
  }

  Widget emptyMessage() => const Padding(
    padding: EdgeInsets.symmetric(vertical: 80, horizontal: 24),
    child: Column(
      children: [
        Icon(Icons.support_agent, size: 56, color: primary),
        SizedBox(height: 16),
        Text('Chưa có yêu cầu nào', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
        SizedBox(height: 8),
        Text(
          'Cần trung tâm giúp về thiết bị, dịch vụ hay thanh toán, hãy tạo yêu cầu.',
          textAlign: TextAlign.center,
          style: TextStyle(color: textMuted),
        ),
      ],
    ),
  );

  // Thẻ một yêu cầu: tiêu đề, loại · tên người già, trạng thái, giờ của tin mới nhất
  Widget ticketCard(Map<String, dynamic> ticket) {
    final category = ticketCategoryLabels[ticket['category']] ?? '';
    final elderName = ticket['elderName'];
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: ListTile(
        title: Text(ticket['title'], style: const TextStyle(fontWeight: FontWeight.bold)),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(elderName == null ? category : '$category · $elderName'),
            ticketStatusText(ticket['status']),
            Text(formatDateTime(ticket['lastMessageAt']), style: const TextStyle(color: textMuted, fontSize: 13)),
          ],
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openTicket(ticket['id']),
      ),
    );
  }
}
