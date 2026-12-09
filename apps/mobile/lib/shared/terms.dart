// Điều khoản sử dụng & Chính sách dữ liệu cá nhân — xem ở F02 (đăng ký) và F16 (đăng ký gói, FSD SCR-F16).
import 'package:flutter/material.dart';

import 'theme.dart';

void showTerms(BuildContext context) {
  showDialog(
    context: context,
    builder: (dialogContext) => AlertDialog(
      title: const Text('Điều khoản sử dụng và Chính sách dữ liệu cá nhân'),
      content: const SingleChildScrollView(child: Text(termsText)),
      actions: [TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Đóng'))],
    ),
  );
}

// Nội dung điều khoản — phiên bản khớp TERMS_VERSION ở backend (lưu kèm thời điểm đồng ý, SRS FR-01).
// Đổi nội dung thì tăng cả hai. Số liệu lấy từ SRS: CFG-08 (giữ nhịp tim), CFG-15 (hạn link ảnh), NFR-16 (quyền riêng tư).
const termsText = '''Phiên bản 1.0

1. ElderCare là gì
ElderCare giúp người thân theo dõi người cao tuổi (NCT) qua camera, vòng tay và nút SOS. Khi có dấu hiệu bất thường (ngã, nhịp tim bất thường, bấm SOS), hệ thống báo cho người thân và trung tâm theo dõi.
ElderCare không chẩn đoán bệnh và không thay thế cấp cứu 115. Khi khẩn cấp, hãy gọi 115.

2. Dữ liệu chúng tôi thu thập
- Của bạn: họ tên, ngày sinh, số điện thoại.
- Của NCT do bạn khai: họ tên, ngày sinh, giới tính, địa chỉ, số điện thoại, hồ sơ y tế (bệnh nền, dị ứng, thuốc đang dùng…).
- Từ thiết bị: ảnh và đoạn video ngắn lúc camera phát hiện ngã, nhịp tim và SpO2 từ vòng tay, vị trí GPS khi bấm SOS hoặc vòng tay báo ngã.
Hệ thống không ghi hình liên tục; nhân viên chỉ xem camera trực tiếp tối đa 5 phút mỗi lần.

3. Mục đích dùng
Chỉ để phát hiện và xử lý sự cố cho NCT: báo người thân, để nhân viên trung tâm đánh giá và điều nhân viên hiện trường tới hỗ trợ. Dữ liệu không dùng để quảng cáo và không dùng để huấn luyện mô hình.

4. Ai được xem
- Bạn (người thân quản lý NCT).
- Nhân viên trung tâm được giao theo dõi NCT, chỉ khi NCT có gói dịch vụ còn hiệu lực và bạn đã đồng ý khi mua gói.
- Nhân viên hiện trường được điều tới: chỉ thông tin cần để hỗ trợ (họ tên, địa chỉ, vị trí, dị ứng, bệnh nền).
Quản trị viên không xem dữ liệu sức khỏe. Chúng tôi không bán hay chia sẻ dữ liệu cho bên thứ ba, trừ khi pháp luật yêu cầu.

5. Lưu giữ và bảo vệ
- Hồ sơ y tế được mã hóa khi lưu; ảnh và video chỉ mở được qua đường dẫn có hạn 1 giờ.
- Nhịp tim tự xóa sau 30 ngày.
- Thông tin thẻ / ví không lưu ở ElderCare (thanh toán qua VNPay / MoMo).

6. Quyền của bạn
Bạn xem và sửa được hồ sơ của mình và của NCT trong ứng dụng, xóa NCT khi không còn gói đang dùng và không có sự cố đang mở. Cần xóa tài khoản hoặc hỏi về dữ liệu, gọi tổng đài $supportPhone.

Bằng việc tick ô đồng ý, bạn xác nhận đã đọc điều khoản này và đồng ý cho ElderCare xử lý dữ liệu như trên theo Luật Bảo vệ dữ liệu cá nhân và Nghị định 13/2023/NĐ-CP.''';
