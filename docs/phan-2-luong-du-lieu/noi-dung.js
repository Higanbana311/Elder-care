// Nội dung trang "Luồng dữ liệu Phần 2". Sửa ở đây rồi chạy:  node docs/phan-2-luong-du-lieu/build.js
// Mỗi bước: st = trạm, dir = di (đang đi tới kho) | ve (kết quả về) | loi (đường lỗi),
//           file + find = đoạn chữ có ở ĐÚNG 1 dòng trong file (build.js tự tìm số dòng, sai là báo lỗi),
//           title, say (chuyện gì xảy ra), data (dữ liệu đang được mang đi), db (thay đổi trong kho, nếu có).
// Trạm: band = vòng tay · app = app điện thoại / CMS · api = backend cửa vào · svc = backend xử lý · db = kho lưu trữ

const F04 = 'apps/mobile/lib/family_mode/f04_family_home.dart';
const F05 = 'apps/mobile/lib/family_mode/f05_elder_form_screen.dart';
const F06 = 'apps/mobile/lib/family_mode/f06_elder_screen.dart';
const F07 = 'apps/mobile/lib/family_mode/f07_pair_code_screen.dart';
const F08 = 'apps/mobile/lib/family_mode/f08_medical_records_screen.dart';
const F09 = 'apps/mobile/lib/family_mode/f09_medical_record_form_screen.dart';
const F10 = 'apps/mobile/lib/family_mode/f10_cameras_screen.dart';
const F11 = 'apps/mobile/lib/family_mode/f11_camera_form_screen.dart';
const F13 = 'apps/mobile/lib/family_mode/f13_wearable_screen.dart';
const F14 = 'apps/mobile/lib/family_mode/f14_heart_rate_screen.dart';
const E01 = 'apps/mobile/lib/elder_mode/e01_pair_screen.dart';
const E03 = 'apps/mobile/lib/elder_mode/e03_elder_home.dart';
const BAND = 'apps/mobile/lib/elder_mode/band_service.dart';
const SOS = 'apps/mobile/lib/elder_mode/sos.dart';
const API = 'apps/mobile/lib/shared/api_client.dart';
const SESSION = 'apps/mobile/lib/shared/session.dart';
const PUSH = 'apps/mobile/lib/shared/push.dart';
const C05 = 'cms/src/pages/monitor/C05ElderPage.jsx';
const FW = 'firmware/band/band.ino';
const APPJS = 'backend/src/app.js';
const SERVER = 'backend/src/server.js';
const R_ELD = 'backend/src/routes/elders.routes.js';
const R_DEV = 'backend/src/routes/device.routes.js';
const C_ELD = 'backend/src/controllers/elders.controller.js';
const C_DEV = 'backend/src/controllers/device.controller.js';
const C_MED = 'backend/src/controllers/medicalRecords.controller.js';
const S_AUTH = 'backend/src/services/auth.service.js';
const S_ELD = 'backend/src/services/elders.service.js';
const S_DEV = 'backend/src/services/device.service.js';
const S_MED = 'backend/src/services/medicalRecords.service.js';
const S_CAM = 'backend/src/services/cameras.service.js';
const S_WEA = 'backend/src/services/wearables.service.js';
const S_HR = 'backend/src/services/heartRate.service.js';
const S_NOTI = 'backend/src/services/notifications.service.js';
const S_INC = 'backend/src/services/incidents.service.js';
const ACCESS = 'backend/src/utils/access.js';
const CRYPTO = 'backend/src/utils/crypto.js';
const MEDIA = 'backend/src/utils/media.js';
const JOB = 'backend/src/jobs/deviceMonitor.js';
const M_ELD = 'backend/src/models/Elder.model.js';
const M_HR = 'backend/src/models/HeartRateReading.model.js';

// Đoạn đường chung của mọi lời gọi API từ app người thân (dùng lại để khỏi lặp)
const viaApiClient = (data) => ({
  st: 'app', dir: 'di', file: API, find: "headers['Authorization'] = 'Bearer ${session.token}';",
  title: 'callApi gắn "thẻ ra vào" rồi gửi qua mạng',
  say: 'Mọi màn hình đều gọi chung hàm <code>callApi()</code>. Hàm này gắn token đăng nhập của người thân vào header <code>Authorization</code>, rồi thư viện Dio gửi yêu cầu HTTP tới backend. Dữ liệu đi dưới dạng JSON.',
  data,
});
const checkLogin = {
  st: 'svc', dir: 'di', file: S_AUTH, find: "if (!user || user.tokenVersion !== payload.tv) throw new AppError('AUTH_TOKEN_INVALID');",
  title: 'checkLogin: ai đang gọi?',
  say: 'Controller luôn gọi <code>authService.checkLogin(req)</code> ở dòng đầu. Hàm đọc token, tìm người dùng trong collection <code>users</code>. Token sai, hết hạn hoặc đã đăng xuất thì trả lỗi <code>AUTH_TOKEN_INVALID</code>, app tự về màn đăng nhập.',
  db: 'Đọc users (tìm theo id trong token)',
};
const viaDeviceKey = (data) => ({
  st: 'app', dir: 'di', file: API, find: "headers['X-Device-Key'] = session.deviceKey!;",
  title: 'Máy người già gửi kèm khóa thiết bị',
  say: 'Máy người già không có tài khoản. Nó chứng minh "tôi là máy đã gắn" bằng khóa thiết bị lưu trong bộ nhớ an toàn, gửi trong header <code>X-Device-Key</code>. Chỉ các đường dẫn <code>/device/*</code> mới gửi khóa này.',
  data,
});
const checkDevice = {
  st: 'svc', dir: 'di', file: S_DEV, find: "const elder = await Elder.findOne({ 'device.keyHash': sha256(key), status: 'ACTIVE' });",
  title: 'checkDevice: khóa này của máy nào?',
  say: 'Backend băm khóa vừa nhận bằng SHA-256 rồi tìm người già có <code>device.keyHash</code> trùng. Không thấy (máy đã bị gỡ, hoặc người thân đã gắn máy khác) thì trả <code>DEVICE_KEY_INVALID</code>.',
  db: 'Đọc elders theo device.keyHash',
};

