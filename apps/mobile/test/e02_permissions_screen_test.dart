// E02: "Xong" chỉ bật khi Vị trí + Thông báo đã được cho phép; Bluetooth / Chạy nền không bắt buộc.
import 'package:eldercare/elder_mode/e02_permissions_screen.dart';
import 'package:eldercare/shared/theme.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:permission_handler/permission_handler.dart';

const _channel = MethodChannel('flutter.baseflow.com/permissions/methods');

// Giả kênh của permission_handler: quyền trong [granted] trả 1 (granted), còn lại 0 (denied)
void fakePermissions(Set<Permission> granted) {
  TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(_channel, (call) async {
    if (call.method == 'checkPermissionStatus') {
      return granted.any((p) => p.value == call.arguments) ? 1 : 0;
    }
    if (call.method == 'requestPermissions') {
      return {for (final v in call.arguments as List) v: 0}; // người dùng từ chối
    }
    return null;
  });
}

Future<bool> finishEnabled(WidgetTester tester) async {
  final button = tester.widget<FilledButton>(find.widgetWithText(FilledButton, 'Xong'));
  return button.onPressed != null;
}

void main() {
  testWidgets('chưa có quyền nào: hiện 4 nút Cho phép, Xong tắt', (tester) async {
    fakePermissions({});
    await tester.pumpWidget(MaterialApp(theme: appTheme, home: const PermissionsScreen()));
    await tester.pumpAndSettle();
    expect(find.text('Cho phép'), findsNWidgets(4));
    expect(await finishEnabled(tester), isFalse);
  });

  testWidgets('có Vị trí + Thông báo: Xong bật dù thiếu Bluetooth / Chạy nền', (tester) async {
    fakePermissions({Permission.locationWhenInUse, Permission.notification});
    await tester.pumpWidget(MaterialApp(theme: appTheme, home: const PermissionsScreen()));
    await tester.pumpAndSettle();
    expect(find.text('Cho phép'), findsNWidgets(2));
    expect(await finishEnabled(tester), isTrue);
    expect(await missingRequiredPermissions(), isFalse);
  });

  testWidgets('xin mà bị từ chối: nút đổi thành Mở cài đặt', (tester) async {
    fakePermissions({});
    await tester.pumpWidget(MaterialApp(theme: appTheme, home: const PermissionsScreen()));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Cho phép').first);
    await tester.pumpAndSettle();
    expect(find.text('Mở cài đặt'), findsOneWidget);
    expect(find.text('Cho phép'), findsNWidgets(3));
  });
}
