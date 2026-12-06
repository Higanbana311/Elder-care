// SCR-E01 — Gắn máy (FR-12, FR-02). Màn mở đầu khi máy chưa gắn và chưa đăng nhập.
// TODO(FR-12): khung camera quét QR + POST /device/pair (#42). Hiện chỉ có nút "Đăng nhập".
import 'package:flutter/material.dart';

import '../shared/f01_login_screen.dart';
import '../shared/theme.dart';

class PairScreen extends StatelessWidget {
  const PairScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              const SizedBox(height: 32),
              const Text(
                'Quét mã QR trên điện thoại người thân',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
              ),
              const Expanded(
                child: Center(child: Icon(Icons.qr_code_scanner, size: 160, color: textMuted)),
              ),
              const Text(
                'Người thân mở ứng dụng ElderCare → Người cao tuổi → Gắn máy',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 18),
              ),
              const SizedBox(height: 24),
              TextButton(
                onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const LoginScreen())),
                child: const Text('Đăng nhập'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