const features = [
  // ======================================================================= FR-10
  {
    id: 'ho-so', fr: 'FR-10', name: 'Hồ sơ người già',
    intro: 'Người thân thêm, sửa, xóa hồ sơ người già trên app. Dữ liệu đi từ form F05 lên backend, được kiểm tra, mã hóa các ô nhạy cảm rồi lưu vào collection <code>elders</code>.',
    screens: {
      F04: { who: 'Máy người thân', title: 'Người cao tuổi', lines: ['Cần chú ý · Tất cả', 'Thẻ: tên, tuổi, gói, "Chưa gắn máy người cao tuổi"'], btns: ['Thêm'] },
      F05: { who: 'Máy người thân', title: 'Thêm người cao tuổi', lines: ['Họ và tên *', 'Ngày sinh *', 'Giới tính', 'Số CCCD / hộ chiếu', 'Nhóm máu', 'Địa chỉ nơi ở hiện tại *', 'Số điện thoại của ông (bà)', '21 bệnh (chạm để chọn) · Bệnh khác (ghi rõ)', 'Tiền sử gia đình: Không / Có', 'Ghi chú'], btns: ['Lưu hồ sơ', 'Xóa hồ sơ người cao tuổi'] },
      F06: { who: 'Máy người thân', title: 'Trang người cao tuổi', lines: ['Mọi thứ đang bình thường', 'Theo dõi: Nhịp tim · Vòng tay · Camera · Máy người cao tuổi', 'Khác: Hồ sơ y tế · Gói dịch vụ · Lịch sử sự cố'], btns: ['Sửa'] },
    },
    flows: [
      {
        name: 'Thêm hồ sơ (bấm "Lưu hồ sơ")',
        end: 'Form F05 → JSON → POST /api/v1/elders → routes → controller → elders.service kiểm tra + mã hóa → Elder.create() thêm 1 document vào <code>elders</code> → trả hồ sơ về → app mở F06.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F04', tap: 'Thêm', file: F04, find: "label: const Text('Thêm'),", title: 'F04: bấm nút "Thêm"', say: 'Ở màn danh sách người già, người thân bấm nút <b>Thêm</b> ở góc dưới. App mở form F05 trống.' },
          { st: 'app', dir: 'di', scr: 'F05', file: F05, find: "'fullName': nameController.text.trim(),", title: 'F05: gom các ô thành một gói dữ liệu', say: 'Bấm <b>Lưu hồ sơ</b> chạy hàm <code>saveElder()</code>. Hàm lấy chữ trong từng ô (controller của ô nhập) gom vào một Map tên <code>body</code>. Bệnh đã tick gửi dạng danh sách mã.',
            data: `{
  "fullName": "Nguyễn Thị Hoa",
  "dob": "1948-03-15",
  "gender": "FEMALE",
  "idNumber": "079148000123",
  "bloodType": "O",
  "address": "12 Lê Lợi, Quận 1, TP.HCM",
  "phone": "0912000009",
  "conditions": ["HYPERTENSION", "DIABETES"],
  "otherCondition": "Thoái hóa khớp gối",
  "familyHistory": "Mẹ bị tai biến",
  "treatment": "Amlodipin 5 mg, 1 viên sáng",
  "note": "Hay quên, đi lại chậm"
}` },
          { st: 'app', dir: 'di', scr: 'F05', tap: 'Lưu hồ sơ', file: F05, find: "final createdElder = await callApi('POST', '/elders', body);", title: 'F05: gọi POST /elders', say: 'Thêm mới thì gọi <code>POST /elders</code>, sửa thì gọi <code>PUT /elders/:id</code> (dòng ngay phía trên). <code>await</code> nghĩa là chờ backend trả lời, màn hình không bị đứng.' },
          viaApiClient('POST http://…/api/v1/elders\nAuthorization: Bearer eyJhbGciOi…\nContent-Type: application/json\n\n{ …gói dữ liệu ở bước trước… }'),
          { st: 'api', dir: 'di', file: APPJS, find: "app.use('/api/v1/elders', require('./routes/elders.routes'));", title: 'app.js: chia đường theo địa chỉ', say: 'Backend Express nhận yêu cầu. Địa chỉ bắt đầu bằng <code>/api/v1/elders</code> nên chuyển cho file <code>elders.routes.js</code>. Trước đó yêu cầu đã qua bộ chống spam (300 lần / phút / IP) và <code>express.json()</code> đổi chữ JSON thành object <code>req.body</code>.' },
          { st: 'api', dir: 'di', file: R_ELD, find: '// #11 Thêm NCT', title: 'elders.routes: POST / → controller.create', say: 'File route chỉ khai "địa chỉ nào → hàm nào". <code>POST /</code> (tức <code>POST /elders</code>) gọi <code>controller.create</code>. Số #11 là số API trong api-spec.' },
          { st: 'svc', dir: 'di', file: C_ELD, find: 'res.status(201).json({ data: await eldersService.create(user, req.body) });', title: 'Controller: kiểm đăng nhập rồi giao cho service', say: 'Controller rất mỏng: kiểm ai đang gọi, đưa <code>req.body</code> cho service, nhận kết quả và trả về mã 201 (đã tạo) kèm <code>{ data }</code>.' },
          checkLogin,
          { st: 'svc', dir: 'di', file: S_ELD, find: 'fullName: check.fullName(fullName),', title: 'Service: kiểm từng ô', say: 'Hàm <code>readElderInput()</code> kiểm mọi ô theo quy tắc V-xxx trong SRS: họ tên, ngày sinh, CCCD, địa chỉ ≤ 300 ký tự, số điện thoại, mã bệnh có trong danh sách 21 bệnh… Ô nào sai thì gom lại, ném lỗi <code>VALIDATION_ERROR</code> kèm danh sách ô sai.' },
          { st: 'svc', dir: 'di', file: S_ELD, find: "conditions: conditions && conditions.length ? encrypt(conditions.join(',')) : null,", title: 'Service: mã hóa dữ liệu nhạy cảm', say: 'CCCD và 4 ô tiền sử bệnh được mã hóa AES-256-GCM trước khi lưu (yêu cầu NFR-13). Danh sách bệnh nối bằng dấu phẩy rồi mã hóa thành một chuỗi. Ai mở thẳng database cũng không đọc được.',
            data: 'conditions: ["HYPERTENSION","DIABETES"]\n→ "HYPERTENSION,DIABETES"\n→ "v1:Qk3x…:9fA2…:Zm9v…"  (iv : tag : bản mã)' },
          { st: 'svc', dir: 'di', file: CRYPTO, find: "const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);", title: 'utils/crypto.js: hàm encrypt()', say: 'Mỗi lần mã hóa sinh một IV ngẫu nhiên mới, khóa lấy từ biến môi trường <code>FIELD_ENC_KEY</code> (không nằm trong code). Kết quả có dạng <code>v1:iv:tag:bản mã</code>.' },
          { st: 'db', dir: 'di', file: S_ELD, find: 'const elder = await Elder.create({ ...data, familyId: user._id });', title: 'Ghi vào MongoDB: collection elders', say: 'Mongoose thêm một document mới vào collection <code>elders</code>. <code>familyId</code> = id người thân đang đăng nhập, nhờ đó sau này chỉ người này xem được hồ sơ (QT-02).',
            db: `elders  + 1 document
{
  _id: ObjectId("6761…a1"),
  fullName: "Nguyễn Thị Hoa",
  dob: ISODate("1948-03-15"),
  gender: "FEMALE", bloodType: "O",
  address: "12 Lê Lợi, Quận 1, TP.HCM",
  phone: "0912000009",
  idNumberEnc: "v1:…",   conditions: "v1:…",
  otherCondition: "v1:…", familyHistory: "v1:…", treatment: "v1:…",
  note: "Hay quên, đi lại chậm",
  familyId: ObjectId("<id người thân>"),
  device: null,  status: "ACTIVE",
  createdAt, updatedAt
}` },
          { st: 'svc', dir: 've', file: S_ELD, find: 'return toElder(elder, null);', title: 'Service: đổi document thành dữ liệu trả về', say: 'Hàm <code>toElder()</code> giải mã lại các ô đã mã hóa, tính tuổi, gắn trạng thái máy, vòng tay, camera. Gói mới tạo chưa có nên <code>plan = null</code>.',
            data: `{ "data": {
  "id": "6761…a1", "fullName": "Nguyễn Thị Hoa", "age": 78,
  "plan": null, "devicePaired": false, "openIncident": null,
  "dob": "1948-03-15", "idNumber": "079148000123",
  "conditions": ["HYPERTENSION","DIABETES"], …,
  "device": null, "wearable": null, "cameras": []
} }` },
          { st: 'app', dir: 've', scr: 'F06', file: F05, find: "Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => ElderScreen(elderId: createdElder['id'])));", title: 'App: báo "Đã thêm" và mở F06', say: 'App nhận <code>data</code>, hiện thông báo "Đã thêm người cao tuổi", rồi mở trang F06 của người vừa tạo bằng <code>id</code> backend trả về.' },
        ],
      },
      {
        name: 'Lỗi: bỏ trống họ tên', bad: true,
        end: 'Service ném VALIDATION_ERROR → bộ xử lý lỗi ở app.js đóng gói { error: { code, message, details } } → callApi biến thành ApiError → F05 hiện chữ đỏ dưới đúng ô.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F05', tap: 'Lưu hồ sơ', file: F05, find: "final createdElder = await callApi('POST', '/elders', body);", title: 'Gửi form có họ tên rỗng', say: 'Người thân quên nhập họ tên rồi bấm <b>Lưu hồ sơ</b>. App vẫn gửi lên, việc kiểm tra chính nằm ở backend.', data: '{ "fullName": "", "dob": "1948-03-15", … }' },
          { st: 'svc', dir: 'loi', file: S_ELD, find: 'fullName: check.fullName(fullName),', title: 'Service phát hiện ô sai', say: '<code>check.fullName("")</code> trả câu lỗi. <code>throwIfInvalid</code> thấy có ô sai nên ném <code>AppError("VALIDATION_ERROR")</code> kèm danh sách ô. Không có gì được ghi vào database.' },
          { st: 'api', dir: 'loi', file: APPJS, find: 'return res.status(err.status).json({ error: { code: err.code, message: err.message, details: err.details } });', title: 'app.js: một chỗ xử lý lỗi duy nhất', say: 'Mọi lỗi nghiệp vụ đều chạy về đây và được đóng gói cùng một dạng, mã HTTP 400.',
            data: `HTTP 400
{ "error": {
  "code": "VALIDATION_ERROR",
  "message": "Dữ liệu không hợp lệ",
  "details": [{ "field": "fullName", "message": "Họ tên từ 2–100 ký tự, không chứa số hoặc ký tự đặc biệt" }]
} }` },
          { st: 'app', dir: 'loi', file: API, find: "throw ApiError(err['code'], err['message'], err['details']);", title: 'callApi đổi thành ApiError', say: 'Hàm <code>callApi</code> thấy phần <code>error</code> nên ném <code>ApiError</code> để màn hình bắt.' },
          { st: 'app', dir: 'loi', scr: 'F05', file: F05, find: 'fieldErrors = {for (final field in _fields) field: apiError.fieldError(field)};', title: 'F05 hiện chữ đỏ dưới ô Họ và tên', say: 'Màn F05 lấy câu lỗi theo tên ô (<code>fieldError("fullName")</code>) và vẽ lại; kèm thông báo "Vui lòng kiểm tra các ô báo đỏ".' },
        ],
      },
      {
        name: 'Xóa hồ sơ',
        end: 'DELETE /elders/:id → còn gói hoặc sự cố mở thì chặn → xóa mềm (status DELETED), gỡ máy, xóa camera và hồ sơ y tế, trả vòng tay về kho.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F05', tap: 'Xóa hồ sơ người cao tuổi', file: F05, find: "await callApi('DELETE', '/elders/${widget.elder!['id']}');", title: 'F05: bấm "Xóa hồ sơ người cao tuổi" → xác nhận "Xóa"', say: 'App hỏi lại "Xóa hồ sơ {tên}? Máy NCT sẽ bị gỡ, camera và hồ sơ y tế bị xóa." Bấm <b>Xóa</b> thì gửi <code>DELETE /elders/:id</code>, không có body.' },
          { st: 'api', dir: 'di', file: R_ELD, find: '// #14 Xóa NCT (xóa mềm)', title: 'Route: DELETE /:id → controller.remove', say: 'Route khai đúng một dòng cho thao tác xóa.' },
          { st: 'svc', dir: 'di', file: S_ELD, find: "if (hasOpenIncident || (await billingService.hasPaidTime(elder._id))) throw new AppError('ELDER_HAS_ACTIVE_SUBSCRIPTION');", title: 'Service: còn gói hoặc sự cố thì không cho xóa', say: 'Quy tắc QT-12: người già còn gói đã trả tiền hoặc đang có sự cố mở thì báo <code>ELDER_HAS_ACTIVE_SUBSCRIPTION</code>.' },
          { st: 'db', dir: 'di', file: S_ELD, find: "elder.status = 'DELETED';", title: 'Xóa mềm: chỉ đổi trạng thái', say: 'Document không bị xóa khỏi database mà đổi <code>status</code> thành <code>DELETED</code> và ghi <code>deletedAt</code>, để còn tra lịch sử sự cố cũ. Mọi truy vấn khác đều lọc <code>status: "ACTIVE"</code> nên hồ sơ biến mất khỏi app.', db: 'elders: status "ACTIVE" → "DELETED", deletedAt = bây giờ, device = null' },
          { st: 'db', dir: 'di', file: S_ELD, find: 'await camerasService.removeAllOfElder(elder._id);', title: 'Dọn dữ liệu đi kèm', say: 'Xóa hết camera, hồ sơ y tế (kèm tệp trên Cloudinary) và trả vòng tay về kho (<code>IN_STOCK</code>).', db: 'cameras: xóa của người này · medical_records: xóa · wearables: ASSIGNED → IN_STOCK' },
          { st: 'app', dir: 've', scr: 'F04', file: F05, find: "showToast(context, 'Đã xóa hồ sơ', success: true);", title: 'App: "Đã xóa hồ sơ"', say: 'Backend trả mã 204 (thành công, không có nội dung). App báo đã xóa và quay về danh sách.' },
        ],
      },
    ],
  },

  // ======================================================================= FR-11
  {
    id: 'y-te', fr: 'FR-11', name: 'Hồ sơ y tế',
    intro: 'Mỗi bản ghi là một lần khám theo Giấy khám sức khỏe Mẫu số 03. Form gửi dạng multipart (chữ + tệp ảnh). Ảnh lên Cloudinary, kết quả khám mã hóa thành một chuỗi lưu trong <code>medical_records</code>.',
    screens: {
      F06: { who: 'Máy người thân', title: 'Trang người cao tuổi', lines: ['Theo dõi: Nhịp tim · Vòng tay · Camera · Máy người cao tuổi', 'Khác:'], btns: ['Hồ sơ y tế'] },
      F08: { who: 'Máy người thân', title: 'Hồ sơ y tế', lines: ['Tiền sử bệnh (Sửa)', 'Bản thân: Tăng huyết áp, Đái tháo đường', 'Các lần khám: ngày · nơi khám · Loại III · HA 150/90 · mạch 82'], btns: ['Thêm lần khám'] },
      F09: { who: 'Máy người thân', title: 'Thêm lần khám', lines: ['Chưa có ảnh (JPG, PNG hoặc PDF ≤ 5 MB)', 'Ngày khám', 'I. Khám thể lực: chiều cao, cân nặng, mạch, huyết áp', 'II. Khám lâm sàng · III. Cận lâm sàng', 'IV. Kết luận · Loại I…V'], btns: ['Chụp ảnh', 'Chọn tệp', 'Lưu kết quả khám'] },
      C05: { who: 'CMS nhân viên theo dõi', title: 'C05 · Chi tiết người cao tuổi', lines: ['Thông tin, người thân, thiết bị', 'Nhịp tim (biểu đồ)', 'Tiền sử bệnh + các lần khám'], btns: [] },
    },
    flows: [
      {
        name: 'Thêm lần khám có ảnh giấy khám',
        end: 'F09 gửi multipart → multer giữ tệp trong RAM → service kiểm + mã hóa kết quả → tệp lên Cloudinary (authenticated) → MedicalRecord.create() → trả bản ghi kèm link ảnh có chữ ký hết hạn sau 60 phút.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F06', tap: 'Hồ sơ y tế', file: F06, find: "'Hồ sơ y tế',", title: 'F06: chạm dòng "Hồ sơ y tế"', say: 'Ở trang người già, nhóm <b>Khác</b>, chạm <b>Hồ sơ y tế</b> để mở F08.' },
          { st: 'app', dir: 'di', scr: 'F08', tap: 'Thêm lần khám', file: F08, find: "label: const Text('Thêm lần khám'),", title: 'F08: bấm "Thêm lần khám"', say: 'F08 mở form F09 trống.' },
          { st: 'app', dir: 'di', scr: 'F09', tap: 'Chụp ảnh', file: F09, find: 'final photo = await ImagePicker().pickImage(source: ImageSource.camera, imageQuality: 80);', title: 'F09: chụp ảnh giấy khám', say: 'Bấm <b>Chụp ảnh</b> mở camera điện thoại (thư viện image_picker), ảnh nén chất lượng 80%. Bấm <b>Chọn tệp</b> thì chọn JPG / PNG / PDF có sẵn.' },
          { st: 'app', dir: 'di', scr: 'F09', tap: 'Lưu kết quả khám', file: F09, find: 'final form = FormData.fromMap({', title: 'F09: đóng gói multipart', say: 'Vì có tệp nên không gửi JSON mà gửi <b>multipart/form-data</b>: mỗi ô là một phần chữ, tệp là một phần nhị phân tên <code>file</code>. Ô trống gửi chuỗi rỗng.',
            data: `multipart/form-data
recordDate = 2026-11-20
place      = BV Nhân dân 115
height     = 155        weight = 56,5
pulse      = 82         bpSys  = 150   bpDia = 90
glucose    = 8,2 mmol/L
conclusion = Tăng huyết áp, đái tháo đường type 2
healthClass= III
file       = (giaykham.jpg, image/jpeg, 1.2 MB)` },
          { st: 'app', dir: 'di', file: F09, find: "await callApi('POST', '/elders/${widget.elderId}/medical-records', form);", title: 'F09: gọi POST /elders/:id/medical-records', say: 'Sửa một lần khám thì gọi <code>PUT /medical-records/:id</code> ở dòng trên, có thêm <code>removeFile=true</code> nếu bỏ ảnh cũ.' },
          { st: 'api', dir: 'di', file: R_ELD, find: "uploadOne('file'),", title: 'Route: chạy multer trước controller', say: 'Route này chèn <code>uploadOne("file")</code> trước controller: middleware multer đọc phần tệp, đặt vào <code>req.file</code>, các ô chữ vào <code>req.body</code>.' },
          { st: 'api', dir: 'di', file: MEDIA, find: 'const uploadOne = (field) =>', title: 'utils/media.js: multer giữ tệp trong RAM', say: 'Tệp không ghi xuống ổ đĩa máy chủ, chỉ nằm trong bộ nhớ. Quá 5 MB thì multer tự báo lỗi ô <code>file</code>.' },
          { st: 'svc', dir: 'di', file: C_MED, find: 'res.status(201).json({ data: await medicalRecordsService.create(user, req.params.id, req.body, req.file) });', title: 'Controller: đưa body + file cho service', say: '<code>req.params.id</code> là id người già lấy từ địa chỉ.' },
          { st: 'svc', dir: 'di', file: ACCESS, find: "if (user.role === 'FAMILY' && elder.familyId.toString() === me) return elder;", title: 'canAccessElder: đúng người già của mình chưa?', say: 'Mọi API có <code>:id</code> người già đều qua hàm này. Người thân chỉ được đụng vào người già có <code>familyId</code> là mình, sai thì <code>FORBIDDEN</code>.', db: 'Đọc elders theo _id' },
          { st: 'svc', dir: 'di', file: S_MED, find: "const n = Number(String(raw).replace(',', '.')); // người Việt hay gõ 52,5", title: 'Service: đọc số, nhận cả dấu phẩy', say: 'Multipart nên mọi ô đều là chữ. Service đổi "56,5" thành số 56.5 và kiểm khoảng hợp lệ (cân nặng 20–250 kg, huyết áp tâm thu 50–300…).' },
          { st: 'svc', dir: 'di', file: S_MED, find: 'if (!hasResult && !hasFile) errors.exam =', title: 'Phải có ít nhất 1 kết quả hoặc ảnh', say: 'Không nhập ô nào và không có ảnh thì báo lỗi ô <code>exam</code>: "Nhập ít nhất một kết quả khám hoặc đính kèm ảnh giấy khám".' },
          { st: 'svc', dir: 'di', file: S_MED, find: 'exam: encrypt(JSON.stringify(exam)),', title: 'Gom kết quả thành JSON rồi mã hóa', say: 'Mọi kết quả khám gom vào một object, đổi thành chữ JSON rồi mã hóa AES thành một chuỗi duy nhất.', data: '{ place, height:155, weight:56.5, pulse:82, bpSys:150, bpDia:90, glucose, conclusion, healthClass:"III" }\n→ JSON → encrypt → "v1:…"' },
          { st: 'db', dir: 'di', file: S_MED, find: "const saved = await media.upload(file.buffer, { folder: 'eldercare/medical/' + elderId });", title: 'Tải ảnh lên Cloudinary trước', say: 'Ảnh được đẩy lên Cloudinary vào thư mục theo người già, chế độ <b>authenticated</b>: không ai mở được nếu không có link có chữ ký. Cloudinary trả lại mã tệp (<code>publicId</code>).', db: 'Cloudinary: + eldercare/medical/6761…a1/abc123.jpg' },
          { st: 'db', dir: 'di', file: S_MED, find: 'const record = await MedicalRecord.create({ ...data, elderId: elder._id, file: saved, createdBy: user._id });', title: 'Ghi vào collection medical_records', say: 'Một document cho một lần khám. Nếu bước này lỗi, khối <code>catch</code> ngay dưới xóa ảnh vừa tải để không có tệp mồ côi.',
            db: `medical_records  + 1 document
{
  elderId: ObjectId("6761…a1"),
  recordDate: ISODate("2026-11-20"),
  exam: "v1:…(kết quả khám đã mã hóa)…",
  file: { publicId: "eldercare/medical/6761…a1/abc123",
          resourceType: "image", format: "jpg",
          bytes: 1234567, originalName: "giaykham.jpg" },
  createdBy: ObjectId("<id người thân>"),
  createdAt, updatedAt
}` },
          { st: 'svc', dir: 've', file: S_MED, find: '? { url: media.signedUrl(r.file), format: r.file.format, bytes: r.file.bytes, originalName: r.file.originalName }', title: 'Trả về: giải mã + link ảnh có hạn', say: '<code>toRecord()</code> giải mã kết quả, tính BMI, và tạo link tải ảnh có chữ ký, hết hạn sau 60 phút (CFG-15). Link lộ ra ngoài cũng chỉ dùng được 1 giờ.', data: '{ "data": { "id": "…", "recordDate": "2026-11-20", "bpSys": 150, "bpDia": 90, "bmi": 23.5, "healthClass": "III", "file": { "url": "https://api.cloudinary.com/…?signature=…&expires_at=…" } } }' },
          { st: 'app', dir: 've', scr: 'F08', file: F09, find: "showToast(context, 'Đã lưu', success: true);", title: 'App: "Đã lưu", về F08', say: 'F08 tự tải lại danh sách: lần khám mới nhất lên đầu, huyết áp ≥ 140/90 tô đỏ.' },
        ],
      },
      {
        name: 'Nhân viên theo dõi xem trên CMS (C05)',
        end: 'CMS gọi cùng API GET /elders/:id/medical-records. canAccessElder cho nhân viên được giao (hoặc người già chưa giao) xem; nhân viên khác bị FORBIDDEN.',
        steps: [
          { st: 'app', dir: 'di', scr: 'C05', file: C05, find: 'callApi(\'GET\', `/elders/${id}/medical-records`),', title: 'C05: CMS tải hồ sơ y tế', say: 'Trang C05 trên web CMS (React) gọi 3 API cùng lúc khi mở: hồ sơ người già, hồ sơ y tế, 5 sự cố gần nhất.' },
          { st: 'svc', dir: 'di', file: ACCESS, find: "if (user.role === 'MONITOR' && (!elder.assignedTo || elder.assignedTo.toString() === me)) return elder;", title: 'Nhân viên chỉ xem người già được giao', say: 'Vai trò <code>MONITOR</code>: được xem nếu <code>assignedTo</code> là mình hoặc chưa giao cho ai. Admin bị chặn hẳn (không xem dữ liệu sức khỏe — NFR-16).' },
          { st: 'db', dir: 'di', file: S_MED, find: 'const records = await MedicalRecord.find({ elderId: elder._id }).sort({ recordDate: -1, createdAt: -1 });', title: 'Đọc medical_records, mới nhất trước', say: 'Truy vấn theo <code>elderId</code>, có index <code>{ elderId: 1, recordDate: -1 }</code> nên nhanh.', db: 'Đọc medical_records' },
          { st: 'svc', dir: 've', file: S_MED, find: 'if (r.exam) return JSON.parse(decrypt(r.exam));', title: 'Giải mã từng bản ghi', say: 'Chuỗi <code>v1:…</code> được giải mã lại thành object kết quả khám, rồi trả về CMS.' },
        ],
      },
    ],
  },

  // ======================================================================= FR-12
  {
    id: 'gan-may', fr: 'FR-12', name: 'Gắn máy người già bằng QR',
    intro: 'Luồng có <b>hai điện thoại</b>: máy người thân xin mã và hiện QR (F07), máy người già quét QR (E01). Backend đổi mã QR dùng 1 lần lấy một <b>khóa thiết bị</b> riêng cho máy người già. Database chỉ giữ bản băm của mã và của khóa.',
    screens: {
      F06: { who: 'Máy người thân', title: 'Trang người cao tuổi', lines: ['Theo dõi:', 'Máy người cao tuổi · Chưa gắn'], btns: ['Chạm để gắn máy'] },
      F07: { who: 'Máy người thân', title: 'Gắn máy người cao tuổi', lines: ['[ mã QR ]', 'Còn 4:59', 'Trên điện thoại người cao tuổi: mở ElderCare và đưa camera vào mã này'], btns: ['Tạo mã mới'] },
      E01: { who: 'Máy người già', title: 'Quét mã QR trên điện thoại người thân', lines: ['[ khung camera ]', 'Người thân mở ứng dụng ElderCare → Người cao tuổi → Gắn máy'], btns: ['Đăng nhập'] },
      E02: { who: 'Máy người già', title: 'Kiểm tra quyền', lines: ['Vị trí — Gửi vị trí khi bấm SOS', 'Thông báo — Báo khi người hỗ trợ đang đến', 'Bluetooth — Kết nối vòng tay', 'Chạy nền'], btns: ['Cho phép', 'Xong'] },
      E03: { who: 'Máy người già', title: 'Màn hình chính', lines: ['Tên người già · giờ · ngày', 'Nút SOS đỏ (giữ 3 giây)', 'Vòng tay đang đo'], btns: ['SOS'] },
    },
    flows: [
      {
        name: 'Gắn máy (F07 hiện QR → E01 quét)',
        end: 'Máy người thân: POST /pair-code → backend lưu băm mã, hạn 5 phút → hiện QR. Máy người già quét → POST /device/pair → backend tìm mã còn hạn, xóa mã, lưu băm khóa vào elders.device → trả khóa 1 lần → máy người già cất vào bộ nhớ an toàn. F07 hỏi mỗi 2 giây, thấy đã gắn thì đóng.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F06', tap: 'Chạm để gắn máy', file: F06, find: 'onTap: () => openScreen(PairCodeScreen(elderId: widget.elderId)),', title: 'F06: chạm ô "Máy người cao tuổi"', say: 'Ô hiện <b>Chưa gắn · Chạm để gắn máy</b>. Chạm vào mở F07.' },
          { st: 'app', dir: 'di', scr: 'F07', file: F07, find: "final data = await callApi('POST', '/elders/${widget.elderId}/pair-code');", title: 'F07: xin mã gắn máy', say: 'Vừa mở F07, app gọi <code>POST /elders/:id/pair-code</code>, không gửi body.' },
          { st: 'api', dir: 'di', file: R_ELD, find: "router.post('/:id/pair-code'", title: 'Route #15', say: 'Chuyển tới <code>controller.createPairCode</code>, rồi tới service.' },
          { st: 'svc', dir: 'di', file: S_ELD, find: 'const code = randomToken(16);', title: 'Sinh mã ngẫu nhiên 16 byte', say: 'Dùng bộ sinh số ngẫu nhiên an toàn của Node (<code>crypto.randomBytes</code>), đổi sang chữ base64url để nhét được vào QR. Hạn = bây giờ + 5 phút (CFG-01).' },
          { st: 'db', dir: 'di', file: S_ELD, find: 'elder.pairCodeHash = sha256(code); // DB chỉ giữ bản băm, mã thật chỉ trả 1 lần ở đây', title: 'Lưu BẢN BĂM của mã, không lưu mã thật', say: 'Database chỉ giữ SHA-256 của mã. Ai đọc trộm database cũng không dựng lại được mã để gắn máy lạ. Tạo mã mới thì ghi đè, mã cũ mất hiệu lực.', db: 'elders: pairCodeHash = "9f2c…(64 ký tự hex)", pairCodeExpiresAt = bây giờ + 5 phút' },
          { st: 'svc', dir: 've', file: S_ELD, find: "return { code, qrText: 'eldercare://pair?code=' + code, expiresAt };", title: 'Trả mã thật về (chỉ một lần)', say: 'Mã thật chỉ xuất hiện trong câu trả lời này.', data: '{ "data": {\n  "code": "pX3m9QkLr2Vt8aYb0cDeFg",\n  "qrText": "eldercare://pair?code=pX3m9QkLr2Vt8aYb0cDeFg",\n  "expiresAt": "2026-12-19T03:05:00.000Z"\n} }' },
          { st: 'app', dir: 've', scr: 'F07', file: F07, find: 'QrImageView(data: qrText!, size: 260),', title: 'F07 vẽ QR + đồng hồ đếm ngược', say: 'Thư viện qr_flutter vẽ chuỗi <code>qrText</code> thành ảnh QR. Đồng hồ "Còn m:ss" chạy mỗi giây; hết giờ thì hiện <b>Mã đã hết hạn</b> và nút <b>Tạo mã mới</b>.' },
          { st: 'app', dir: 'di', scr: 'E01', file: E01, find: "return uri.queryParameters['code'];", title: 'E01 (máy người già): camera đọc QR', say: 'Máy người già mở app lần đầu, chưa có khóa nên vào E01. Thư viện mobile_scanner đọc QR; app chỉ nhận chuỗi đúng dạng <code>eldercare://pair?code=…</code>, QR khác thì bỏ qua.' },
          { st: 'app', dir: 'di', scr: 'E01', file: E01, find: "final data = await callApi('POST', '/device/pair', {'code': code});", title: 'E01: gửi mã lên POST /device/pair', say: 'API duy nhất của máy người già không cần khóa (vì chưa có).', data: 'POST /api/v1/device/pair\n{ "code": "pX3m9QkLr2Vt8aYb0cDeFg" }' },
          { st: 'api', dir: 'di', file: APPJS, find: "app.use('/api/v1/device/pair', limiter(60 * 1000, 10));", title: 'Chống dò mã: 10 lần / phút / IP', say: 'API này không cần đăng nhập nên bị giới hạn riêng, kẻ xấu không thể thử hàng loạt mã.' },
          { st: 'api', dir: 'di', file: R_DEV, find: '// #42 Máy NCT gửi mã vừa quét được từ QR', title: 'device.routes: POST /pair', say: 'Chuyển tới <code>device.controller.pair</code> → <code>deviceService.pair()</code>.' },
          { st: 'svc', dir: 'di', file: S_DEV, find: 'const key = randomToken(32);', title: 'Sinh khóa thiết bị 32 byte', say: 'Đây là "chìa khóa" riêng của máy người già, dùng cho mọi lần gọi sau.' },
          { st: 'db', dir: 'di', file: S_DEV, find: "{ pairCodeHash: sha256(code), pairCodeExpiresAt: { $gt: now }, status: 'ACTIVE' },", title: 'Tìm mã: băm rồi so, còn hạn mới tính', say: 'Backend băm mã vừa nhận, tìm người già có <code>pairCodeHash</code> trùng và <code>pairCodeExpiresAt</code> còn lớn hơn bây giờ. Tìm và ghi trong <b>một lệnh</b> <code>findOneAndUpdate</code>, nên hai máy quét cùng lúc thì chỉ một máy thắng.', db: 'Đọc elders theo pairCodeHash + hạn' },
          { st: 'db', dir: 'di', file: S_DEV, find: '$set: { device: { keyHash: sha256(key), pairedAt: now, lastSeenAt: now, offlineNotified: false } },', title: 'Ghi máy mới, xóa mã', say: 'Ghi đè object <code>device</code> (máy cũ nếu có mất hiệu lực ngay) và xóa mã QR (<code>$unset</code>) để mã chỉ dùng được 1 lần.',
            db: `elders (cùng document):
  device: {
    keyHash: "c71e…(SHA-256 của khóa)",
    pairedAt: ISODate("2026-12-19T03:01:12Z"),
    lastSeenAt: ISODate("2026-12-19T03:01:12Z"),
    offlineNotified: false
  }
  pairCodeHash, pairCodeExpiresAt: (đã xóa)` },
          { st: 'svc', dir: 've', file: S_DEV, find: 'return { deviceKey: key, elder: { id: elder.id, fullName: elder.fullName } };', title: 'Trả khóa thật về máy người già', say: 'Khóa thật chỉ đi qua mạng đúng lần này, database không có.', data: '{ "data": {\n  "deviceKey": "Hk2…(43 ký tự)…",\n  "elder": { "id": "6761…a1", "fullName": "Nguyễn Thị Hoa" }\n} }' },
          { st: 'app', dir: 've', scr: 'E01', file: SESSION, find: "await _store.write(key: 'deviceKey', value: key);", title: 'Máy người già cất khóa vào bộ nhớ an toàn', say: '<code>flutter_secure_storage</code> lưu vào Android Keystore (mã hóa bởi hệ điều hành). Lần mở app sau, <code>main.dart</code> thấy có khóa thì vào thẳng E03. Sau đó E01 mở E02 để xin quyền.' },
          { st: 'app', dir: 'di', scr: 'F07', file: F07, find: "'/elders/${widget.elderId}/pair-status?since=${Uri.encodeQueryComponent(since)}',", title: 'Trong lúc đó F07 hỏi mỗi 2 giây', say: 'Máy người thân không biết khi nào máy người già quét, nên cứ 2 giây hỏi <code>GET /pair-status?since=…</code> (kỹ thuật "polling"). <code>since</code> = lúc tạo mã.' },
          { st: 'svc', dir: 've', file: S_ELD, find: 'return { paired: !!pairedAt && pairedAt > sinceDate, pairedAt };', title: 'Backend: máy gắn sau lúc tạo mã chưa?', say: 'So <code>device.pairedAt</code> với <code>since</code>. Đã gắn sau mốc đó → <code>paired: true</code>.', data: '{ "data": { "paired": true, "pairedAt": "2026-12-19T03:01:12Z" } }' },
          { st: 'app', dir: 've', scr: 'F06', file: F07, find: "showToast(context, 'Đã gắn máy', success: true);", title: 'F07: "Đã gắn máy", về F06', say: 'F06 tải lại, ô Máy người cao tuổi đổi thành <b>Đang hoạt động</b>.' },
          { st: 'app', dir: 'di', scr: 'E03', file: PUSH, find: "final path = session.deviceKey != null ? '/device/push-token' : '/me/push-token';", title: 'E03: gửi push token của máy người già', say: 'Bấm <b>Xong</b> ở E02 thì vào E03. E03 lấy token Firebase của máy và gửi <code>PUT /device/push-token</code> (kèm <code>X-Device-Key</code>) để backend gửi thông báo đẩy tới máy này được.', data: 'PUT /api/v1/device/push-token\nX-Device-Key: Hk2…\n{ "fcmToken": "fG7d…:APA91b…" }' },
          { st: 'db', dir: 'di', file: S_DEV, find: 'elder.device.fcmToken = fcmToken;', title: 'Lưu push token vào elders.device', say: 'Từ giờ backend tìm token ở đây khi cần gửi push cho máy người già (ví dụ <code>WEARABLE_CHANGED</code>).', db: 'elders: device.fcmToken = "fG7d…"' },
        ],
      },
      {
        name: 'Gỡ máy',
        end: 'F06 → DELETE /elders/:id/device → elders.device = null. Lần kế máy người già gọi API, checkDevice không tìm thấy khóa → DEVICE_KEY_INVALID → app xóa khóa, về E01.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F06', file: F06, find: "await callApi('DELETE', '/elders/${widget.elderId}/device');", title: 'F06: "Gỡ máy" → xác nhận "Gỡ máy"', say: 'Chạm ô máy đang gắn mở bảng chọn, bấm <b>Gỡ máy</b>. Hộp thoại: "Điện thoại người cao tuổi sẽ không gửi SOS được nữa cho tới khi gắn lại."' },
          { st: 'db', dir: 'di', file: S_ELD, find: '// #17 DELETE /elders/:id/device', title: 'Service: xóa object device', say: 'Hàm <code>unpairDevice</code> đặt <code>elder.device = null</code> rồi lưu. Khóa băm biến mất.', db: 'elders: device = null' },
          { st: 'app', dir: 'di', scr: 'E03', file: E03, find: "final data = await callApi('GET', '/device/me');", title: 'Máy người già vẫn hỏi định kỳ', say: 'E03 gọi <code>GET /device/me</code> lúc mở và mỗi 60 giây, kèm khóa cũ.' },
          { st: 'svc', dir: 'loi', file: S_DEV, find: "if (!elder) throw new AppError('DEVICE_KEY_INVALID');", title: 'checkDevice: không có máy nào mang khóa này', say: 'Không còn document nào có <code>device.keyHash</code> khớp → lỗi 401 <code>DEVICE_KEY_INVALID</code>.' },
          { st: 'app', dir: 'loi', scr: 'E01', file: E03, find: 'await session.clearDeviceKey();', title: 'Máy người già xóa khóa, về E01', say: 'Ngắt vòng tay, xóa khóa khỏi bộ nhớ an toàn, mở lại màn quét QR.' },
        ],
      },
      {
        name: 'Lỗi: mã đã hết hạn', bad: true,
        end: 'Quét QR quá 5 phút → không tìm thấy mã còn hạn → PAIR_CODE_INVALID → E01 hiện chữ đỏ và đọc to câu lỗi.',
        steps: [
          { st: 'app', dir: 'di', scr: 'E01', file: E01, find: "final data = await callApi('POST', '/device/pair', {'code': code});", title: 'Quét mã cũ', say: 'Mã tạo lúc 10:00, quét lúc 10:06.' },
          { st: 'svc', dir: 'loi', file: S_DEV, find: "if (!elder) throw new AppError('PAIR_CODE_INVALID');", title: 'Không có mã còn hạn', say: 'Điều kiện <code>pairCodeExpiresAt: { $gt: now }</code> không khớp nên không có document nào được cập nhật.', data: 'HTTP 400 { "error": { "code": "PAIR_CODE_INVALID", "message": "Mã QR đã hết hạn hoặc đã được dùng. Vui lòng tạo mã mới." } }' },
          { st: 'app', dir: 'loi', scr: 'E01', file: E01, find: 'textToSpeech.speak(e.message);', title: 'E01 đọc câu lỗi thành tiếng', say: 'Người già có thể không đọc rõ chữ nên app dùng flutter_tts đọc tiếng Việt. Người thân bấm <b>Tạo mã mới</b> ở F07.' },
        ],
      },
    ],
  },

  // ======================================================================= FR-13
  {
    id: 'camera', fr: 'FR-13', name: 'Quản lý camera',
    intro: 'Hai loại camera: <b>Imou (Wi-Fi)</b> gắn qua cloud Imou bằng số serial + Safety Code, và <b>RTSP</b> nhập địa chỉ luồng hình. Camera mới luôn ở trạng thái <b>Chờ duyệt</b> cho tới khi Admin duyệt.',
    screens: {
      F10: { who: 'Máy người thân', title: 'Camera', lines: ['Chưa có camera', 'Thẻ camera: tên · phòng · Đang hoạt động / Mất kết nối / Chờ duyệt / Bị từ chối'], btns: ['Thêm camera'] },
      F11: { who: 'Máy người thân', title: 'Thêm camera', lines: ['Loại camera: Camera Imou | Camera khác', 'Số serial (S/N) *', 'Mã thiết bị (Safety Code) *', 'Tên *  ·  Vị trí phòng *', 'Địa chỉ RTSP * (loại Camera khác)', 'Giám sát (bật/tắt)'], btns: ['Quét mã dưới đáy camera', 'Lưu'] },
    },
    flows: [
      {
        name: 'Thêm camera',
        end: 'F11 gửi JSON → kiểm tối đa 4 camera, serial không trùng toàn hệ thống, tên không trùng → RTSP: mã hóa địa chỉ · Imou: gắn vào cloud Imou → lưu cameras với approval PENDING → trả camera (không bao giờ trả rtspUrl).',
        steps: [
          { st: 'app', dir: 'di', scr: 'F10', tap: 'Thêm camera', file: F10, find: "FilledButton(onPressed: openForm, child: const Text('Thêm camera')),", title: 'F10: bấm "Thêm camera"', say: 'Mở form F11. (Có camera rồi thì dùng nút <b>+</b> nổi.)' },
          { st: 'app', dir: 'di', scr: 'F11', tap: 'Lưu', file: F11, find: "if (!isEdit) 'provider': provider,", title: 'F11: gom form theo loại camera', say: 'Imou gửi <code>serial</code> + <code>deviceCode</code> (Safety Code), không có RTSP. Camera khác gửi <code>rtspUrl</code>. Sửa camera thì không gửi <code>provider</code> (không đổi loại được).',
            data: `// Camera Imou
{ "provider": "IMOU", "serial": "9F0A1B2C3D4E5", "deviceCode": "L2A3B4C5",
  "name": "Camera phòng khách", "roomLocation": "Phòng khách", "enabled": true }

// Camera khác (RTSP)
{ "provider": "RTSP", "serial": "CAM-0001", "name": "Camera phòng ngủ",
  "roomLocation": "Phòng ngủ", "rtspUrl": "rtsp://admin:matkhau@192.168.1.10:554/stream1",
  "enabled": true }` },
          { st: 'app', dir: 'di', file: F11, find: "await callApi('POST', '/elders/${widget.elderId}/cameras', body);", title: 'F11: POST /elders/:id/cameras', say: 'Sửa thì <code>PUT /cameras/:id</code>; xóa thì <code>DELETE /cameras/:id</code>.' },
          { st: 'api', dir: 'di', file: R_ELD, find: '// #23 Thêm camera (tối đa 4 / NCT)', title: 'Route #23 → cameras.create', say: 'Route camera của một người già nằm trong <code>elders.routes.js</code>; sửa / xóa một camera nằm ở <code>cameras.routes.js</code>.' },
          { st: 'svc', dir: 'di', file: S_CAM, find: "if ((await Camera.countDocuments({ elderId: elder._id })) >= C.MAX_CAMERAS) throw new AppError('CAMERA_LIMIT');", title: 'Đếm camera: tối đa 4', say: 'Đã có 4 camera (CFG-14) thì báo <code>CAMERA_LIMIT</code>, app hiện hộp thoại "Không thêm được camera".', db: 'Đếm cameras theo elderId' },
          { st: 'svc', dir: 'di', file: S_CAM, find: 'const sameSerial = !badSerial && (await Camera.exists({ serial, _id: { $ne: cam?._id } }));', title: 'Serial không được trùng toàn hệ thống', say: 'Serial (đã bỏ khoảng trắng, viết hoa) đã gắn với camera của bất kỳ ai → lỗi ô serial "Số serial đã gắn với camera khác". Index <code>unique</code> trong database chặn thêm một lớp nữa.', db: 'Đọc cameras theo serial' },
          { st: 'svc', dir: 'di', file: S_CAM, find: "if (kind === 'RTSP' && rtspUrl) data.rtspUrl = encrypt(rtspUrl.trim());", title: 'RTSP: mã hóa địa chỉ (có mật khẩu camera)', say: 'Địa chỉ RTSP chứa tài khoản camera (<code>admin:matkhau@…</code>) nên mã hóa AES trước khi lưu.' },
          { st: 'svc', dir: 'di', file: S_CAM, find: "const cam = new Camera({ ...data, elderId: elder._id, approval: 'PENDING' }); // chờ Admin duyệt", title: 'Tạo camera ở trạng thái Chờ duyệt', say: 'Camera chưa duyệt thì AI không phân tích và không xem trực tiếp được (<code>CAMERA_NOT_APPROVED</code>).' },
          { st: 'db', dir: 'di', file: S_CAM, find: 'await imou.bind(cam.serial, deviceCode); // gắn vào tài khoản ElderCare trên cloud Imou', title: 'Imou: gắn camera vào cloud Imou', say: 'Chỉ với camera Imou: backend gọi Imou Open Platform, gắn camera vào tài khoản ElderCare bằng serial + Safety Code. Safety Code chỉ dùng ở đây, <b>không lưu</b>. Sai mã / camera còn thuộc tài khoản Imou Life khác → lỗi ô tương ứng.', db: 'Imou cloud: camera 9F0A1B2C3D4E5 → tài khoản ElderCare' },
          { st: 'db', dir: 'di', file: S_CAM, find: 'async function saveCamera(cam) {', title: 'Ghi vào collection cameras', say: '<code>saveCamera</code> gọi <code>cam.save()</code>. Hai người thêm cùng serial cùng lúc thì index unique báo lỗi 11000, hàm đổi thành lỗi ô serial.',
            db: `cameras  + 1 document
{
  elderId: ObjectId("6761…a1"),
  provider: "RTSP", serial: "CAM-0001",
  name: "Camera phòng ngủ", roomLocation: "Phòng ngủ",
  rtspUrl: "v1:…(đã mã hóa)…",
  enabled: true, status: "OFFLINE",
  approval: "PENDING",
  createdAt, updatedAt
}` },
          { st: 'svc', dir: 've', file: S_CAM, find: 'function toCamera(cam) {', title: 'Trả camera về, KHÔNG có rtspUrl', say: 'Hàm <code>toCamera</code> chỉ chọn các trường an toàn. Địa chỉ RTSP không bao giờ rời backend.', data: '{ "data": { "id": "…", "provider": "RTSP", "serial": "CAM-0001", "name": "Camera phòng ngủ", "roomLocation": "Phòng ngủ", "enabled": true, "state": "OFFLINE", "approval": "PENDING", "rejectReason": null } }' },
          { st: 'app', dir: 've', scr: 'F10', file: F11, find: "showToast(context, 'Đã lưu', success: true);", title: 'F10 hiện thẻ "Chờ duyệt"', say: 'Admin duyệt ở CMS C12 → người thân nhận push <code>CAMERA_APPROVED</code>; từ chối thì thẻ hiện <b>Bị từ chối</b> + lý do.' },
        ],
      },
    ],
  },

  // ======================================================================= FR-14
  {
    id: 'vong-tay', fr: 'FR-14', name: 'Ghép vòng tay',
    intro: 'Người thân quét mã in trên hộp vòng (ví dụ <code>EC-0001</code>). Backend chuyển vòng từ kho sang người già, rồi đẩy thông báo tới máy người già. Máy người già biết mã vòng, quét Bluetooth tìm thiết bị có <b>tên quảng bá đúng bằng mã đó</b> và tự kết nối.',
    screens: {
      F06: { who: 'Máy người thân', title: 'Trang người cao tuổi', lines: ['Theo dõi:', 'Vòng tay · Chưa ghép'], btns: ['Vòng tay'] },
      F13: { who: 'Máy người thân', title: 'Vòng tay', lines: ['Quét mã QR trên hộp vòng tay', 'Sau khi ghép: Mã vòng · Model · Kết nối: Đã kết nối · Đang đeo: Có · Pin · Lần cuối có dữ liệu'], btns: ['Quét mã vòng', 'Nhập mã', 'Gỡ vòng tay'] },
      E03: { who: 'Máy người già', title: 'Màn hình chính', lines: ['Tên · giờ · ngày', 'Nút SOS', 'Dòng 3: Vòng tay đang đo / chưa đeo / Mất kết nối vòng tay'], btns: [] },
      BAND: { who: 'Vòng tay', title: 'Vòng tay EC-0001', lines: ['nRF52840 + MAX30102 + MPU6050', 'Quảng bá BLE tên "EC-0001"'], btns: ['Nút SOS'] },
    },
    flows: [
      {
        name: 'Ghép vòng (F13) → máy người già tự nối Bluetooth',
        end: 'F13 POST /wearable {wearableCode} → cần gói Advanced → wearables: IN_STOCK → ASSIGNED + elderId → ghi wearable_events → push WEARABLE_CHANGED tới máy người già → E03 gọi GET /device/me lấy wearableCode → BandService quét BLE theo tên → đọc đặc tính mã để chắc đúng vòng → bật nhận dữ liệu.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F06', tap: 'Vòng tay', file: F06, find: 'onTap: () => openScreen(WearableScreen(elderId: widget.elderId)),', title: 'F06: chạm ô "Vòng tay"', say: 'Không có gói Advanced thì ô bị khóa "Cần Advanced".' },
          { st: 'app', dir: 'di', scr: 'F13', tap: 'Quét mã vòng', file: F13, find: "label: const Text('Quét mã vòng'),", title: 'F13: "Quét mã vòng" (hoặc "Nhập mã")', say: 'Camera đọc QR trên hộp vòng, lấy ra mã vòng.' },
          { st: 'app', dir: 'di', file: F13, find: "await callApi('POST', '/elders/${widget.elderId}/wearable', {'wearableCode': code});", title: 'F13: POST /elders/:id/wearable', say: 'Chỉ gửi đúng một trường.', data: 'POST /api/v1/elders/6761…a1/wearable\n{ "wearableCode": "EC-0001" }' },
          { st: 'api', dir: 'di', file: R_ELD, find: '// #27 Ghép vòng tay (cần Advanced) · #28 gỡ vòng tay (vòng về kho)', title: 'Route #27 → controller.pairWearable', say: 'Controller gọi <code>wearablesService.pair()</code>.' },
          { st: 'svc', dir: 'di', file: S_WEA, find: "if (await assignedOf(elder._id)) throw new AppError('WEARABLE_NOT_AVAILABLE'); // mỗi NCT 1 vòng", title: 'Kiểm gói Advanced, mỗi người 1 vòng', say: 'Dòng trên kiểm gói: không có Advanced còn hạn → <code>PLAN_REQUIRED</code>. Dòng này: người già đã có vòng → <code>WEARABLE_NOT_AVAILABLE</code>.', db: 'Đọc subscriptions (gói), wearables theo elderId' },
          { st: 'db', dir: 'di', file: S_WEA, find: "{ code: wearableCode.trim().toUpperCase(), status: 'IN_STOCK' },", title: 'Tìm vòng còn trong kho', say: 'Điều kiện: đúng mã (viết hoa) <b>và</b> đang <code>IN_STOCK</code>. Vòng đã giao cho người khác hoặc hỏng thì không khớp.', db: 'Đọc wearables theo code + status' },
          { st: 'db', dir: 'di', file: S_WEA, find: "$set: { status: 'ASSIGNED', elderId: elder._id, offlineNotified: false },", title: 'Chuyển vòng sang người già', say: 'Cùng lệnh <code>findOneAndUpdate</code>: đổi trạng thái, gắn <code>elderId</code>, xóa số liệu cũ (pin, đeo, lần cuối thấy).', db: `wearables (EC-0001):
  status: "IN_STOCK" → "ASSIGNED"
  elderId: ObjectId("6761…a1")
  battery, worn, lastSeenAt: (xóa, chờ dữ liệu mới)` },
          { st: 'db', dir: 'di', file: S_WEA, find: "await logEvent(w._id, 'PAIR', {", title: 'Ghi lịch sử vòng: wearable_events', say: 'Mỗi lần vòng đổi trạng thái thêm 1 dòng (chỉ thêm, không sửa), Admin xem ở C12 → Chi tiết.', db: 'wearable_events + { wearableId, action: "PAIR", fromStatus: "IN_STOCK", toStatus: "ASSIGNED", elderId, reason: "Người thân ghép vòng", by: <id người thân> }' },
          { st: 'db', dir: 'di', file: S_WEA, find: "w._id); // máy NCT nối vòng ngay; push lỗi chỉ ghi log", title: 'Đẩy thông báo WEARABLE_CHANGED tới máy người già', say: 'Không chờ máy người già tự hỏi (60 giây), backend gửi push qua Firebase Cloud Messaging tới <code>elders.device.fcmToken</code>.' },
          { st: 'db', dir: 'di', file: S_NOTI, find: 'const bad = await push.send([token], { type, id: refId, body: BODIES[type] });', title: 'FCM chuyển push tới điện thoại', say: 'Gói push chỉ có loại + id, không có tên hay chỉ số sức khỏe (đi qua máy chủ Google). Token chết thì xóa khỏi database.', data: '{ "type": "WEARABLE_CHANGED", "id": "<id vòng>", "body": "Vòng tay vừa được cập nhật." }' },
          { st: 'app', dir: 've', scr: 'E03', file: E03, find: 'sub = pushEvents.stream.listen((data) {', title: 'E03 nhận push → tải lại', say: 'Có push bất kỳ là E03 gọi lại <code>load()</code> ngay.' },
          { st: 'app', dir: 'di', scr: 'E03', file: E03, find: "BandService.instance.setCode(data['wearableCode']);", title: 'E03: GET /device/me → lấy mã vòng', say: 'Gọi <code>GET /device/me</code> kèm khóa thiết bị, nhận <code>wearableCode</code> rồi đưa cho dịch vụ Bluetooth <code>BandService</code>.', data: 'GET /api/v1/device/me   (X-Device-Key)\n→ { "data": { "elder": {…}, "plan": { "tier": "ADVANCED", … },\n     "wearableCode": "EC-0001", "wearable": { "state": "NEVER", … },\n     "openIncident": null } }' },
          { st: 'svc', dir: 've', file: S_DEV, find: 'wearableCode: band ? band.code : null,', title: 'Backend trả mã vòng đang gán', say: 'Lấy từ <code>wearables</code> có <code>elderId</code> = người già này. Gỡ vòng thì trường này thành <code>null</code>, máy người già tự ngắt Bluetooth.' },
          { st: 'app', dir: 'di', scr: 'E03', file: BAND, find: 'await FlutterBluePlus.startScan(withNames: [target], timeout: const Duration(seconds: 30));', title: 'Máy người già quét Bluetooth theo TÊN', say: 'Thư viện flutter_blue_plus quét thiết bị BLE có tên đúng bằng mã vòng, mỗi lượt 30 giây, không thấy thì nghỉ 10 giây rồi quét lại.' },
          { st: 'band', dir: 've', scr: 'BAND', file: FW, find: 'Bluefruit.setName(BAND_CODE);', title: 'Vòng tay quảng bá tên "EC-0001"', say: 'Firmware đặt tên quảng bá BLE = <code>BAND_CODE</code> (mỗi vòng nạp một mã, trùng với <code>wearables.code</code> in trên hộp).' },
          { st: 'app', dir: 'di', file: BAND, find: 'if (codeValue != target) {', title: 'Nối rồi đọc lại mã cho chắc', say: 'Nối xong, máy đọc đặc tính <code>wearableCode</code> (UUID 4ec10002-…). Mã đọc được khác thì ngắt, quét tiếp — tránh nối nhầm vòng của nhà bên cạnh.' },
          { st: 'band', dir: 've', scr: 'BAND', file: FW, find: 'codeChr.write(BAND_CODE, strlen(BAND_CODE));', title: 'Vòng trả mã trong đặc tính code', say: 'Firmware ghi sẵn mã vào đặc tính để máy đọc.' },
          { st: 'app', dir: 've', scr: 'F13', file: F13, find: 'poll = Timer.periodic(const Duration(seconds: 5), (_) => load());', title: 'F13 hỏi lại mỗi 5 giây', say: 'Khi máy người già bắt đầu gửi dữ liệu (luồng FR-31), <code>wearables.lastSeenAt</code> được cập nhật, F13 đổi từ "Chưa kết nối" sang <b>Đã kết nối</b>, hiện pin và đang đeo.' },
        ],
      },
    ],
  },

  // ======================================================================= FR-31
  {
    id: 'nhip-tim', fr: 'FR-31', name: 'Nhịp tim: vòng tay → database',
    intro: 'Đường dài nhất: cảm biến MAX30102 trên vòng tính nhịp tim → gửi qua Bluetooth → máy người già gom mỗi giây 1 bản ghi → gửi HTTP lên backend → lưu collection time-series <code>heart_rate_readings</code> → kiểm 2 phút gần nhất, bất thường thì tạo sự cố.',
    screens: {
      BAND: { who: 'Vòng tay', title: 'Vòng tay EC-0001', lines: ['MAX30102: ánh sáng đỏ / hồng ngoại qua da', 'Tính nhịp tim + SpO2 mỗi 1 giây', 'Biết đang đeo khi IR ≥ 50 000'], btns: [] },
      E03: { who: 'Máy người già', title: 'Màn hình chính', lines: ['Thông báo cố định: "ElderCare đang bảo vệ · Đang kết nối vòng tay"', 'Dòng 3: Vòng tay đang đo'], btns: [] },
    },
    flows: [
      {
        name: 'Một nhịp tim đi từ cổ tay vào MongoDB',
        end: 'Vòng notify 2 byte qua BLE → BandService ghi nhớ → mỗi 1 giây thêm {bpm, spo2, worn, battery, time} vào đệm → POST /device/heart-rate (tối đa 300 bản/lần) → checkDevice → kiểm từng bản ghi, gói Advanced, vòng đã ghép → insertMany vào heart_rate_readings (chỉ bản đang đeo) → cập nhật pin / đeo / lastSeenAt của vòng → xét 2 phút gần nhất → bất thường thì tạo sự cố HEART_RATE.',
        steps: [
          { st: 'band', dir: 'di', scr: 'BAND', file: FW, find: 'if (nowWorn != worn) { worn = nowWorn; wornAt = millis(); notify8(wornChr, worn); }', title: 'Vòng biết đang đeo hay không', say: 'Cảm biến chiếu hồng ngoại; áp vào da thì lượng hồng ngoại dội lại cao (≥ 50 000). Trạng thái đổi thì vòng báo ngay qua đặc tính <code>worn</code>.' },
          { st: 'band', dir: 'di', scr: 'BAND', file: FW, find: 'hrm.notify(m, 2);', title: 'Vòng gửi nhịp tim qua Bluetooth', say: 'Dùng đặc tính Heart Rate chuẩn quốc tế (UUID 0x2A37): 2 byte, byte cờ <code>0x06</code> + số nhịp. Vòng lấy số giữa của 9 lần đo gần nhất để bỏ số nhiễu, và chỉ gửi khi đã đeo ổn định 5 giây.', data: 'BLE notify 0x2A37:  [0x06, 0x4E]   → 0x4E = 78 lần/phút' },
          { st: 'app', dir: 'di', scr: 'E03', file: BAND, find: '_bpm = (v[0] & 1) == 0 ? v[1] : v[1] | (v[2] << 8);', title: 'Máy người già đọc 2 byte thành số', say: 'Bit 0 của byte cờ = 0 nghĩa là nhịp tim 8 bit nằm ở byte thứ 2. Máy nhớ số này và thời điểm nhận (<code>_bpmAt</code>).' },
          { st: 'app', dir: 'di', file: BAND, find: '_tick = Timer.periodic(_sampleEvery, (_) => _sample());', title: 'Đồng hồ 1 giây (CFG-04)', say: 'Mỗi giây gọi <code>_sample()</code> một lần. Dịch vụ nền (thông báo cố định) giữ app chạy cả khi tắt màn hình.' },
          { st: 'app', dir: 'di', file: BAND, find: '_buffer.add({', title: 'Thêm 1 bản ghi vào hàng đợi', say: 'Mỗi bản ghi có nhịp tim, SpO2, đang đeo, pin, thời điểm đo thật (giờ UTC). Không đeo, hoặc 30 giây chưa có số mới thì <code>bpm = null</code> — không bao giờ gửi lại số cũ.', data: '{ "bpm": 78, "spo2": 97, "worn": true, "battery": 85, "time": "2026-12-19T03:10:05.000Z" }' },
          { st: 'app', dir: 'di', file: BAND, find: "await callApi('POST', '/device/heart-rate', {'readings': batch});", title: 'Gửi lô ≤ 300 bản ghi cũ nhất', say: 'Bình thường mỗi lô chỉ có 1 bản ghi. Mất mạng thì hàng đợi dồn lại (tối đa 3600 = 1 giờ), có mạng lại thì mỗi giây gửi bù 300 bản.', data: 'POST /api/v1/device/heart-rate\n{ "readings": [\n  { "bpm": 78, "spo2": 97, "worn": true, "battery": 85, "time": "2026-12-19T03:10:05Z" }\n] }' },
          viaDeviceKey('X-Device-Key: Hk2…   (không có Authorization)'),
          { st: 'api', dir: 'di', file: R_DEV, find: '// #46 Nhịp tim từ vòng tay (cần Advanced + vòng đã ghép); gửi bù tối đa 1200 bản ghi / 1 giờ', title: 'device.routes: POST /heart-rate', say: 'Chuyển tới <code>device.controller.heartRate</code>.' },
          { st: 'svc', dir: 'di', file: C_DEV, find: 'res.json({ data: await heartRateService.ingest(elder, req.body) });', title: 'Controller: kiểm máy rồi giao cho heartRate.service', say: 'Dòng trên là <code>checkDevice(req)</code> để biết máy của người già nào.' },
          checkDevice,
          { st: 'db', dir: 'di', file: S_DEV, find: 'elder.device.lastSeenAt = new Date();', title: 'Ghi nhận máy người già còn sống', say: 'Mỗi lần máy gọi API, <code>device.lastSeenAt</code> được cập nhật (tối đa 30 giây một lần cho đỡ ghi database). Đây là căn cứ của trạng thái "máy mất kết nối".', db: 'elders: device.lastSeenAt = bây giờ, device.offlineNotified = false' },
          { st: 'svc', dir: 'di', file: S_HR, find: '(r.bpm === null || (Number.isInteger(r.bpm) && r.bpm >= 20 && r.bpm <= 250)) &&', title: 'Kiểm từng bản ghi', say: 'bpm 20–250 hoặc null, SpO2 70–100, pin 0–100, thời điểm không cũ hơn 1 giờ và không ở tương lai quá 1 phút. Một bản sai là từ chối cả lô.' },
          { st: 'svc', dir: 'di', file: S_HR, find: "if (!band) throw new AppError('WEARABLE_NOT_AVAILABLE');", title: 'Cần gói Advanced và vòng đang ghép', say: 'Không có → lỗi; máy người già xóa hàng đợi và tạm dừng gửi tới lần hỏi <code>/device/me</code> kế.', db: 'Đọc subscriptions, wearables' },
          { st: 'svc', dir: 'di', file: S_HR, find: 'const worn = rows.filter((r) => r.worn && r.bpm !== null);', title: 'Chỉ giữ bản ghi đang đeo và có số', say: 'Bản không đeo vẫn dùng để cập nhật trạng thái vòng (bước sau), nhưng không lưu vào bảng nhịp tim.' },
          { st: 'db', dir: 'di', file: S_HR, find: 'await HeartRateReading.insertMany(worn.map((r) => ({ time: r.time, meta: { elderId: elder._id, wearableId: band._id }, bpm: r.bpm, spo2: r.spo2 })));', title: 'Lưu vào heart_rate_readings', say: 'Đây là <b>time-series collection</b> của MongoDB: tối ưu cho dữ liệu theo thời gian, tự xóa sau 30 ngày (TTL, CFG-08).',
            db: `heart_rate_readings  + 1 document
{
  time: ISODate("2026-12-19T03:10:05Z"),
  meta: { elderId: ObjectId("6761…a1"), wearableId: ObjectId("…") },
  bpm: 78,
  spo2: 97
}` },
          { st: 'db', dir: 'di', file: S_HR, find: 'const set = { battery: last.battery, worn: last.worn, lastSeenAt: last.time, offlineNotified: false };', title: 'Cập nhật trạng thái vòng', say: 'Lấy bản ghi mới nhất của lô: pin, đang đeo, lần cuối thấy. F13, F14, C04 đọc các trường này.', db: 'wearables (EC-0001): battery = 85, worn = true, lastSeenAt = 03:10:05, offlineNotified = false' },
          { st: 'db', dir: 'di', file: S_HR, find: "if (lowBattery) await notifications.notify([elder.familyId], 'WEARABLE_LOW_BATTERY', elder._id, { elderId: elder._id, battery: last.battery });", title: 'Pin < 20% → báo người thân (1 lần / ngày)', say: 'Ghi 1 dòng vào <code>notifications</code> và gửi push "Vòng tay sắp hết pin."', db: 'notifications + { userId: <người thân>, type: "WEARABLE_LOW_BATTERY", content: "Vòng tay của Nguyễn Thị Hoa sắp hết pin (còn 18%)." }' },
          { st: 'db', dir: 'di', file: S_HR, find: 'time: { $gt: new Date(end.getTime() - C.HR_WINDOW_MINUTES * 60e3), $lte: end },', title: 'Đọc lại 2 phút gần nhất', say: 'Lấy mọi bản ghi đang đeo trong 2 phút (CFG-03) tính tới bản mới nhất vừa nhận.', db: 'Đọc heart_rate_readings: 2 phút gần nhất của người già' },
          { st: 'svc', dir: 'di', file: S_HR, find: "if (rows.every((r) => r.bpm > high)) return 'HIGH';", title: 'Quy tắc ngưỡng: tất cả đều cao (hoặc đều thấp)', say: 'Cần ít nhất 6 bản ghi, và <b>mọi</b> bản đều > 130 (hoặc đều < 45). Chỉ một bản bình thường xen vào là không tính — tránh báo nhầm do nhiễu. Không dùng AI, giải thích được.' },
          { st: 'db', dir: 'di', file: S_HR, find: "await incidentsService.raise(elder._id, 'HEART_RATE', { series: window.map((r) => ({ bpm: r.bpm, time: r.time })) });", title: 'Bất thường → tạo sự cố HEART_RATE', say: 'Chuỗi nhịp tim 2 phút được lưu vào sự cố để nhân viên xem. Đã có sự cố nhịp tim đang mở thì chỉ cập nhật chuỗi, không báo lại. (Phần xử lý sự cố là Phần 4–5.)', db: 'incidents + { elderId, sources: [{ source: "HEART_RATE" }], heartRateSeries: [...], status: "NEW" }  → CMS kêu' },
          { st: 'svc', dir: 've', file: S_HR, find: 'return { accepted: worn.length };', title: 'Trả số bản ghi đã nhận', say: 'Bản không đeo không được tính.', data: '{ "data": { "accepted": 1 } }' },
          { st: 'app', dir: 've', file: BAND, find: '_buffer.removeRange(0, batch.length);', title: 'Máy người già xóa phần đã gửi', say: 'Chỉ xóa khỏi hàng đợi khi backend đã nhận. Lỗi mạng thì giữ lại để lần sau gửi bù.' },
        ],
      },
      {
        name: 'Mất mạng: giữ lại rồi gửi bù',
        end: 'Không có mạng → callApi ném lỗi NETWORK → hàng đợi giữ nguyên (tối đa 3600 bản = 1 giờ) → có mạng lại, mỗi giây gửi 300 bản cũ nhất kèm thời điểm đo thật.',
        steps: [
          { st: 'app', dir: 'loi', file: API, find: "throw ApiError('NETWORK', 'Không có kết nối mạng. Vui lòng thử lại.', null);", title: 'Không tới được server → lỗi NETWORK', say: 'Dio không nhận được phản hồi nào.' },
          { st: 'app', dir: 'loi', file: BAND, find: "if (e.code != 'NETWORK') {", title: 'Lỗi mạng thì KHÔNG xóa hàng đợi', say: 'Chỉ khi backend từ chối thật (hết gói, vòng bị gỡ, dữ liệu quá cũ) mới bỏ đệm.' },
          { st: 'app', dir: 'loi', file: BAND, find: 'if (_buffer.length > _maxBuffer) _buffer.removeRange(0, _buffer.length - _maxBuffer);', title: 'Giữ tối đa 1 giờ', say: 'Quá 3600 bản thì bỏ bản cũ nhất (backend cũng không nhận bản cũ hơn 1 giờ).' },
          { st: 'svc', dir: 've', file: S_HR, find: '.sort((a, b) => a.time - b.time);', title: 'Backend sắp lại theo thời gian thật', say: 'Bản ghi gửi bù giữ nguyên <code>time</code> lúc đo nên biểu đồ vẫn đúng giờ.' },
        ],
      },
    ],
  },

  // ======================================================================= FR-42
  {
    id: 'xem-nhip-tim', fr: 'FR-42', name: 'Xem nhịp tim (F14, C05)',
    intro: 'Người thân (F14) và nhân viên theo dõi (C05) đọc lại dữ liệu đã lưu: số mới nhất hỏi mỗi giây, biểu đồ gộp theo phút / giờ bằng aggregation của MongoDB.',
    screens: {
      F06: { who: 'Máy người thân', title: 'Trang người cao tuổi', lines: ['Nhịp tim · 78 lần/phút · Đang đo trực tiếp'], btns: ['Nhịp tim'] },
      F14: { who: 'Máy người thân', title: 'Nhịp tim', lines: ['Trực tiếp · cập nhật 1 giây trước', '78 lần/phút · SpO2 97 %', 'Diễn biến 1 giờ qua: [1 giờ | 24 giờ | 7 ngày]', 'Trung bình · Thấp nhất · Cao nhất'], btns: ['1 giờ', '24 giờ', '7 ngày'] },
      C05: { who: 'CMS nhân viên theo dõi', title: 'C05 · Chi tiết người cao tuổi', lines: ['Thẻ nhịp tim: số mới nhất + biểu đồ', 'Vòng tay: Đã kết nối · pin 85%'], btns: [] },
    },
    flows: [
      {
        name: 'Mở F14: số trực tiếp + biểu đồ',
        end: 'F14 hỏi GET /heart-rate/latest mỗi 1 giây và GET /heart-rate?range= mỗi phút → kiểm quyền + gói Advanced → findOne mới nhất / aggregate $dateTrunc gộp theo khoảng → trả JSON → vẽ.',
        steps: [
          { st: 'app', dir: 'di', scr: 'F06', tap: 'Nhịp tim', file: F06, find: 'onTap: () => openScreen(HeartRateScreen(elderId: widget.elderId)),', title: 'F06: chạm ô "Nhịp tim"', say: 'Ô này cũng tự hỏi số mới nhất mỗi giây khi F06 đang mở.' },
          { st: 'app', dir: 'di', scr: 'F14', file: F14, find: 'Timer.periodic(const Duration(seconds: 1), (_) => loadLatest()),', title: 'F14: hẹn giờ 1 giây', say: 'Ba đồng hồ: số mới nhất mỗi giây, biểu đồ mỗi phút, chữ "cập nhật n giây trước" mỗi giây.' },
          { st: 'app', dir: 'di', file: F14, find: "final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate/latest');", title: 'GET /elders/:id/heart-rate/latest', say: 'Không có body; id người già nằm trong địa chỉ.' },
          { st: 'api', dir: 'di', file: R_ELD, find: "router.get('/:id/heart-rate/latest'", title: 'Route #30', say: '→ <code>controller.heartRateLatest</code> → <code>heartRateService.latest()</code>.' },
          { st: 'svc', dir: 'di', file: S_HR, find: 'const elder = await canAccessElder(user, elderId);', title: 'Kiểm quyền + gói Advanced', say: '<code>canAccessElder</code> (người thân của người này / nhân viên được giao), rồi kiểm gói Advanced; không có → <code>PLAN_REQUIRED</code>, app hiện thẻ khóa.' },
          { st: 'db', dir: 'di', file: S_HR, find: "const r = await HeartRateReading.findOne({ 'meta.elderId': elderId }).sort({ time: -1 });", title: 'Lấy bản ghi mới nhất', say: 'Sắp theo thời gian giảm dần, lấy 1 bản. Index <code>{ meta.elderId: 1, time: -1 }</code> làm việc này rất nhanh.', db: 'Đọc heart_rate_readings (1 bản mới nhất)' },
          { st: 'svc', dir: 've', file: S_HR, find: 'return { ...((await latestOf(elder._id)) || { bpm: null }), wearable };', title: 'Trả số + trạng thái vòng', say: '<code>abnormal</code> = ngoài 45–130. <code>wearable.state</code> tính từ <code>lastSeenAt</code>: trong 2 phút là ONLINE.', data: '{ "data": {\n  "bpm": 78, "spo2": 97, "time": "2026-12-19T03:10:05Z", "abnormal": false,\n  "wearable": { "code": "EC-0001", "battery": 85, "worn": true, "state": "ONLINE", … }\n} }' },
          { st: 'app', dir: 'di', scr: 'F14', tap: '24 giờ', file: F14, find: "final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate?range=$range');", title: 'Biểu đồ: GET /heart-rate?range=1h|24h|7d', say: 'Bấm nút <b>1 giờ / 24 giờ / 7 ngày</b> đổi <code>range</code> rồi tải lại.' },
          { st: 'svc', dir: 'di', file: S_HR, find: "'24h': { ms: 86400e3, unit: 'minute', binSize: 10 },", title: 'Mỗi khoảng gộp một kiểu', say: '1 giờ: mỗi điểm = 1 phút · 24 giờ: mỗi điểm = 10 phút · 7 ngày: mỗi điểm = 1 giờ. Nhờ vậy app không phải tải hàng chục nghìn bản ghi.' },
          { st: 'db', dir: 'di', file: S_HR, find: "{ $group: { _id: { $dateTrunc: { date: '$time', unit, binSize } }, avg: { $avg: '$bpm' }, min: { $min: '$bpm' }, max: { $max: '$bpm' } } },", title: 'MongoDB tự gộp (aggregation)', say: '<code>$dateTrunc</code> làm tròn thời điểm xuống đầu phút / 10 phút / giờ, rồi <code>$group</code> tính trung bình, thấp nhất, cao nhất của mỗi nhóm. Song song đếm số bản ngoài ngưỡng.', db: 'Aggregate heart_rate_readings → ~144 điểm cho 24 giờ' },
          { st: 'svc', dir: 've', file: S_HR, find: 'points: points.map((p) => ({ time: p._id, avg: Math.round(p.avg), min: p.min, max: p.max })),', title: 'Trả danh sách điểm', say: 'App vẽ đường trung bình + vạch thấp–cao, chấm đỏ chỗ ngoài ngưỡng.', data: '{ "data": {\n  "points": [ { "time": "2026-12-19T02:00:00Z", "avg": 76, "min": 70, "max": 84 }, … ],\n  "outOfRangeCount": 0, "low": 45, "high": 130\n} }' },
          { st: 'app', dir: 've', scr: 'C05', file: C05, find: 'const timer = setInterval(loadLatest, 1000) // CFG-04', title: 'C05 trên CMS dùng y hệt 2 API này', say: 'Thẻ nhịp tim ở C05 (React) cũng hỏi số mới nhất mỗi giây và gọi cùng API biểu đồ. Backend phân biệt người thân / nhân viên qua token, quyền kiểm ở <code>canAccessElder</code>.' },
        ],
      },
    ],
  },

  // ======================================================================= FR-33
  {
    id: 'trang-thai', fr: 'FR-33', name: 'Trạng thái thiết bị',
    intro: 'Không thiết bị nào "báo tôi mất kết nối" được. Hệ thống suy ra: mỗi thiết bị còn gửi dữ liệu thì cập nhật <code>lastSeenAt</code>; một việc chạy nền mỗi 60 giây tìm thiết bị im lặng quá 2 phút (CFG-05) và báo người thân <b>đúng 1 lần</b>.',
    screens: {
      F06: { who: 'Máy người thân', title: 'Trang người cao tuổi', lines: ['Cần kiểm tra:', '· Máy người cao tuổi mất kết nối', '· Vòng tay mất kết nối', '· Vòng tay sắp hết pin', '· Có camera mất kết nối'], btns: [] },
      F20: { who: 'Máy người thân', title: 'Thông báo', lines: ['Vòng tay của Nguyễn Thị Hoa đã mất kết nối.'], btns: [] },
    },
    flows: [
      {
        name: 'Vòng tay tắt → người thân nhận 1 thông báo',
        end: 'server.js chạy deviceMonitor → mỗi 60 giây: tìm wearables ASSIGNED có lastSeenAt quá 2 phút và chưa báo → đặt offlineNotified = true → notify(): thêm notifications + push FCM. Vòng gửi lại dữ liệu → offlineNotified = false, lần mất sau lại báo.',
        steps: [
          { st: 'svc', dir: 'di', file: SERVER, find: 'deviceMonitor.start(); // FR-33: báo mất kết nối vòng tay / máy NCT', title: 'Backend khởi động việc chạy nền', say: 'Ngay khi mở cổng, server bật <code>deviceMonitor</code> — việc định kỳ duy nhất của hệ thống.' },
          { st: 'svc', dir: 'di', file: JOB, find: "setInterval(() => checkOnce().catch((err) => console.error('deviceMonitor lỗi:', err.message)), 60000);", title: 'Mỗi 60 giây chạy checkOnce()', say: 'Lỗi một lượt chỉ ghi log, lượt sau chạy tiếp.' },
          { st: 'svc', dir: 'di', file: JOB, find: 'const cutoff = new Date(Date.now() - C.OFFLINE_AFTER_MINUTES * 60000);', title: 'Mốc: 2 phút trước', say: 'Thiết bị có <code>lastSeenAt</code> trước mốc này coi là mất kết nối (QT-10).' },
          { st: 'db', dir: 'di', file: JOB, find: "const bands = await Wearable.find({ status: 'ASSIGNED', lastSeenAt: { $lt: cutoff }, offlineNotified: { $ne: true } });", title: 'Tìm vòng tay im lặng, chưa báo', say: 'Điều kiện <code>offlineNotified ≠ true</code> giúp không báo lặp mỗi phút.', db: 'Đọc wearables' },
          { st: 'db', dir: 'di', file: JOB, find: 'const r = await Wearable.updateOne({ _id: b._id, offlineNotified: { $ne: true } }, { offlineNotified: true });', title: 'Đánh dấu TRƯỚC rồi mới báo', say: 'Chỉ báo khi lệnh này thật sự sửa được document (<code>modifiedCount</code>), nên hai lượt chạy chồng nhau cũng chỉ báo 1 lần.', db: 'wearables: offlineNotified = true' },
          { st: 'db', dir: 'di', file: S_NOTI, find: "await Notification.insertMany(userIds.map((userId) => ({ userId, type, refId, title: 'ElderCare', content })));", title: 'Lưu thông báo cho người thân', say: 'Dòng này hiện ở màn Thông báo (F20) của người thân, có tên người già.', db: 'notifications + { userId, type: "DEVICE_OFFLINE", refId: <elderId>, content: "Vòng tay của Nguyễn Thị Hoa đã mất kết nối." }' },
          { st: 'db', dir: 'di', file: S_NOTI, find: 'const bad = await push.send(users.flatMap((u) => u.fcmTokens), { type, id: refId, body });', title: 'Gửi push tới mọi máy của người thân', say: 'Câu trên màn khóa chung chung "Một thiết bị đã mất kết nối." (không lộ tên). Chạm vào mở F06 của người già.' },
          { st: 'db', dir: 'di', file: JOB, find: "const elders = await Elder.find({ status: 'ACTIVE', 'device.lastSeenAt': { $lt: cutoff }, 'device.offlineNotified': { $ne: true } });", title: 'Làm tương tự với máy người già', say: '<code>device.lastSeenAt</code> do <code>checkDevice</code> cập nhật mỗi khi máy người già gọi API (ít nhất mỗi 60 giây nhờ <code>GET /device/me</code>).', db: 'Đọc elders → device.offlineNotified = true → notify "Điện thoại của … đã mất kết nối."' },
          { st: 'svc', dir: 'di', file: S_CAM, find: 'const online = await imou.isOnline(cam.serial).catch(() => null);', title: 'Camera Imou: hỏi cloud Imou', say: 'Cùng lượt 60 giây, backend hỏi cloud Imou camera có online không. (Camera RTSP do dịch vụ AI báo qua <code>PUT /internal/cameras/:id/status</code>.)' },
          { st: 'db', dir: 'di', file: S_CAM, find: "if (status === 'OFFLINE') await notifications.notify([elder.familyId], 'DEVICE_OFFLINE', elder._id, { elderId: elder._id, device: `Camera \"${cam.name}\"` });", title: 'Camera vừa chuyển sang OFFLINE → báo', say: 'Chỉ báo khi trạng thái thật sự đổi. Đồng thời bắn Socket.IO để dòng C04 của nhân viên đổi màu ngay.', db: 'cameras: status = "OFFLINE", statusChangedAt · notifications + DEVICE_OFFLINE' },
          { st: 'svc', dir: 've', file: S_ELD, find: "return lastSeenAt && lastSeenAt.getTime() > limit ? 'ONLINE' : 'OFFLINE';", title: 'Hiển thị: tính lúc đọc', say: 'Trạng thái trả cho F06 / C04 không lưu sẵn mà tính từ <code>lastSeenAt</code> mỗi lần đọc — luôn đúng, không cần job cập nhật.' },
          { st: 'app', dir: 've', scr: 'F06', file: F06, find: "if (elder['device'] != null && elder['device']['state'] != 'ONLINE') 'Máy người cao tuổi mất kết nối',", title: 'F06 hiện "Cần kiểm tra"', say: 'F06 gom các vấn đề thành một bảng vàng: máy mất kết nối, vòng mất kết nối, pin < 20%, camera mất kết nối hoặc bị từ chối.' },
          { st: 'db', dir: 've', file: S_HR, find: 'const set = { battery: last.battery, worn: last.worn, lastSeenAt: last.time, offlineNotified: false };', title: 'Vòng gửi lại → mở khóa báo', say: 'Lần đầu có dữ liệu trở lại, <code>offlineNotified</code> về <code>false</code>; lần mất kết nối sau sẽ được báo tiếp.', db: 'wearables: lastSeenAt = mới, offlineNotified = false' },
        ],
      },
    ],
  },

  // ======================================================================= FR-34
  {
    id: 'nga-vong-tay', fr: 'FR-34', name: 'Ngã & SOS từ vòng tay',
    intro: 'Phần firmware của vòng (cũng do bạn làm). Gia tốc kế MPU6050 phát hiện ngã ngay trên vòng; chỉ báo khi vòng đang đeo (D-60). Tín hiệu đi cùng đường Bluetooth, máy người già lấy GPS rồi gọi <code>POST /device/sos</code> với <code>cause = FALL</code>.',
    screens: {
      BAND: { who: 'Vòng tay', title: 'Vòng tay EC-0001', lines: ['MPU6050: gia tốc 50 lần/giây', 'Giữ nút 3 giây = SOS', 'Bấm nhanh 5 lần = tắt vòng'], btns: ['Nút SOS'] },
      E04: { who: 'Máy người già', title: 'E04 · Trợ giúp', lines: ['Phát hiện ngã — đã báo trung tâm', '(đọc bằng giọng nói)'], btns: [] },
    },
    flows: [
      {
        name: 'Vòng phát hiện ngã → sự cố WEARABLE_FALL',
        end: 'fall.step() thấy ngã + vòng đang đeo → notify đặc tính fall = 1 → BandService _alert("FALL") → triggerSos: lấy GPS ≤ 10 giây → POST /device/sos {location, cause: FALL} → cần Advanced → incidentsService.raise(WEARABLE_FALL) → mở E04.',
        steps: [
          { st: 'band', dir: 'di', scr: 'BAND', file: FW, find: 'if (fall.step(a, now) && !cooling) {', title: 'Vòng đọc gia tốc 50 lần / giây', say: 'Thuật toán trong <code>fall.h</code> nhận độ lớn gia tốc (đơn vị g). Sau mỗi lần báo, nghỉ 30 giây mới xét tiếp.' },
          { st: 'band', dir: 'di', scr: 'BAND', file: FW, find: 'bool wornRecently = worn || (lastWornAt && millis() - lastWornAt <= FALL_WORN_GRACE);', title: 'Chỉ báo khi đang đeo (hoặc vừa đeo 10 giây trước)', say: 'Tháo vòng thả xuống giường thì không báo nhầm. Vòng bị lệch khỏi da lúc ngã vẫn báo nhờ 10 giây ân hạn.' },
          { st: 'band', dir: 'di', scr: 'BAND', file: FW, find: 'notify8(fallChr, 1);', title: 'Gửi 1 byte qua đặc tính fall', say: 'Đặc tính riêng của ElderCare (UUID 4ec10006-…). Nút SOS trên vòng dùng đặc tính sos (4ec10005-…) theo cách y hệt.', data: 'BLE notify 4ec10006:  [0x01]' },
          { st: 'app', dir: 'di', file: BAND, find: "listen(_fallChar, (v) => v[0] == 1 ? _alert('FALL') : null);", title: 'Máy người già nhận → _alert("FALL")', say: 'Chạy cả khi tắt màn hình nhờ dịch vụ nền.' },
          { st: 'app', dir: 'di', file: SOS, find: "return {'lat': p.latitude, 'lng': p.longitude, 'accuracyM': p.accuracy, 'at': p.timestamp.toUtc().toIso8601String()};", title: 'Lấy vị trí GPS (chờ tối đa 10 giây)', say: 'Không có quyền hoặc không lấy được thì gửi không vị trí.' },
          { st: 'app', dir: 'di', file: SOS, find: "final data = await callApi('POST', '/device/sos', {'location': location, 'cause': cause});", title: 'POST /device/sos', say: 'Mất mạng thì thử lại mỗi 10 giây tới khi gửi được.', data: 'POST /api/v1/device/sos   (X-Device-Key)\n{ "location": { "lat": 10.7769, "lng": 106.7009, "accuracyM": 15, "at": "2026-12-19T03:20:00Z" },\n  "cause": "FALL" }' },
          checkDevice,
          { st: 'svc', dir: 'di', file: S_DEV, find: "if (!plan || plan.tier !== 'ADVANCED') throw new AppError('PLAN_REQUIRED');", title: 'Ngã qua vòng cần gói Advanced', say: 'Không có → <code>PLAN_REQUIRED</code>, máy người già bỏ qua, không mở E04.' },
          { st: 'db', dir: 'di', file: S_DEV, find: "const { incident, noPlan } = await incidentsService.raise(elder._id, cause === 'FALL' ? 'WEARABLE_FALL' : 'SOS', { location: loc });", title: 'Tạo (hoặc gộp) sự cố nguồn WEARABLE_FALL', say: 'Đã có sự cố mở thì gộp thêm nguồn (QT-05), cập nhật vị trí. Nhân viên theo dõi nhận cảnh báo trên CMS.', db: 'incidents + { elderId, sources: [{ source: "WEARABLE_FALL" }], location: { lat, lng, … }, status: "NEW" }' },
          { st: 'app', dir: 've', scr: 'E04', file: BAND, find: 'if (!HelpScreen.isOpen) navigatorKey.currentState?.push(MaterialPageRoute(builder: (_) => const HelpScreen()));', title: 'Mở E04 "Phát hiện ngã — đã báo trung tâm"', say: 'App được đưa lên trước màn hình và đọc câu thông báo. Người già bấm <b>Tôi ổn</b> ở E03 để tự hủy nếu báo nhầm.' },
        ],
      },
    ],
  },
];

