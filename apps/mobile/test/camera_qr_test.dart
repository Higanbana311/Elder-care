// Đọc mã QR dưới đáy camera Imou (F11): lấy số serial và mã thiết bị (Safety Code)
import 'package:eldercare/family_mode/f11_camera_form_screen.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('tem Imou có SN và SC', () {
    expect(parseCameraQr('SN:B5EC4CJPBV71C56,DT:IPC-TA32CP-L,SC:L2ABCDEF'), ('B5EC4CJPBV71C56', 'L2ABCDEF'));
    expect(parseCameraQr('{SN:b5ec4cjpbv71c56,DT:IPC-TA32CP-L,SC:L2ABCDEF,NC:4}'), ('B5EC4CJPBV71C56', 'L2ABCDEF'));
    expect(parseCameraQr('SN=B5EC4CJPBV71C56\nSC=XY12'), ('B5EC4CJPBV71C56', 'XY12'));
  });

  test('chỉ có SN, hoặc chỉ là chuỗi serial', () {
    expect(parseCameraQr('SN:B5EC4CJPBV71C56,DT:IPC-TA32CP-L'), ('B5EC4CJPBV71C56', null));
    expect(parseCameraQr(' b5ec 4cjp bv71c56 '), ('B5EC4CJPBV71C56', null));
  });

  test('không đọc được (link, chữ lạ) → null', () {
    expect(parseCameraQr('https://www.imoulife.com/download'), (null, null));
    expect(parseCameraQr('abc'), (null, null));
  });
}
