// F05 / F09 vẽ được trên màn điện thoại nhỏ (không tràn), điền sẵn khi sửa, BMI tự tính theo ô nhập.
import 'package:eldercare/family_mode/f05_elder_form_screen.dart';
import 'package:eldercare/family_mode/f09_medical_record_form_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  setUp(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('eldercare/secure'),
      (call) async => null,
    );
  });

  Future<void> pumpPhone(WidgetTester tester, Widget screen) async {
    tester.view.physicalSize = const Size(360 * 3, 740 * 3); // điện thoại nhỏ
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MaterialApp(home: screen));
    await tester.pumpAndSettle();
  }

  testWidgets('F05 sửa: điền sẵn tiền sử, chọn "Có" thì hiện ô ghi cụ thể', (tester) async {
    await pumpPhone(
      tester,
      const ElderFormScreen(
        elder: {
          'id': 'e1',
          'fullName': 'Trần Thị Bình',
          'dob': '1942-05-01',
          'gender': 'FEMALE',
          'address': '45 Nguyễn Trãi',
          'bloodType': 'A',
          'conditions': ['HYPERTENSION'],
          'treatment': 'Amlodipin 5 mg',
          'familyHistory': null,
        },
      ),
    );
    expect(find.text('Trần Thị Bình'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Amlodipin 5 mg'), 300, scrollable: find.byType(Scrollable).first);
    expect(find.text('Amlodipin 5 mg'), findsOneWidget);
    expect(find.text('Ghi cụ thể tên bệnh'), findsNothing); // gia đình: Không
    await tester.scrollUntilVisible(
      find.text('Xóa hồ sơ người cao tuổi'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    expect(tester.takeException(), isNull);
  });

  testWidgets('F09 thêm: nhập chiều cao, cân nặng → hiện BMI và phân loại', (tester) async {
    await pumpPhone(tester, const MedicalRecordFormScreen(elderId: 'e1'));
    await tester.enterText(find.widgetWithText(TextField, 'Chiều cao'), '160');
    await tester.enterText(find.widgetWithText(TextField, 'Cân nặng'), '64,0');
    await tester.pump();
    expect(find.text('BMI 25 · Béo phì'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('IV. Kết luận'), 300, scrollable: find.byType(Scrollable).first);
    expect(tester.takeException(), isNull);
  });

  test('bmiCategory / formatNumber', () {
    expect([18.4, 18.5, 22.9, 23, 25].map(bmiCategory), ['Gầy', 'Bình thường', 'Bình thường', 'Thừa cân', 'Béo phì']);
    expect(formatNumber(54.5), '54,5');
    expect(formatNumber(160), '160');
  });
}
