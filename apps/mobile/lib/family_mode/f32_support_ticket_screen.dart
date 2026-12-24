// SCR-F32 — Trao đổi trong một yêu cầu hỗ trợ.
// API #104 GET /support-tickets/:id · #105 POST /support-tickets/:id/messages · #107 POST /support-tickets/:id/close
// Mở từ: F30 (chạm một yêu cầu, hoặc vừa tạo xong ở F31) · chạm thông báo SUPPORT_REPLIED / SUPPORT_CLOSED (push, F20).
//
// Luồng chính:
//   Bước 1: Mở màn → tải yêu cầu kèm mọi tin nhắn, cuộn xuống tin mới nhất.
//   Bước 2: Gõ tin, bấm nút gửi → máy chủ trả lại yêu cầu mới nhất → vẽ lại. Gửi được cả khi chưa ai nhận.
//   Bước 3: Bấm "Đóng" → hỏi lại → đóng yêu cầu. Đã đóng thì ẩn ô nhập tin.
//   Bước 4: Có push hoặc kéo xuống → tải lại. Đây không phải chat tức thời.
//   Lỗi: trung tâm vừa đóng trước đó (TICKET_CLOSED) → báo câu lỗi rồi tải lại, ô nhập biến mất.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'f30_support_tickets_screen.dart';

class SupportTicketScreen extends StatefulWidget {
  const SupportTicketScreen({super.key, required this.ticketId});

  final String ticketId;

  @override
  State<SupportTicketScreen> createState() => _SupportTicketScreenState();
}

class _SupportTicketScreenState extends State<SupportTicketScreen> with RefreshOnPush {
  // ---------- Trạng thái của màn hình ----------
  Map<String, dynamic>? ticket; // null = đang tải
  ApiError? error; // lỗi khi tải lần đầu
  bool busy = false; // đang gửi tin hoặc đang đóng → khóa nút
  String? contentError; // câu lỗi dưới ô nhập tin
  final contentController = TextEditingController();
  final scrollController = ScrollController();

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    contentController.dispose();
    scrollController.dispose();
    super.dispose();
  }

  // ---------- Gọi máy chủ ----------

  @override
  Future<void> load() async {
    try {
      showTicket(await callApi('GET', '/support-tickets/${widget.ticketId}'));
    } on ApiError catch (e) {
      if (!mounted) return;
      if (ticket == null) {
        setState(() => error = e);
      } else {
        showToast(context, e.message); // đã có nội dung thì giữ nguyên, chỉ báo lỗi
      }
    }
  }

  // Vẽ lại màn với dữ liệu mới, xong thì cuộn xuống tin cuối
  void showTicket(Map<String, dynamic> newTicket) {
    if (!mounted) return;
    setState(() {
      ticket = newTicket;
      error = null;
    });
    // Phải chờ Flutter vẽ xong tin mới thì mới biết đáy danh sách ở đâu
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (scrollController.hasClients) scrollController.jumpTo(scrollController.position.maxScrollExtent);
    });
  }

  Future<void> sendMessage() async {
    setState(() {
      busy = true;
      contentError = null;
    });
    try {
      final path = '/support-tickets/${widget.ticketId}/messages';
      final updated = await callApi('POST', path, {'content': contentController.text.trim()});
      if (!mounted) return;
      contentController.clear();
      showTicket(updated);
    } on ApiError catch (e) {
      if (!mounted) return;
      contentError = e.fieldError('content');
      if (contentError == null) showToast(context, e.message);
      if (e.code == 'TICKET_CLOSED') load();
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> closeTicket() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Đóng yêu cầu'),
        content: const Text('Đóng rồi thì không nhắn thêm được. Muốn hỏi tiếp, bạn tạo yêu cầu mới.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Hủy')),
          TextButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Đóng yêu cầu')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;

    setState(() => busy = true);
    try {
      showTicket(await callApi('POST', '/support-tickets/${widget.ticketId}/close'));
    } on ApiError catch (e) {
      if (!mounted) return;
      showToast(context, e.message);
      if (e.code == 'TICKET_CLOSED') load();
    }
    if (mounted) setState(() => busy = false);
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final isOpen = ticket != null && ticket!['status'] != 'CLOSED';
    return Scaffold(
      appBar: AppBar(
        title: const Text('Yêu cầu hỗ trợ'),
        actions: [if (isOpen) TextButton(onPressed: busy ? null : closeTicket, child: const Text('Đóng'))],
      ),
      body: buildBody(isOpen),
    );
  }

  Widget buildBody(bool isOpen) {
    if (error != null) return ErrorView(error!, onRetry: load);
    if (ticket == null) return const Center(child: CircularProgressIndicator());
    return Column(
      children: [
        Expanded(
          child: RefreshIndicator(
            onRefresh: load,
            child: SingleChildScrollView(
              controller: scrollController,
              physics: const AlwaysScrollableScrollPhysics(), // ít tin vẫn kéo xuống tải lại được
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  ticketInfo(),
                  const Divider(height: 32),
                  for (final message in ticket!['messages']) messageBubble(message),
                ],
              ),
            ),
          ),
        ),
        SafeArea(child: isOpen ? messageInput() : closedNote()),
      ],
    );
  }

  // Phần đầu: tiêu đề, loại · người cao tuổi, trạng thái, nhân viên đang xử lý
  Widget ticketInfo() {
    final category = ticketCategoryLabels[ticket!['category']] ?? '';
    final elderName = ticket!['elderName'];
    final handler = ticket!['handledByName'];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(ticket!['title'], style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
        const SizedBox(height: 4),
        Text(elderName == null ? category : '$category · $elderName', style: const TextStyle(color: textMuted)),
        ticketStatusText(ticket!['status']),
        if (handler != null) Text('Nhân viên xử lý: $handler', style: const TextStyle(color: textMuted)),
      ],
    );
  }

  // Một tin nhắn: của mình nằm bên phải, của trung tâm nằm bên trái
  Widget messageBubble(Map<String, dynamic> message) {
    final isMine = message['senderRole'] == 'FAMILY';
    return Align(
      alignment: isMine ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 300),
        margin: const EdgeInsets.only(bottom: 10),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: isMine ? const Color(0xFFDDEFF1) : const Color(0xFFF1F4F5),
          borderRadius: BorderRadius.circular(14),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              isMine ? 'Bạn' : message['senderName'] ?? 'Trung tâm',
              style: const TextStyle(fontWeight: FontWeight.bold, color: primary),
            ),
            Text(message['content'], style: const TextStyle(fontSize: 16)),
            Text(formatDateTime(message['at']), style: const TextStyle(color: textMuted, fontSize: 12)),
          ],
        ),
      ),
    );
  }

  Widget messageInput() => Padding(
    padding: const EdgeInsets.fromLTRB(16, 4, 8, 12),
    child: Row(
      children: [
        Expanded(
          child: TextField(
            controller: contentController,
            maxLength: 1000,
            minLines: 1,
            maxLines: 4,
            decoration: InputDecoration(hintText: 'Nhập tin nhắn', counterText: '', errorText: contentError),
          ),
        ),
        IconButton(
          tooltip: 'Gửi',
          onPressed: busy ? null : sendMessage,
          icon: const Icon(Icons.send, color: primary),
        ),
      ],
    ),
  );

  Widget closedNote() => const Padding(
    padding: EdgeInsets.all(16),
    child: Text(
      'Yêu cầu đã đóng. Muốn hỏi tiếp, bạn tạo yêu cầu mới.',
      textAlign: TextAlign.center,
      style: TextStyle(color: textMuted),
    ),
  );
}
