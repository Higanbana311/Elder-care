# Secure Coding Checklist — React Native (Mytel Mobile)

Checklist secure coding cho **React Native**, chắt từ chuẩn **TC.CNVTQĐ.CNTT.19** (bản đã ký là bản chính thức; file này là checklist làm việc).

> Cách đọc: mỗi nhóm bám một chương/điều khoản của chuẩn. Cột **Mã chuẩn** trỏ về điều khoản gốc trong `TC.CNVTQĐ.CNTT.19` (ứng dụng di động). Thuật ngữ kỹ thuật (English) giữ nguyên. Dữ liệu cá nhân/PII tuân thủ **PDPL**.

---

## 1. Quản lý xác thực (Authentication)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Phương thức xác thực, mức độ xác thực và quản lý phiên tuân thủ chuẩn xác thực & quản lý mật khẩu (TC.CNVTQĐ.CNTT.26) | Authentication method, assurance level and session management must follow the login/password standard (TC.CNVTQĐ.CNTT.26) | Dùng OAuth2/OIDC qua `react-native-app-auth`; access/refresh token do server cấp; hỗ trợ MFA/biometric (`react-native-biometrics` hoặc Keychain `accessControl`); **không** tự chế cơ chế auth riêng | TC.CNVTQĐ.CNTT.19 §1a |
| 2 | Chính sách mật khẩu mạnh cho tài khoản người dùng thực thi ở backend (Quy chế 4631/QĐ-CNVTQĐ) | Strong password policy enforced on the backend (Regulation 4631/QĐ-CNVTQĐ) | Client chỉ validate sơ bộ (độ dài/độ phức tạp) trên form để phản hồi nhanh; **không nới lỏng**, enforcement thật ở backend; **không lưu mật khẩu** trên thiết bị | TC.CNVTQĐ.CNTT.19 §1b |

## 2. Bảo mật thông tin liên lạc app↔server (Communication security)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Mã hóa toàn bộ dữ liệu app↔server; bắt buộc HTTPS, tối thiểu TLS 1.2+ | Encrypt all app↔server traffic; enforce HTTPS, TLS 1.2+ minimum | Mọi request qua `https://` (fetch/axios); iOS bật ATS (`NSAllowsArbitraryLoads=false`); Android `network_security_config` đặt `cleartextTrafficPermitted=false`; không tắt TLS verify | TC.CNVTQĐ.CNTT.19 §2a |
| 2 | Áp dụng certificate pinning chống MITM; kiểm tra Trusted Root CA, hạn cert và CN khớp domain | Apply certificate pinning against MITM; validate Trusted Root CA, expiry and CN matching domain | Dùng `react-native-ssl-pinning` (hoặc TrustKit iOS / OkHttp `CertificatePinner` Android); pin theo **SPKI hash**; kiểm tra chain/expiry/SAN-CN; chuẩn bị backup pin để xoay | TC.CNVTQĐ.CNTT.19 §2b |
| 3 | Server cấp token (ký bằng giải thuật đủ an toàn) để nhận diện phiên giao tiếp | Server issues a securely-signed token to identify the session | Nhận JWT ký `RS256`/`ES256` từ server; lưu token trong **Keychain/Keystore** qua `react-native-keychain`; gắn `Authorization: Bearer`; **không** để token trong URL/log | TC.CNVTQĐ.CNTT.19 §2c |
| 4 | Phiên phải kết thúc khi hết thời gian, token hết hạn, hoặc user đăng xuất | Session must end on timeout, token expiry, or user logout | Đặt idle/absolute timeout; refresh khi token còn hạn; **xóa token khỏi Keychain khi logout**; bắt lỗi `401` → điều hướng đăng nhập lại | TC.CNVTQĐ.CNTT.19 §2d |

## 3. Nhật ký hệ thống (Logging)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Ghi log trên app tuân thủ Điều 5 quy định log CNTT (4137/QĐ-CNVTQĐ-CNTT); vô hiệu log nhạy cảm ở release | App logging follows Article 5 of the IT logging regulation (4137/QĐ-CNVTQĐ-CNTT); disable sensitive logs in release | Dùng logger có cấp độ, gate bằng `__DEV__`; ở **release** loại `console.*` bằng `babel-plugin-transform-remove-console`; **không log** token/mật khẩu/PII (PDPL); nếu gửi log remote thì mã hóa kênh, đồng bộ event-id với backend | TC.CNVTQĐ.CNTT.19 §3a |

## 4. An toàn ứng dụng & mã nguồn (App & source code security)

