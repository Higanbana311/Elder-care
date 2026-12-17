# ElderCare — app Android (Flutter)

1 app, 3 chế độ (FSD §3.1): `lib/elder_mode/` (E01–E04, `sos.dart`, `band_service.dart` nối vòng tay BLE) · `lib/family_mode/`
(F04–F19) · `lib/responder_mode/` (R01–R04, R03b) · `lib/shared/` (F01–F03, F20, gọi API, push). Mã ứng dụng `vn.eldercare.eldercare`. Tên file mở đầu bằng mã màn hình FSD, vd `f01_login_screen.dart`.
Mọi lời gọi API đi qua `lib/shared/api_client.dart` → `callApi()`.

```bash
flutter pub get
flutter run                                                    # emulator: backend ở http://10.0.2.2:3000
flutter run --dart-define=API_URL=http://<IP máy tính>:3000/api/v1   # điện thoại thật cùng mạng
flutter run --dart-define-from-file=firebase.json              # bật push FCM (FR-55)
flutter test                                                   # test trong test/
```

**Push FCM:** cần tệp `firebase.json` (không commit) cạnh `pubspec.yaml`, gồm `FIREBASE_API_KEY`, `FIREBASE_APP_ID`,
`FIREBASE_SENDER_ID`, `FIREBASE_PROJECT_ID` — lấy từ `google-services.json` của app Android `vn.eldercare.eldercare` trong
Firebase project `eldercare-9f94c` (xin chủ project). Không có tệp này app vẫn chạy, chỉ không nhận push.

Luồng đăng ký / đăng nhập: xem `docs/LUONG-DANG-KY-DANG-NHAP.md`.