// ---------------------------------------------------------------- Bảng tra nhanh: nút → file → API → DB
const lookup = [
  ['Thêm → Lưu hồ sơ', 'F05 · f05_elder_form_screen.dart', 'POST /elders', 'elders.service create()', 'elders: thêm document'],
  ['Lưu thay đổi (sửa hồ sơ)', 'F05', 'PUT /elders/:id', 'elders.service update()', 'elders: sửa'],
  ['Xóa hồ sơ người cao tuổi', 'F05', 'DELETE /elders/:id', 'elders.service remove()', 'elders.status = DELETED; xóa cameras, medical_records; wearables → IN_STOCK'],
  ['Mở trang người già', 'F06 · f06_elder_screen.dart', 'GET /elders/:id', 'elders.service get()', 'đọc elders, subscriptions, cameras, wearables, incidents'],
  ['Thêm lần khám → Lưu kết quả khám', 'F09 · f09_medical_record_form_screen.dart', 'POST /elders/:id/medical-records (multipart)', 'medicalRecords.service create()', 'Cloudinary + medical_records'],
  ['Xóa lần khám', 'F09', 'DELETE /medical-records/:id', 'medicalRecords.service remove()', 'medical_records: xóa; Cloudinary: xóa tệp'],
  ['Máy người cao tuổi · Chạm để gắn máy', 'F07 · f07_pair_code_screen.dart', 'POST /elders/:id/pair-code', 'elders.service createPairCode()', 'elders.pairCodeHash, pairCodeExpiresAt'],
  ['(máy người già quét QR)', 'E01 · e01_pair_screen.dart', 'POST /device/pair', 'device.service pair()', 'elders.device.keyHash; xóa pairCodeHash'],
  ['(F07 tự hỏi mỗi 2 giây)', 'F07', 'GET /elders/:id/pair-status?since=', 'elders.service pairStatus()', 'đọc elders.device.pairedAt'],
  ['Gỡ máy', 'F06', 'DELETE /elders/:id/device', 'elders.service unpairDevice()', 'elders.device = null'],
  ['Xong (E02) → E03', 'E03 · e03_elder_home.dart', 'PUT /device/push-token', 'device.service setPushToken()', 'elders.device.fcmToken'],
  ['Thêm camera → Lưu', 'F11 · f11_camera_form_screen.dart', 'POST /elders/:id/cameras', 'cameras.service create()', 'cameras (approval PENDING); Imou cloud'],
  ['Xóa (camera)', 'F11', 'DELETE /cameras/:id', 'cameras.service remove()', 'cameras: xóa; Imou: gỡ khỏi tài khoản'],
  ['Quét mã vòng / Nhập mã → Ghép', 'F13 · f13_wearable_screen.dart', 'POST /elders/:id/wearable', 'wearables.service pair()', 'wearables: IN_STOCK → ASSIGNED; wearable_events PAIR; push WEARABLE_CHANGED'],
  ['Gỡ vòng tay', 'F13', 'DELETE /elders/:id/wearable', 'wearables.service unpair()', 'wearables → IN_STOCK; wearable_events UNPAIR'],
  ['(máy người già mỗi 60 giây / khi có push)', 'E03', 'GET /device/me', 'device.service me()', 'đọc elders, wearables (wearableCode)'],
  ['(vòng tay → máy người già mỗi 1 giây)', 'band_service.dart', 'POST /device/heart-rate', 'heartRate.service ingest()', 'heart_rate_readings; wearables pin/đeo/lastSeenAt; có thể incidents'],
  ['Nhịp tim (F06) → F14', 'F14 · f14_heart_rate_screen.dart', 'GET /elders/:id/heart-rate/latest', 'heartRate.service latest()', 'đọc heart_rate_readings (1 bản)'],
  ['1 giờ / 24 giờ / 7 ngày', 'F14, C05', 'GET /elders/:id/heart-rate?range=', 'heartRate.service series()', 'aggregate heart_rate_readings'],
  ['(không có nút — chạy nền)', 'jobs/deviceMonitor.js', '—', 'checkOnce() mỗi 60 giây', 'wearables / elders.device offlineNotified; notifications'],
  ['(vòng phát hiện ngã / giữ nút SOS)', 'band_service.dart, sos.dart', 'POST /device/sos', 'device.service sos()', 'incidents (WEARABLE_FALL / SOS)'],
];

