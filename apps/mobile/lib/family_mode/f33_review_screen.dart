// SCR-F33 — Chấm sao sau sự cố (người thân).
// Mở từ: F19 (chi tiết sự cố) → nút "Đánh giá", chỉ có khi sự cố đã đóng với kết quả "Đã cứu hộ".
// API: #121 POST /incidents/:id/review { rating, comment }
//
// Luồng chính:
//   Bước 1: Chọn 1–5 sao (bắt buộc), viết nhận xét (không bắt buộc, tối đa 500 ký tự).
//   Bước 2: Bấm "Gửi đánh giá". Chưa chọn sao → báo ngay dưới hàng sao, không gọi máy chủ.
//   Bước 3: Gửi xong → báo "Đã gửi đánh giá", quay về F19. F19 tự hỏi lại và hiện số sao.
//   Bước 4: Lỗi từng ô → hiện dưới ô đó. Sự cố đã được đánh giá trước rồi → báo và quay về F19. Lỗi khác → báo, ở lại màn.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';

class ReviewScreen extends StatefulWidget {
  const ReviewScreen({super.key, required this.incidentId});

  final String incidentId; // sự cố đang được đánh giá

  @override
  State<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends State<ReviewScreen> {
  // ---------- Trạng thái của màn hình ----------

  int rating = 0; // số sao đã chọn · 0 = chưa chọn
  final comment = TextEditingController(); // chữ trong ô nhận xét
  String? ratingError; // câu lỗi dưới hàng sao
  String? commentError; // câu lỗi dưới ô nhận xét
  bool sending = false; // đang gửi → khóa nút để không gửi hai lần

  @override
  void dispose() {
    comment.dispose();
    super.dispose();
  }

  // ---------- Gọi máy chủ ----------

  Future<void> submit() async {
    if (rating == 0) {
      setState(() => ratingError = 'Vui lòng chọn số sao');
      return;
    }
    setState(() {
      sending = true;
      ratingError = null;
      commentError = null;
    });
    try {
      await callApi('POST', '/incidents/${widget.incidentId}/review', {
        'rating': rating,
        'comment': comment.text.trim(),
      });
      if (!mounted) return;
      showToast(context, 'Đã gửi đánh giá', success: true);
      Navigator.pop(context); // về F19
    } on ApiError catch (e) {
      if (!mounted) return;
      setState(() {
        sending = false;
        ratingError = e.fieldError('rating');
        commentError = e.fieldError('comment');
      });
      if (ratingError == null && commentError == null) showToast(context, e.message);
      if (e.code == 'REVIEW_EXISTS') Navigator.pop(context); // F19 sẽ hiện đánh giá đã có
    }
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Đánh giá')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text(
            'Bạn hài lòng với nhân viên hỗ trợ ở mức nào?',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 16),
          // 5 ngôi sao: sao từ 1 tới số đã chọn thì tô đầy
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              for (var star = 1; star <= 5; star++)
                IconButton(
                  tooltip: '$star sao',
                  iconSize: 40,
                  color: Colors.amber.shade800,
                  icon: Icon(star <= rating ? Icons.star : Icons.star_border),
                  onPressed: sending ? null : () => setState(() => rating = star),
                ),
            ],
          ),
          if (ratingError != null) Text(ratingError!, textAlign: TextAlign.center, style: const TextStyle(color: danger)),
          const SizedBox(height: 16),
          TextField(
            controller: comment,
            enabled: !sending,
            maxLength: 500,
            maxLines: 4,
            decoration: InputDecoration(labelText: 'Nhận xét (không bắt buộc)', errorText: commentError),
          ),
          const SizedBox(height: 8),
          const Text('Đánh giá gửi rồi thì không sửa được.', style: TextStyle(color: textMuted)),
          const SizedBox(height: 16),
          FilledButton(onPressed: sending ? null : submit, child: Text(sending ? 'Đang gửi…' : 'Gửi đánh giá')),
        ],
      ),
    );
  }
}
