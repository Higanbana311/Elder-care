// SCR-F31 — Tạo yêu cầu hỗ trợ.
// API #10 GET /elders (danh sách chọn người cao tuổi) · #102 POST /support-tickets
// Mở từ: F30 → "Tạo yêu cầu".
//
// Luồng chính:
//   Bước 1: Mở màn → tải danh sách người cao tuổi của mình.
//   Bước 2: Chọn loại, người liên quan (không bắt buộc), nhập tiêu đề và nội dung.
//   Bước 3: Bấm "Gửi yêu cầu" → máy chủ lưu → đóng màn, trả id về F30 để mở F32.
//   Lỗi: nhập sai ô nào → chữ đỏ dưới ô đó. Lỗi khác → thông báo nhỏ, nội dung đã gõ còn nguyên.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/theme.dart';
import 'f30_support_tickets_screen.dart';

class SupportFormScreen extends StatefulWidget {
  const SupportFormScreen({super.key});

  @override
  State<SupportFormScreen> createState() => _SupportFormScreenState();
}

class _SupportFormScreenState extends State<SupportFormScreen> {
  // ---------- Trạng thái của màn hình ----------
  List<dynamic>? elders; // người cao tuổi của mình · null = đang tải
  ApiError? loadError; // lỗi khi tải danh sách

  String? category; // null = chưa chọn
  String? elderId; // null = không chọn ai
  final titleController = TextEditingController();
  final contentController = TextEditingController();
  Map<String, String?> fieldErrors = {}; // câu lỗi dưới từng ô
  bool sending = false; // đang gửi → khóa nút, tránh bấm hai lần

  @override
  void initState() {
    super.initState();
    load();
  }

  @override
  void dispose() {
    titleController.dispose();
    contentController.dispose();
    super.dispose();
  }

  // ---------- Gọi máy chủ ----------

  Future<void> load() async {
    setState(() => loadError = null);
    try {
      final data = await callApi('GET', '/elders');
      if (mounted) setState(() => elders = data);
    } on ApiError catch (e) {
      if (mounted) setState(() => loadError = e);
    }
  }

  Future<void> send() async {
    setState(() {
      sending = true;
      fieldErrors = {};
    });
    try {
      final ticket = await callApi('POST', '/support-tickets', {
        'elderId': elderId,
        'category': category,
        'title': titleController.text.trim(),
        'content': contentController.text.trim(),
      });
      if (!mounted) return;
      showToast(context, 'Đã gửi yêu cầu', success: true);
      Navigator.pop<String>(context, ticket['id']); // F30 nhận id này rồi mở F32
    } on ApiError catch (e) {
      if (!mounted) return;
      setState(() {
        sending = false;
        for (final field in ['category', 'title', 'content']) {
          fieldErrors[field] = e.fieldError(field);
        }
      });
      if (e.code != 'VALIDATION_ERROR') showToast(context, e.message);
    }
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Tạo yêu cầu hỗ trợ')),
      body: buildBody(),
    );
  }

  Widget buildBody() {
    if (loadError != null) return ErrorView(loadError!, onRetry: load);
    if (elders == null) return const Center(child: CircularProgressIndicator());
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        DropdownButtonFormField<String>(
          initialValue: category,
          decoration: InputDecoration(labelText: 'Loại yêu cầu', errorText: fieldErrors['category']),
          items: [
            for (final entry in ticketCategoryLabels.entries)
              DropdownMenuItem(value: entry.key, child: Text(entry.value)),
          ],
          onChanged: (value) => category = value,
        ),
        const SizedBox(height: 16),
        DropdownButtonFormField<String?>(
          initialValue: elderId,
          isExpanded: true, // tên dài không tràn ra ngoài
          decoration: const InputDecoration(labelText: 'Người cao tuổi liên quan (không bắt buộc)'),
          items: [
            const DropdownMenuItem(value: null, child: Text('Không chọn')),
            for (final elder in elders!) DropdownMenuItem(value: elder['id'], child: Text(elder['fullName'])),
          ],
          onChanged: (value) => elderId = value,
        ),
        const SizedBox(height: 16),
        TextField(
          controller: titleController,
          maxLength: 100,
          decoration: InputDecoration(labelText: 'Tiêu đề', errorText: fieldErrors['title']),
        ),
        const SizedBox(height: 8),
        TextField(
          controller: contentController,
          maxLength: 1000,
          minLines: 5,
          maxLines: 10,
          decoration: InputDecoration(
            labelText: 'Nội dung',
            alignLabelWithHint: true,
            errorText: fieldErrors['content'],
          ),
        ),
        const SizedBox(height: 8),
        FilledButton(onPressed: sending ? null : send, child: Text(sending ? 'Đang gửi…' : 'Gửi yêu cầu')),
      ],
    );
  }
}
