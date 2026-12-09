// F02 kiểm khi rời ô: phải cùng kết quả với backend (utils/validators.js — V-NAME, V-PHONE, V-PASS).
import 'package:eldercare/shared/f02_register_screen.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('V-NAME: chữ có dấu + khoảng trắng, 2–100 ký tự', () {
    expect(checkName('Nguyễn Thị Lan'), isNull);
    expect(checkName(' An '), isNull); // bỏ khoảng trắng 2 đầu
    expect(checkName('A'), isNotNull);
    expect(checkName('Lan 2'), isNotNull);
    expect(checkName('Lan@'), isNotNull);
  });

  test('V-PHONE: 10 số đầu 03/05/07/08/09, bỏ khoảng trắng, +84 → 0', () {
    expect(checkPhone('0912345678'), isNull);
    expect(checkPhone('091 234 5678'), isNull);
    expect(checkPhone('+84912345678'), isNull);
    expect(checkPhone('0212345678'), isNotNull);
    expect(checkPhone('091234567'), isNotNull);
  });

  test('V-PASS: 8–32 ký tự, có chữ và số', () {
    expect(checkPassword('Matkhau123'), isNull);
    expect(checkPassword('abcdefgh'), isNotNull);
    expect(checkPassword('12345678'), isNotNull);
    expect(checkPassword('a1'), isNotNull);
    expect(checkPassword('a1' * 17), isNotNull); // 34 ký tự
  });
}
