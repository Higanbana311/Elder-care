import 'package:eldercare/shared/theme.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('formatDate hiện ngày theo giờ trên máy, giống CMS', () {
    const utc = '2027-01-03T20:00:00.000Z';
    final d = DateTime.parse(utc).toLocal();
    String two(int n) => n.toString().padLeft(2, '0');
    expect(formatDate(utc), '${two(d.day)}/${two(d.month)}/${d.year}');
  });

  test('formatDate giữ nguyên ngày trơn và chuỗi giờ máy', () {
    expect(formatDate('2026-12-07'), '07/12/2026');
    expect(formatDate(DateTime(2026, 12, 7, 23, 59).toIso8601String()), '07/12/2026');
  });

  test('formatDate trả chuỗi rỗng khi không có hoặc sai ngày', () {
    expect(formatDate(null), '');
    expect(formatDate('abc'), '');
  });
}
