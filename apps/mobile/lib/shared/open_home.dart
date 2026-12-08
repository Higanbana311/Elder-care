// Sau khi đăng nhập / đăng ký: mở trang chủ theo vai trò (FR-02, FSD §3.1).
import 'package:flutter/material.dart';

import '../family_mode/f04_family_home.dart';
import '../responder_mode/r01_responder_home.dart';
import 'f03_account_screen.dart';
import 'push.dart';

void openHome(BuildContext context, Map<String, dynamic> me) {
  Widget screen;
  if (me['mustChangePassword'] == true) {
    // QT-13: tài khoản dùng mật khẩu tạm → phải đổi mật khẩu trước
    screen = const AccountScreen(forceChangePassword: true);
  } else if (me['role'] == 'RESPONDER') {
    screen = const ResponderHome(); // R01
  } else {
    screen = const FamilyHome(); // F04
  }

  registerPushToken(); // FR-55: máy này nhận push của tài khoản vừa vào

  // Xóa hết các màn trước (đăng nhập, đăng ký) để bấm Back không quay lại được
  Navigator.of(context).pushAndRemoveUntil(MaterialPageRoute(builder: (_) => screen), (route) => false);
}