### 4.1 Chống tấn công phía client (Client-side attack protection)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Ngăn SQL Injection | Prevent SQL Injection | Truy vấn SQLite (`react-native-quick-sqlite`/WatermelonDB) bằng **parameterized query** (`?`), không nối chuỗi; ưu tiên ORM/query builder | TC.CNVTQĐ.CNTT.19 §4.1a |
| 2 | Ngăn XSS (đặc biệt trong WebView) | Prevent XSS (especially in WebView) | Hạn chế `react-native-webview`; khi cần đặt `javaScriptEnabled=false` nếu không dùng JS, siết `originWhitelist`, **không** `injectedJavaScript` từ input người dùng, sanitize dữ liệu render | TC.CNVTQĐ.CNTT.19 §4.1b |
| 3 | Ngăn Tapjacking (overlay lừa chạm) | Prevent Tapjacking (overlay hijack) | Android: đặt `android:filterTouchesWhenObscured="true"` trên view nhạy cảm; kiểm `FLAG_WINDOW_IS_OBSCURED`; ẩn nội dung khi phát hiện overlay | TC.CNVTQĐ.CNTT.19 §4.1c |
| 4 | Ngăn Path Traversal | Prevent Path Traversal | Validate & normalize tên file khi dùng `react-native-fs`; chặn `../`; whitelist thư mục; không nhận đường dẫn tùy ý từ deep link/input | TC.CNVTQĐ.CNTT.19 §4.1d |
| 5 | Ngăn Buffer Overflow | Prevent Buffer Overflow | JS/Hermes an toàn bộ nhớ; rủi ro nằm ở **native modules** (C/C++)/JSI: bật bounds-checking, cập nhật thư viện native, tránh unsafe native code | TC.CNVTQĐ.CNTT.19 §4.1e |

### 4.2 An toàn khi dùng framework/thư viện bên thứ 3 (3rd-party libraries)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Loại code thừa, thành phần và thư viện không cần thiết | Remove dead code and unnecessary components/libraries | `depcheck` để gỡ package thừa; loại dev-only lib khỏi production; bật tree-shaking + Hermes; gỡ demo/example code | TC.CNVTQĐ.CNTT.19 §4.2a |
| 2 | Dùng phiên bản mới nhất và cập nhật bản vá trước khi dùng | Use latest versions and apply patches before use | `npm audit`/Snyk/OWASP dependency-check (**SCA**); bật Dependabot; kiểm CVE trước khi thêm package; pin lockfile | TC.CNVTQĐ.CNTT.19 §4.2b |
| 3 | Tắt chế độ development của framework trước khi triển khai thực tế | Turn off framework development mode before production | Build **release** (không Metro/dev server); tắt Flipper/Reactotron ở release; disable dev menu; `__DEV__=false` | TC.CNVTQĐ.CNTT.19 §4.2c |

### 4.3 Bảo mật các thành phần ứng dụng (Component security)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Phân quyền truy cập an toàn cho các thành phần (Activity, Broadcast Receiver, Service, Content Provider trên Android) | Secure access control for components (Activity, Broadcast Receiver, Service, Content Provider on Android) | Đặt `android:exported=false` mặc định, chỉ export khi cần và kèm `permission`/signature-level; iOS hạn chế custom URL scheme, ưu tiên **Universal Links** + validate | TC.CNVTQĐ.CNTT.19 §4.3a |
| 2 | Chỉ ứng dụng được cấp quyền hợp lệ (theo thiết kế) mới truy cập/thực thi thành phần | Only authorized apps (by design) may access/invoke components | Định nghĩa custom permission `signature`; validate caller/intent; kiểm soát deep link; **không** export ContentProvider chứa dữ liệu nhạy cảm | TC.CNVTQĐ.CNTT.19 §4.3b |

### 4.4 Bảo vệ mã nguồn / obfuscation (Source code protection)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Không hardcode thông tin quan trọng (keys, username/password…) | Do not hardcode secrets (keys, username/password…) | **Không** đặt secret/API key trong bundle JS (bundle đọc được); dùng backend proxy/remote config; secret runtime qua Keystore; `react-native-config` chỉ cho non-secret; quét `gitleaks`/`trufflehog` | TC.CNVTQĐ.CNTT.19 §4.4a |
| 2 | Tắt debugger và xóa thông tin thừa trong code trước khi xuất bản | Disable debugger and strip leftover info before publishing | Release: `__DEV__=false`, gỡ `console.*`, tắt remote debugging, không public source map; Android `android:debuggable=false` | TC.CNVTQĐ.CNTT.19 §4.4b |
| 3 | Làm nhiễu mã nguồn (obfuscation) và biên dịch an toàn trước release; công cụ thương mại cho app quan trọng/ATTT cấp 3+ | Obfuscate and compile securely before release; commercial tools for critical apps / security level 3+ | Bật **Hermes** (bytecode khó đọc) + ProGuard/R8 minify+obfuscate cho phần native Android; strip symbols iOS; app từ **Rất quan trọng / ATTT cấp 3+** dùng công cụ thương mại (vd DexGuard/iXGuard) | TC.CNVTQĐ.CNTT.19 §4.4c |
| 4 | Phát hiện root/jailbreak/emulator: không cho cài hoặc dừng app | Detect root/jailbreak/emulator: block install or stop the app | `jail-monkey`/`freeRASP`/`react-native-device-info`: phát hiện root/jailbreak/giả lập → chặn cài hoặc dừng app; kết hợp Play Integrity (Android)/DeviceCheck (iOS) | TC.CNVTQĐ.CNTT.19 §4.4d |

