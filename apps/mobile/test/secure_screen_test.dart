// SecureScreen: bật FLAG_SECURE khi màn nhạy cảm đầu tiên mở, chỉ tắt khi màn cuối cùng đóng (F08 → F09 → quay lại F08).
import 'package:eldercare/shared/secure_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

class _Sensitive extends StatefulWidget {
  const _Sensitive(this.label);
  final String label;

  @override
  State<_Sensitive> createState() => _SensitiveState();
}

class _SensitiveState extends State<_Sensitive> with SecureScreen {
  @override
  Widget build(BuildContext context) => Text(widget.label);
}

void main() {
  testWidgets('mở chồng 2 màn: chỉ gửi bật 1 lần, tắt khi đóng màn cuối', (tester) async {
    final calls = <Object?>[];
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('eldercare/secure'), (call) async => calls.add(call.arguments));

    final nav = GlobalKey<NavigatorState>();
    await tester.pumpWidget(MaterialApp(navigatorKey: nav, home: const Text('home')));
    nav.currentState!.push(MaterialPageRoute(builder: (_) => const _Sensitive('F08')));
    await tester.pumpAndSettle();
    nav.currentState!.push(MaterialPageRoute(builder: (_) => const _Sensitive('F09')));
    await tester.pumpAndSettle();
    expect(calls, [true]);

    nav.currentState!.pop(); // về F08: vẫn chặn
    await tester.pumpAndSettle();
    expect(calls, [true]);

    nav.currentState!.pop(); // về màn thường
    await tester.pumpAndSettle();
    expect(calls, [true, false]);
  });
}
