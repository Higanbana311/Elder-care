// Điểm bắt đầu của app. Chọn màn mở đầu theo FSD §3.1:
//   - Máy đã gắn làm máy NCT (có deviceKey) → E03
//   - Chưa có token trên máy            → E01 (Gắn máy, có nút Đăng nhập)
//   - Có token → hỏi backend GET /me     → FAMILY: F04 · RESPONDER: R01 · mật khẩu tạm: F03 đổi mật khẩu
//   - Token hết hạn / bị thu hồi         → xóa token → E01
import 'package:flutter/material.dart';

import 'elder_mode/e01_pair_screen.dart';
import 'elder_mode/e03_elder_home.dart';
import 'shared/api_client.dart';
import 'shared/open_home.dart';
import 'shared/push.dart';
import 'shared/session.dart';
import 'shared/theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  try {
    await initPush(); // FCM; build không có cấu hình Firebase thì bỏ qua
  } catch (e) {
    debugPrint('Không khởi động được push: $e'); // app vẫn chạy, chỉ không nhận push
  }
  runApp(
    MaterialApp(
      title: 'ElderCare',
      theme: appTheme,
      debugShowCheckedModeBanner: false,
      navigatorKey: navigatorKey, // để mở màn khi chạm thông báo
      home: const StartScreen(),
    ),
  );
}

class StartScreen extends StatefulWidget {
  const StartScreen({super.key});

  @override
  State<StartScreen> createState() => _StartScreenState();
}

class _StartScreenState extends State<StartScreen> {
  String? error; // mất mạng khi mở app

  @override
  void initState() {
    super.initState();
    start();
  }

  Future<void> start() async {
    setState(() => error = null);

    // Bước 1: đọc token / khóa thiết bị đã lưu
    await session.load();
    if (session.deviceKey != null) {
      if (mounted) Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const ElderHome()));
      return;
    }
    if (session.token == null) {
      openPairScreen();
      return;
    }

    // Bước 2: hỏi backend token còn dùng được không, đồng thời lấy vai trò
    try {
      final me = await callApi('GET', '/me');
      session.me = me;
      if (mounted) openHome(context, me);
    } on ApiError catch (e) {
      if (e.code == 'NETWORK') {
        setState(() => error = e.message);
      } else {
        // AUTH_TOKEN_INVALID, AUTH_LOCKED...: bỏ token, về màn đầu
        await session.clear();
        openPairScreen();
      }
    }
  }

  void openPairScreen() {
    if (!mounted) return;
    Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const PairScreen()));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Center(
        child: error == null
            ? const CircularProgressIndicator()
            : Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(error!),
                  TextButton(onPressed: start, child: const Text('Thử lại')),
                ],
              ),
      ),
    );
  }
}