### 4.5 Đánh giá ATTT (Security assessment)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Đánh giá ATTT tổng thể (blackbox + whitebox) cho backend và mobile trước khi đưa vào sử dụng | Full security assessment (blackbox + whitebox) for backend and mobile before go-live | Pentest trước release theo **OWASP MASVS/MASTG**; quét `.ipa`/`.apk` bằng MobSF; dùng đơn vị được cấp phép (khuyến khích Viettel Cyber Security) | TC.CNVTQĐ.CNTT.19 §4.5a |
| 2 | Định kỳ đánh giá ATTT tối thiểu 1 lần/năm với app Rất quan trọng / ATTT cấp 3+ | Periodic assessment at least yearly for critical apps / security level 3+ | Lập lịch pentest ≥ **1 lần/năm**; retest sau khi vá; lưu vết báo cáo theo phiên bản release | TC.CNVTQĐ.CNTT.19 §4.5b |
| 3 | Bộ phận ATTT đánh giá phần thay đổi ở mỗi lần nâng cấp trước khi phát hành | Security team assesses changed parts on every upgrade before release | Tích hợp SAST/DAST + SCA trong CI; đánh giá diff mỗi lần nâng cấp; cổng release chặn nếu còn High/Critical | TC.CNVTQĐ.CNTT.19 §4.5c |

## 5. Bảo đảm an toàn dữ liệu (Data security)

| # | Yêu cầu (VI) | Requirement (EN) | Cách hiện thực trong React Native | Mã chuẩn |
|---|--------------|------------------|-----------------------------------|----------|
| 1 | Khuyến nghị không dùng tính năng ghi nhớ mật khẩu | Recommend not using the "remember password" feature | Không lưu mật khẩu; thay bằng token + biometric unlock; nếu buộc "remember" thì chỉ giữ refresh token trong Keychain, không lưu plaintext password | TC.CNVTQĐ.CNTT.19 §5a |
| 2 | Mã hóa và phân quyền truy cập cho **tất cả** dữ liệu app lưu trên thiết bị | Encrypt and access-control **all** app data stored on device | Bí mật → **Keychain/Keystore** (`react-native-keychain`); DB nhạy cảm → **SQLCipher**/MMKV encrypted; **KHÔNG dùng AsyncStorage** cho dữ liệu nhạy cảm (không mã hóa); tắt backup (`android:allowBackup=false`); che màn hình nền (`FLAG_SECURE`) (PDPL) | TC.CNVTQĐ.CNTT.19 §5b |

---

## ✅ Checklist tự rà (dev, trước khi handover — B4)

- [ ] **Token & bí mật** lưu ở **Keychain/Keystore** (`react-native-keychain`); **không** dùng AsyncStorage cho dữ liệu nhạy cảm. — §2c, §5b
- [ ] **Không hardcode** secret/API key trong bundle JS; đã quét `gitleaks`/`trufflehog`, sạch. — §4.4a
- [ ] Mọi call qua **HTTPS TLS 1.2+**; ATS/iOS + `network_security_config`/Android chặn cleartext. — §2a
- [ ] **Certificate pinning** bật (SPKI hash), có backup pin; đã kiểm Root CA/expiry/CN-SAN. — §2b
- [ ] Phiên tự kết thúc khi **timeout / token hết hạn / logout**; xử lý `401`; xóa token khi logout. — §2d
- [ ] **Release** đã gỡ `console.*` (babel plugin), tắt `__DEV__`/remote debug, `debuggable=false`, không public source map. — §3a, §4.4b
- [ ] Bật **Hermes** + ProGuard/R8 (native); app quan trọng/ATTT cấp 3+ đã dùng obfuscation thương mại. — §4.4c
- [ ] **Root/jailbreak/emulator detection** hoạt động: chặn cài hoặc dừng app. — §4.4d
- [ ] SQLite dùng **parameterized query**; WebView siết `originWhitelist`, không inject JS từ input. — §4.1a, §4.1b
- [ ] Android components `exported=false` (trừ khi cần + có permission); deep link/URL scheme đã validate. — §4.3a, §4.3b
- [ ] `npm audit`/SCA sạch High/Critical; thư viện ở bản mới nhất/đã vá; gỡ package thừa; tắt dev tooling. — §4.2a, §4.2b, §4.2c
- [ ] Đã đặt lịch/pentest **MASVS/MASTG** (MobSF) và đánh giá diff cho phần thay đổi trước release. — §4.5a, §4.5c
