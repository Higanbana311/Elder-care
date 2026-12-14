import 'package:eldercare/shared/theme.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('healthLine ghép nhóm máu, danh sách bệnh và bệnh khác', () {
    expect(
      healthLine({
        'bloodType': 'O',
        'conditions': ['HYPERTENSION', 'DIABETES'],
      }),
      'Nhóm máu O · Tăng huyết áp, Đái tháo đường',
    );
    expect(
      healthLine({
        'bloodType': null,
        'conditions': ['STROKE'],
        'otherCondition': 'Gút',
      }),
      'Tai biến mạch máu não, liệt, Gút',
    );
    expect(healthLine({'bloodType': null, 'conditions': []}), '');
    expect(healthLine({}), ''); // bản backend cũ chưa có các trường
  });

  test('mỗi bệnh nằm đúng 1 nhóm ở F05', () {
    final grouped = conditionGroups.values.expand((codes) => codes).toList();
    expect(grouped.toSet(), conditionLabels.keys.toSet());
    expect(grouped.length, conditionLabels.length);
  });
}