// ---------------------------------------------------------------- Kho dữ liệu
const collections = [
  { name: 'elders', where: 'MongoDB · models/Elder.model.js', what: 'Hồ sơ người già + máy người già đã gắn.', fields: [
    ['fullName, dob, gender, address, phone, note, bloodType', 'chữ thường, đọc được'],
    ['idNumberEnc, conditions, otherCondition, familyHistory, treatment', 'đã mã hóa AES-256-GCM (dạng v1:iv:tag:bản mã)'],
    ['familyId', 'người thân quản lý — gốc của mọi kiểm quyền'],
    ['assignedTo', 'nhân viên theo dõi được giao (Admin giao, Phần 1)'],
    ['pairCodeHash, pairCodeExpiresAt', 'SHA-256 của mã QR + hạn 5 phút; quét xong thì xóa'],
    ['device { keyHash, fcmToken, pairedAt, lastSeenAt, offlineNotified }', 'máy người già; keyHash = SHA-256 của khóa thiết bị; null = chưa gắn'],
    ['status, deletedAt', 'ACTIVE / DELETED (xóa mềm)'],
  ], by: 'FR-10 ghi · FR-12 ghi device · FR-33 đọc lastSeenAt' },
  { name: 'medical_records', where: 'MongoDB · models/MedicalRecord.model.js', what: 'Mỗi document = một lần khám (Mẫu số 03).', fields: [
    ['elderId', 'thuộc người già nào'],
    ['recordDate', 'ngày khám'],
    ['exam', 'mọi kết quả khám gom thành JSON rồi mã hóa thành 1 chuỗi'],
    ['file { publicId, resourceType, format, bytes, originalName }', 'chỉ là "địa chỉ" ảnh trên Cloudinary, không chứa ảnh'],
    ['createdBy', 'người thân đã nhập'],
  ], by: 'FR-11 ghi · C05 / C07 đọc' },
  { name: 'cameras', where: 'MongoDB · models/Camera.model.js', what: 'Camera tại nhà người già.', fields: [
    ['provider', 'RTSP hoặc IMOU'],
    ['serial', 'số in trên tem, unique toàn hệ thống'],
    ['name, roomLocation, enabled', 'tên, phòng, bật giám sát'],
    ['rtspUrl', 'đã mã hóa; không bao giờ trả ra API'],
    ['status, statusChangedAt, lastSeenAt', 'ONLINE / OFFLINE do AI hoặc cloud Imou báo'],
    ['approval, rejectReason', 'PENDING / APPROVED / REJECTED (Admin duyệt)'],
  ], by: 'FR-13 ghi · FR-33 cập nhật status' },
  { name: 'wearables', where: 'MongoDB · models/Wearable.model.js', what: 'Kho vòng tay. Admin nhập kho, người thân ghép.', fields: [
    ['code', 'mã trên hộp = tên quảng bá Bluetooth, unique'],
    ['status, elderId', 'IN_STOCK → ASSIGNED (+ elderId) …'],
    ['battery, worn, lastSeenAt', 'cập nhật mỗi lần máy người già gửi nhịp tim'],
    ['offlineNotified, lowBatteryNotifiedAt', 'chống báo lặp'],
  ], by: 'FR-14 ghi · FR-31 cập nhật · FR-33 đọc' },
  { name: 'wearable_events', where: 'MongoDB · models/WearableEvent.model.js', what: 'Nhật ký đổi trạng thái của từng vòng. Chỉ thêm, không sửa.', fields: [
    ['wearableId, action', 'PAIR, UNPAIR, …'],
    ['fromStatus, toStatus, elderId, reason, by', 'từ đâu sang đâu, ai làm, vì sao'],
  ], by: 'FR-14 thêm dòng' },
  { name: 'heart_rate_readings', where: 'MongoDB time-series · models/HeartRateReading.model.js', what: 'Mỗi giây 1 bản ghi khi đang đeo. Tự xóa sau 30 ngày.', fields: [
    ['time', 'thời điểm đo thật (gửi bù vẫn giữ)'],
    ['meta { elderId, wearableId }', 'metaField của time-series'],
    ['bpm', 'nhịp tim, chỉ lưu khi đang đeo'],
    ['spo2', 'chỉ để hiển thị, không dùng phát hiện (D-56)'],
  ], by: 'FR-31 ghi · FR-42 đọc' },
  { name: 'notifications', where: 'MongoDB · models/Notification.model.js', what: 'Thông báo của người thân (máy người già chỉ nhận push, không lưu).', fields: [
    ['userId, type, refId', 'gửi ai, loại (DEVICE_OFFLINE, WEARABLE_LOW_BATTERY…), id liên quan'],
    ['content, readAt', 'câu hiển thị ở F20, đã đọc chưa'],
  ], by: 'FR-31 (pin yếu), FR-33 (mất kết nối) ghi' },
  { name: 'Ngoài MongoDB', where: '', what: 'Những chỗ khác dữ liệu đi qua.', fields: [
    ['Cloudinary', 'ảnh / PDF giấy khám, chế độ authenticated, chỉ tải qua link có chữ ký 60 phút'],
    ['Imou Open Platform', 'gắn camera Imou vào tài khoản ElderCare, hỏi online, lấy link xem'],
    ['Firebase Cloud Messaging', 'chuyển push từ backend tới điện thoại'],
    ['flutter_secure_storage (trên điện thoại)', 'token đăng nhập người thân; deviceKey của máy người già'],
    ['RAM máy người già', 'hàng đợi nhịp tim ≤ 3600 bản khi mất mạng'],
  ], by: '' },
];

