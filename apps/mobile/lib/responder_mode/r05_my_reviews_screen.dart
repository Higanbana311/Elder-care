// SCR-R05 — Đánh giá của tôi (nhân viên hiện trường).
// Mở từ: R03 (lịch sử cứu hộ) → nút "Đánh giá", hoặc chạm thông báo REVIEW_RECEIVED.
// API: #123 GET /responder/reviews → { items, total, average }
//
// Luồng chính:
//   Bước 1: Mở màn → gọi #123 (hiện vòng xoay trong lúc chờ). Lỗi → khung lỗi + nút "Thử lại".
//   Bước 2: Chưa có đánh giá → "Chưa có đánh giá nào".
//   Bước 3: Có đánh giá → thẻ điểm trung bình + số lượt, bên dưới là từng nhận xét, mới nhất trước.
//   Bước 4: Kéo xuống hoặc có push mới → tải lại.
// Máy chủ không gửi tên người thân cho màn này.
// shortcut: chỉ tải 50 đánh giá mới nhất — thêm cuộn tải tiếp khi danh sách dài. Điểm trung bình vẫn tính trên tất cả.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/push.dart';
import '../shared/theme.dart';

class MyReviewsScreen extends StatefulWidget {
  const MyReviewsScreen({super.key});

  @override
  State<MyReviewsScreen> createState() => _MyReviewsScreenState();
}

// RefreshOnPush: có push tới thì tự gọi load()
class _MyReviewsScreenState extends State<MyReviewsScreen> with RefreshOnPush {
  // ---------- Trạng thái của màn hình ----------

  Map<String, dynamic>? data; // { items, total, average } · null = chưa tải xong
  ApiError? error; // lỗi khi tải · null = không có lỗi

  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  @override
  Future<void> load() async {
    try {
      final loaded = await callApi('GET', '/responder/reviews?size=50');
      if (mounted) {
        setState(() {
          data = loaded;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Đánh giá của tôi')),
      body: data == null
          ? Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load))
          : RefreshIndicator(onRefresh: load, child: reviewList(data!)),
    );
  }

  // ListView kể cả khi trống, để vẫn kéo xuống tải lại được
  Widget reviewList(Map<String, dynamic> data) {
    final items = data['items'] as List;
    return ListView(
      physics: const AlwaysScrollableScrollPhysics(),
      padding: const EdgeInsets.all(16),
      children: [
        if (items.isEmpty)
          const Padding(
            padding: EdgeInsets.all(48),
            child: Text('Chưa có đánh giá nào', textAlign: TextAlign.center),
          )
        else
          Card(
            child: ListTile(
              leading: Icon(Icons.star, size: 40, color: Colors.amber.shade800),
              title: Text('${data['average']} / 5', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
              subtitle: Text('Điểm trung bình của ${data['total']} lượt đánh giá'),
            ),
          ),
        for (final review in items) reviewCard(review),
      ],
    );
  }

  // Một đánh giá: số sao, nhận xét (nếu có), người cao tuổi, ngày giờ
  Widget reviewCard(Map<String, dynamic> review) {
    final int rating = review['rating'];
    return Card(
      child: ListTile(
        title: Text(
          '★' * rating + '☆' * (5 - rating), // 4 sao → "★★★★☆"
          semanticsLabel: '$rating trên 5 sao',
          style: TextStyle(fontSize: 20, color: Colors.amber.shade800),
        ),
        subtitle: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (review['comment'] != null) Text(review['comment'], style: const TextStyle(fontSize: 16)),
            Text(
              '${review['elderName'] ?? 'Người cao tuổi'} · ${formatDateTime(review['createdAt'])}',
              style: const TextStyle(color: textMuted),
            ),
          ],
        ),
      ),
    );
  }
}
