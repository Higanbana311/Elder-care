import 'package:eldercare/shared/theme.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('healthLine ghép nhóm máu và danh sách bệnh', () {
    expect(healthLine({'bloodType': 'O', 'conditions': ['HYPERTENSION', 'DIABETES']}), 'Nhóm máu O · Tăng huyết áp, Đái tháo đường');
    expect(healthLine({'bloodType': null, 'conditions': ['STROKE']}), 'Tai biến, liệt');
    expect(healthLine({'bloodType': null, 'conditions': []}), '');
    expect(healthLine({}), ''); // bản backend cũ chưa có 2 trường
  });
}