// ---------------------------------------------------------------- Câu hội đồng hay hỏi
const faq = [
  ['Tại sao database chỉ lưu bản băm của mã QR và khóa thiết bị?', 'Băm SHA-256 là một chiều: từ bản băm không suy ra được mã gốc. Nếu database bị lộ, kẻ xấu cũng không có mã để gắn máy lạ hay giả làm máy người già. Khi kiểm, backend băm cái máy gửi lên rồi so (<code>device.service.js</code>, hàm <code>checkDevice</code> và <code>pair</code>).'],
  ['Băm và mã hóa khác nhau thế nào, sao chỗ này băm chỗ kia mã hóa?', 'Băm không lấy lại được bản gốc — dùng cho thứ chỉ cần so khớp (mã QR, khóa thiết bị). Mã hóa AES lấy lại được bằng khóa — dùng cho thứ phải hiển thị lại (CCCD, tiền sử bệnh, kết quả khám, địa chỉ RTSP). Khóa AES nằm ở biến môi trường <code>FIELD_ENC_KEY</code>, không nằm trong code hay database.'],
  ['Máy người già không đăng nhập thì backend biết nó là ai bằng cách nào?', 'Khi quét QR, backend cấp một khóa thiết bị 32 byte ngẫu nhiên. Máy cất khóa trong <code>flutter_secure_storage</code> và gửi kèm header <code>X-Device-Key</code> ở mọi API <code>/device/*</code>. Backend băm khóa rồi tìm trong <code>elders.device.keyHash</code>.'],
  ['Hai máy cùng quét một mã QR thì sao?', 'Backend tìm mã và xóa mã trong cùng một lệnh <code>findOneAndUpdate</code> (thao tác nguyên tử của MongoDB). Máy đến trước được, máy sau không còn tìm thấy mã → <code>PAIR_CODE_INVALID</code>.'],
  ['F07 làm sao biết máy người già đã quét?', 'Polling: cứ 2 giây F07 gọi <code>GET /elders/:id/pair-status?since=…</code>. Backend so <code>device.pairedAt</code> với thời điểm tạo mã. Đơn giản, không cần socket cho app.'],
  ['Máy người già tìm đúng vòng tay bằng cách nào?', 'Vòng quảng bá Bluetooth với tên = mã vòng (ví dụ EC-0001), trùng <code>wearables.code</code>. Máy người già lấy mã từ <code>GET /device/me</code>, quét theo tên, nối xong đọc lại đặc tính mã (UUID 4ec10002-…) cho chắc, sai thì ngắt.'],
  ['Vì sao ghép vòng xong máy người già nối gần như ngay, không chờ 60 giây?', 'Backend gửi push <code>WEARABLE_CHANGED</code> qua Firebase tới <code>elders.device.fcmToken</code>. E03 nhận push bất kỳ là gọi lại <code>GET /device/me</code> ngay.'],
  ['Nhịp tim gửi lên bao lâu một lần, có tốn không?', 'Mỗi 1 giây (CFG-04) một bản ghi nhỏ (~100 byte). Lưu vào time-series collection của MongoDB — loại collection tối ưu cho dữ liệu theo thời gian, nén tốt, tự xóa sau 30 ngày (TTL). Biểu đồ gộp bằng aggregation nên app chỉ nhận vài trăm điểm.'],
  ['Phát hiện nhịp tim bất thường dựa trên gì? Có dùng AI không?', 'Không dùng AI. Quy tắc ngưỡng ở backend: trong 2 phút gần nhất có ít nhất 6 bản ghi đang đeo và <b>tất cả</b> đều > 130 hoặc đều < 45 thì tạo sự cố. Chỉ cần một bản bình thường là không báo — chống báo nhầm do nhiễu. Hàm <code>isAbnormal</code> trong <code>heartRate.service.js</code>.'],
  ['Mất mạng thì nhịp tim có mất không?', 'Không, trong giới hạn 1 giờ. Máy người già giữ hàng đợi tối đa 3600 bản trong RAM, có mạng lại thì mỗi giây gửi bù 300 bản kèm thời điểm đo thật. Backend sắp theo thời gian nên biểu đồ vẫn đúng.'],
  ['Làm sao biết thiết bị mất kết nối, khi thiết bị đã tắt thì nó đâu báo được?', 'Mỗi lần thiết bị gửi dữ liệu thì cập nhật <code>lastSeenAt</code>. Job <code>deviceMonitor</code> chạy mỗi 60 giây tìm thiết bị có <code>lastSeenAt</code> quá 2 phút. Cờ <code>offlineNotified</code> đảm bảo mỗi lần mất kết nối chỉ báo 1 lần.'],
  ['Người thân A có xem được người già của người thân B không?', 'Không. Mọi API có id người già đều qua <code>canAccessElder</code> (<code>utils/access.js</code>): người thân chỉ qua nếu <code>elder.familyId</code> là mình; nhân viên theo dõi chỉ qua nếu được giao hoặc người già chưa giao. Sai → <code>FORBIDDEN</code>.'],
  ['Ảnh giấy khám lưu ở đâu, có ai mở được link không?', 'Trên Cloudinary, chế độ <code>authenticated</code>. Database chỉ giữ <code>publicId</code>. Mỗi lần xem, backend tạo link có chữ ký hết hạn sau 60 phút, link cũ tự vô hiệu.'],
  ['Tại sao camera mới phải chờ duyệt?', 'Để Admin kiểm tra camera hợp lệ trước khi AI phân tích và nhân viên xem hình. Camera <code>PENDING</code> / <code>REJECTED</code> không được khai trên MediaMTX, không nằm trong danh sách AI lấy về, xem trực tiếp bị <code>CAMERA_NOT_APPROVED</code>.'],
  ['Vòng tay đo nhịp tim thế nào?', 'Cảm biến MAX30102 chiếu ánh sáng đỏ và hồng ngoại qua da, đo lượng ánh sáng dội lại thay đổi theo nhịp đập. Firmware dùng thuật toán của Maxim trên 100 mẫu (4 giây), tính lại mỗi giây, lấy số giữa của 9 lần gần nhất cho ổn định, rồi gửi qua đặc tính Heart Rate chuẩn (0x2A37).'],
];

module.exports = { features, lookup, collections, faq };
