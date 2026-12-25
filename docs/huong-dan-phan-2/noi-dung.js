// Nội dung trang "Hướng dẫn phần 2". Sửa ở đây rồi chạy:  node docs/huong-dan-phan-2/build.js
// b(ở đâu, file, đoạn chữ cần tìm, tiêu đề, giải thích, { truoc, sau, db, loi })
//   ở đâu: app (điện thoại / CMS) · api (cửa vào máy chủ) · svc (nghiệp vụ) · db (database) · band (vòng tay)
//   đoạn chữ cần tìm phải có ở ĐÚNG 1 dòng của file; build.js tự tìm số dòng, sai thì báo lỗi.
//   truoc / sau: hiện thêm mấy dòng phía trên / phía dưới.
const cu = require('./man-cu.js');

const L = 'apps/mobile/lib/';
const S = 'backend/src/';
const F = {
  main: L + 'main.dart', api: L + 'shared/api_client.dart', push: L + 'shared/push.dart',
  f04: L + 'family_mode/f04_family_home.dart', f05: L + 'family_mode/f05_elder_form_screen.dart', f06: L + 'family_mode/f06_elder_screen.dart',
  f07: L + 'family_mode/f07_pair_code_screen.dart', f08: L + 'family_mode/f08_medical_records_screen.dart', f09: L + 'family_mode/f09_medical_record_form_screen.dart',
  f13: L + 'family_mode/f13_wearable_screen.dart', f14: L + 'family_mode/f14_heart_rate_screen.dart',
  f24: L + 'family_mode/f24_medications_screen.dart', f25: L + 'family_mode/f25_medication_form_screen.dart', f26: L + 'family_mode/f26_medication_logs_screen.dart',
  e01: L + 'elder_mode/e01_pair_screen.dart', e02: L + 'elder_mode/e02_permissions_screen.dart', e03: L + 'elder_mode/e03_elder_home.dart', e05: L + 'elder_mode/e05_medications_today_screen.dart', band: L + 'elder_mode/band_service.dart',
  c21: 'cms/src/pages/monitor/C21MedicationsPage.jsx', capp: 'cms/src/App.jsx',
  app: S + 'app.js', server: S + 'server.js', loi: S + 'utils/errors.js', quyen: S + 'utils/access.js', kiem: S + 'utils/validators.js', mahoa: S + 'utils/crypto.js',
  rEld: S + 'routes/elders.routes.js', rMed: S + 'routes/medications.routes.js', rDev: S + 'routes/device.routes.js', rMon: S + 'routes/monitor.routes.js', rRec: S + 'routes/medicalRecords.routes.js',
  cMed: S + 'controllers/medications.controller.js', sMed: S + 'services/medications.service.js', job: S + 'jobs/medicationReminder.js', mon: S + 'jobs/deviceMonitor.js',
  sEld: S + 'services/elders.service.js', sRec: S + 'services/medicalRecords.service.js', sDev: S + 'services/device.service.js', sBand: S + 'services/wearables.service.js', sHr: S + 'services/heartRate.service.js',
  noti: S + 'services/notifications.service.js', hang: S + 'config/constants.js',
  mMed: S + 'models/Medication.model.js', mLog: S + 'models/MedicationLog.model.js', mEld: S + 'models/Elder.model.js', mRec: S + 'models/MedicalRecord.model.js', mBand: S + 'models/Wearable.model.js', mHr: S + 'models/HeartRateReading.model.js',
};
const b = (st, file, find, title, say, o = {}) => ({ st, file, find, title, say, ...o });

// ---------- Nền tảng: đường đi chung của mọi nút bấm ----------
const nen = [
  b('app', F.f25, 'Future<void> save() async {', 'Màn hình: hàm của cái nút', 'Mỗi nút gắn với một hàm. Nút <b>Lưu</b> ở F25 gắn với hàm <code>save()</code>. Hàm này gom dữ liệu trên màn rồi gọi máy chủ. Muốn biết nút làm gì: tìm chữ trên nút, nhìn <code>onPressed</code> xem nó gọi hàm nào.', { truoc: 0, sau: 6 }),
  b('app', F.api, 'Future<dynamic> callApi(String method', 'callApi: người đưa thư', 'Mọi màn hình đều gửi thư qua đúng một hàm này. Nó dán thêm “thẻ ra vào” (token đăng nhập, hoặc khóa của máy người già) rồi gửi đi và chờ trả lời.', { truoc: 2, sau: 9 }),
  b('api', F.app, "app.use('/api/v1/medications'", 'app.js: quầy lễ tân', 'Máy chủ nhìn phần đầu của địa chỉ để biết chuyển thư cho file route nào. <code>/medications</code> thì chuyển cho <code>medications.routes.js</code>.', { truoc: 2, sau: 2 }),
  b('api', F.rMed, "router.post('/:id/stop'", 'Route: bảng chỉ đường', 'File route chỉ ghi “địa chỉ này → hàm này”, không có tính toán gì. <code>:id</code> là chỗ trống, app điền id thật vào.', { truoc: 1, sau: 0 }),
  b('api', F.cMed, 'async function create(req, res) {', 'Controller: bảo vệ ở cửa', 'Luôn làm đúng 3 việc: <b>1)</b> hỏi “bạn là ai?” bằng <code>checkLogin</code>, <b>2)</b> nhờ service làm việc, <b>3)</b> trả kết quả về trong <code>{ data }</code>.', { truoc: 0, sau: 3 }),
  b('svc', F.sMed, 'async function create(user, elderId, form) {', 'Service: người làm việc thật', 'Mọi quy định nằm ở đây: ai được làm, dữ liệu có đúng không, tính toán ra sao. Thầy hỏi “chỗ nào kiểm tra…?” thì gần như luôn trả lời ở file service.', { truoc: 1, sau: 8 }),
  b('db', F.mMed, 'const medicationSchema = new mongoose.Schema(', 'Model: khuôn của ngăn tủ', 'Model khai một dòng dữ liệu có những ô nào, ô nào bắt buộc. Service gọi <code>Medication.create()</code>, <code>.find()</code>… để ghi và đọc database MongoDB.', { truoc: 0, sau: 13 }),
  b('app', F.f24, 'medications = result;', 'setState: vẽ lại màn hình', 'Có kết quả rồi thì cất vào biến, bọc trong <code>setState()</code>. Flutter thấy <code>setState</code> là vẽ lại màn với dữ liệu mới.', { truoc: 4, sau: 4 }),
];

// ---------- Nhắc uống thuốc ----------
const thuoc = [
  {
    id: 'danh-sach-thuoc', name: 'Danh sách thuốc', man: 'F24',
    tom: 'Người thân xem ông bà đang uống thuốc gì, mấy giờ. Từ đây mở form thêm, sửa, ngừng thuốc và lịch sử uống.',
    nut: [
      ['Dòng “Thuốc” ở F06', F.f06, 'MedicationsScreen(elderId: widget.elderId)', 'không gọi, chỉ mở F24', null, null, '—'],
      ['(vừa mở màn)', F.f24, 'Future<void> loadMedications() async {', 'GET /elders/:id/medications', F.sMed, 'async function list(user, elderId) {', 'đọc medications'],
      ['Thêm thuốc', F.f24, 'onPressed: () => openForm(null),', 'không gọi, mở F25, form trống', null, null, '—'],
      ['Chạm vào một thuốc', F.f24, 'onTap: active ? () => openForm(medication) : null', 'không gọi, mở F25, form điền sẵn', null, null, '—'],
      ['Ngừng thuốc', F.f24, 'onPressed: () => stopMedication(medication),', 'POST /medications/:id/stop', F.sMed, 'async function stop(user, medicationId) {', 'medications: active = false; medication_logs: xóa liều PENDING'],
      ['Lịch sử uống', F.f24, 'TextButton(onPressed: openHistory', 'không gọi, mở F26', null, null, '—'],
    ],
    flows: [
      { name: 'Mở F24: chuyện gì xảy ra', steps: [
        b('app', F.f06, 'MedicationsScreen(elderId: widget.elderId)', 'F06: chạm dòng “Thuốc”', 'Ở trang người già, nhóm “Khác”, chạm <b>Thuốc</b>. App mở F24 và đưa theo <code>elderId</code>: id của ông bà đang xem.', { truoc: 4, sau: 1 }),
        b('app', F.f24, 'void initState() {', 'Vừa mở là tự tải', '<code>initState()</code> chạy đúng một lần khi màn vừa mở. Nó gọi <code>loadMedications()</code> nên không cần bấm gì.', { truoc: 1, sau: 3 }),
        b('app', F.f24, "await callApi('GET', '/elders/${widget.elderId}/medications')", 'Hỏi máy chủ danh sách thuốc', '<code>GET</code> nghĩa là xin xem, không thay đổi gì. <code>await</code> = chờ trả lời xong mới chạy dòng sau, trong lúc chờ màn hiện vòng xoay.', { truoc: 2, sau: 7 }),
        b('api', F.rEld, "router.get('/:id/medications'", 'Route #94', 'Địa chỉ bắt đầu bằng <code>/elders</code> nên nằm trong <code>elders.routes.js</code>, không phải <code>medications.routes.js</code>. Chỗ này hay bị tìm nhầm.', { truoc: 1, sau: 0 }),
        b('svc', F.sMed, 'async function list(user, elderId) {', 'Kiểm quyền rồi mới đọc', '<code>canAccessElder</code> kiểm ông bà này có đúng do người đang gọi quản lý không. Không đúng thì dừng luôn với lỗi <code>FORBIDDEN</code>.', { truoc: 1, sau: 5 }),
        b('db', F.sMed, 'Medication.find({ elderId: elder._id }).sort(', 'Đọc bảng medications', 'Lấy mọi thuốc của ông bà này. <code>active: -1</code> đẩy thuốc đang uống lên trên, <code>createdAt: -1</code> đẩy thuốc mới thêm lên trên.', { truoc: 1, sau: 1, db: 'Đọc medications theo elderId' }),
        b('svc', F.sMed, 'function toMedication(medication) {', 'Chọn các trường trả về cho app', 'Đổi một dòng trong database thành gói dữ liệu app cần. <code>|| null</code> nghĩa là không có thì trả <code>null</code>.', { truoc: 0, sau: 13 }),
        b('app', F.f24, 'Widget buildBody() {', 'Vẽ danh sách lên màn hình', 'Đang tải → vòng xoay. Có lỗi → khung lỗi và nút Thử lại. Xong → mỗi thuốc một thẻ.', { truoc: 1, sau: 15 }),
      ] },
      { name: 'Bấm “Ngừng thuốc”', steps: [
        b('app', F.f24, 'Future<void> stopMedication(', 'Hỏi lại cho chắc', 'Mở hộp thoại hỏi. Bấm <b>Hủy</b> hoặc chạm ra ngoài thì <code>agreed</code> không phải <code>true</code> nên dừng, không gọi máy chủ.', { truoc: 1, sau: 13 }),
        b('api', F.rMed, "router.post('/:id/stop'", 'Route #97', 'Lần này địa chỉ bắt đầu bằng <code>/medications</code> nên vào <code>medications.routes.js</code>.', { truoc: 1, sau: 0 }),
        b('svc', F.sMed, 'async function findMyMedication(user, medicationId) {', 'Thuốc này có phải của nhà mình không', 'Phải là người thân, thuốc phải tồn tại, và ông bà dùng thuốc đó phải do mình quản lý. Sai một điều là dừng.', { truoc: 1, sau: 8 }),
        b('db', F.sMed, 'async function stop(user, medicationId) {', 'Đặt active = false, không xóa', 'Thuốc vẫn nằm trong database để giữ lịch sử, chỉ đổi <code>active</code> thành <code>false</code>. Sau đó xóa các liều đang chờ uống, nếu không 30 phút sau máy sẽ báo “bỏ liều” nhầm.', { truoc: 1, sau: 8, db: 'medications:      active: true → false\nmedication_logs:  xóa các dòng PENDING của thuốc này\n                  (dòng TAKEN, MISSED giữ nguyên)' }),
        b('app', F.f24, "showToast(context, 'Đã ngừng thuốc', success: true);", 'Báo xong và tải lại', 'Danh sách tải lại, thuốc chuyển xuống dưới và có chữ “Đã ngừng”.', { truoc: 2, sau: 5 }),
      ] },
    ],
    hoi: [
      ['Ngừng thuốc sao không xóa luôn khỏi database?', 'Xóa thì mất luôn mối liên hệ với lịch sử đã uống. Đặt <code>active = false</code> thì máy không nhắc nữa mà người thân vẫn xem lại được.'],
      ['Chữ “Đã hết ngày uống” lấy ở đâu ra, có lưu trong database không?', 'Không lưu. F24 tự so ngày kết thúc với hôm nay trong hàm <code>isFinished()</code>. Máy chủ cũng tự bỏ qua thuốc hết ngày trong <code>findMedicationsOn()</code>.'],
      ['Sao không chụp được màn hình F24?', 'Màn dùng <code>SecureScreen</code>. Tên thuốc cho biết bệnh nên được coi là dữ liệu sức khỏe.'],
    ],
  },
  {
    id: 'form-thuoc', name: 'Thêm và sửa thuốc', man: 'F25',
    tom: 'Form nhập tên thuốc, liều, giờ uống, ngày uống. Một màn dùng cho cả thêm mới và sửa.',
    nut: [
      ['+ Thêm giờ', F.f25, "ActionChip(label: const Text('+ Thêm giờ')", 'không gọi', null, null, 'chỉ đổi biến times trên màn'],
      ['Dấu x cạnh giờ', F.f25, 'onDeleted: () => removeTime(time),', 'không gọi', null, null, 'chỉ đổi biến times'],
      ['Ô ngày bắt đầu / kết thúc', F.f25, 'Future<DateTime?> openCalendar(', 'không gọi', null, null, 'chỉ đổi startDate, endDate'],
      ['Lưu (thêm mới)', F.f25, "await callApi('POST', '/elders/${widget.elderId}/medications', data);", 'POST /elders/:id/medications', F.sMed, 'async function create(user, elderId, form) {', 'medications: thêm 1 dòng'],
      ['Lưu (sửa)', F.f25, "await callApi('PUT', '/medications/${widget.medication!['id']}', data);", 'PUT /medications/:id', F.sMed, 'async function update(user, medicationId, form) {', 'medications: sửa dòng đó'],
    ],
    flows: [
      { name: 'Thêm thuốc mới, bấm “Lưu”', steps: [
        b('app', F.f24, 'Future<void> openForm(Map<String, dynamic>? medication) async {', 'Mở form trống', 'Bấm <b>Thêm thuốc</b> gọi <code>openForm(null)</code>. <code>null</code> nghĩa là “không có thuốc nào để sửa”, vậy là thêm mới. Dòng cuối tải lại danh sách khi F25 đóng.', { truoc: 1, sau: 4 }),
        b('app', F.f25, 'Future<void> addTime() async {', 'Bấm “+ Thêm giờ”', 'Mở đồng hồ 24 giờ. Chọn xong đổi thành chữ như <code>"08:05"</code>, cho vào danh sách <code>times</code> rồi xếp lại. Giờ đã có rồi thì bỏ qua. Chưa gửi gì lên máy chủ.', { truoc: 0, sau: 26 }),
        b('app', F.f25, "// Bước 1: khóa nút \"Lưu\", xóa các câu lỗi cũ", 'Bấm “Lưu”: khóa nút', 'Đặt <code>saving = true</code> để nút bị khóa, tránh bấm hai lần tạo hai thuốc giống nhau.', { truoc: 1, sau: 5 }),
        b('app', F.f25, '// Bước 2: gom dữ liệu trong form', 'Gom các ô thành một gói', '<code>.trim()</code> bỏ khoảng trắng thừa ở hai đầu. Ngày kết thúc bỏ trống thì gửi <code>null</code>, nghĩa là uống lâu dài.', { truoc: 0, sau: 8 }),
        b('app', F.f25, "await callApi('POST', '/elders/${widget.elderId}/medications', data);", 'Gửi lên máy chủ', 'Không có thuốc cũ → <code>POST</code> (tạo mới). Có thuốc cũ → <code>PUT</code> (sửa).', { truoc: 2, sau: 3 }),
        b('api', F.rEld, '  medications.create,', 'Route #95 → controller', 'Chuyển tới <code>create</code> trong <code>medications.controller.js</code>. Controller kiểm đăng nhập rồi giao cho service.', { truoc: 4, sau: 1 }),
        b('svc', F.sMed, 'async function create(user, elderId, form) {', 'Service làm 4 việc theo thứ tự', '<b>1)</b> phải là người thân, <b>2)</b> phải là ông bà của mình, <b>3)</b> kiểm từng ô, <b>4)</b> lưu.', { truoc: 1, sau: 8 }),
        b('svc', F.sMed, 'function checkForm(form = {}) {', 'Kiểm từng ô', 'Ô nào sai thì ghi câu lỗi vào <code>errors</code>. Cuối cùng <code>throwIfInvalid</code> báo tất cả một lần, để người dùng sửa một lượt.', { truoc: 1, sau: 15 }),
        b('svc', F.sMed, 'function formToFields(form) {', 'Làm sạch trước khi lưu', '<code>.trim()</code> bỏ khoảng trắng thừa. Giờ uống xếp tăng dần.', { truoc: 1, sau: 12 }),
        b('db', F.sMed, 'const medication = await Medication.create({', 'Ghi vào bảng medications', 'Thêm một dòng mới. <code>createdBy</code> ghi lại ai đã thêm.', { truoc: 1, sau: 1, db: 'medications  + 1 dòng\n{\n  elderId:   id của bà Hoa,\n  name:      "Amlodipin 5 mg",\n  dose:      "1 viên",\n  note:      "Uống sau ăn",\n  times:     ["08:00", "20:00"],\n  startDate: "2026-12-24",\n  endDate:   null,         // uống lâu dài\n  active:    true,\n  createdBy: id của người thân\n}' }),
        b('app', F.f25, "// Bước 4: thành công → báo \"Đã lưu\" và quay về F24", 'Báo “Đã lưu”, đóng form', '<code>Navigator.pop</code> đóng F25. F24 đang chờ sẵn ở <code>openForm</code> nên tải lại danh sách ngay.', { truoc: 0, sau: 3 }),
      ] },
      { name: 'Sửa thuốc', steps: [
        b('app', F.f25, 'final old = widget.medication;', 'Điền sẵn dữ liệu cũ', 'F24 đưa thuốc sang qua <code>widget.medication</code>. <code>initState()</code> chép từng thứ vào ô nhập.', { truoc: 2, sau: 9 }),
        b('app', F.f25, "await callApi('PUT', '/medications/${widget.medication!['id']}', data);", 'Lưu bằng PUT', 'Cùng nút Lưu, cùng hàm <code>save()</code>, chỉ khác đường gửi.', { truoc: 3, sau: 1 }),
        b('svc', F.sMed, 'async function update(user, medicationId, form) {', 'Đã ngừng thì không cho sửa', 'Thuốc có <code>active = false</code> → lỗi <code>MEDICATION_STOPPED</code>. Còn lại kiểm form y như lúc thêm rồi lưu.', { truoc: 1, sau: 8, db: 'medications: sửa dòng đó, updatedAt = bây giờ' }),
      ] },
      { name: 'Lỗi: bỏ trống tên thuốc', steps: [
        b('svc', F.sMed, "errors.name = 'Tên thuốc bắt buộc, tối đa 100 ký tự'", 'Service ghi câu lỗi cho ô name', 'App không tự kiểm, máy chủ mới là nơi quyết định. Vì app có thể bị sửa, còn máy chủ thì không.', { truoc: 2, sau: 3, loi: true }),
        b('svc', F.kiem, 'function throwIfInvalid(results) {', 'Có lỗi thì ném ra', '<code>throw</code> nghĩa là dừng ngay tại đây. Các dòng lưu database phía sau không chạy.', { truoc: 0, sau: 5, loi: true }),
        b('api', F.app, 'if (err instanceof AppError) {', 'app.js: một chỗ duy nhất xử lý lỗi', 'Mọi lỗi của mọi API đều rơi về đây và được gói thành <code>{ error: { code, message, details } }</code>.', { truoc: 1, sau: 2, loi: true }),
        b('app', F.api, 'throw ApiError(err[\'code\'], err[\'message\'], err[\'details\']);', 'callApi đổi thành ApiError', 'App thấy có phần <code>error</code> nên ném <code>ApiError</code> cho màn hình bắt.', { truoc: 4, sau: 1, loi: true }),
        b('app', F.f25, 'void showFieldErrors(ApiError e) {', 'Chữ đỏ dưới đúng ô', '<code>e.fieldError(\'name\')</code> lấy câu lỗi của ô tên. Ô nhập có <code>errorText</code> khác <code>null</code> thì tự hiện chữ đỏ.', { truoc: 1, sau: 11, loi: true }),
      ] },
    ],
    hoi: [
      ['Dữ liệu sức khỏe có được mã hóa trong database không?', 'Không. Tên thuốc, tiền sử bệnh, kết quả khám lưu chữ thường cho code dễ đọc. Chúng được bảo vệ bằng kiểm quyền: mọi API đều qua <code>canAccessElder</code>, người không liên quan gọi thì bị <code>FORBIDDEN</code>. Mật khẩu, mã QR, khóa máy thì được băm. Riêng địa chỉ camera vẫn mã hóa vì trong đó có mật khẩu camera.'],
      ['Sao kiểm dữ liệu ở máy chủ mà không kiểm ở app?', 'Người khác có thể gọi thẳng API không qua app. Kiểm ở máy chủ thì chặn được mọi đường.'],
      ['Một thuốc tối đa mấy giờ uống? Số đó nằm ở đâu?', '6 giờ. Máy chủ: <code>MEDICATION_MAX_TIMES</code> trong <code>constants.js</code>. App: <code>maxTimes</code> ở đầu file F25.'],
    ],
  },
  {
    id: 'job', name: 'Job nhắc thuốc (chạy ngầm)', man: 'Máy chủ',
    tom: 'Không có nút nào. Cứ 60 giây máy chủ tự xem đồng hồ: tới giờ thì tạo liều và nhắc, quá 30 phút thì đánh dấu bỏ liều và báo người thân.',
    nut: [
      ['(mỗi 60 giây) tới giờ uống', F.job, 'async function createDueDoses(now) {', 'không qua API', F.job, 'async function createDose(medication, scheduledAt) {', 'medication_logs: thêm dòng PENDING'],
      ['(mỗi 60 giây) quá 30 phút', F.job, 'async function markMissedDoses(now) {', 'không qua API', F.noti, 'async function notify(userIds, type, refId, about = null) {', 'medication_logs: PENDING → MISSED; notifications: thêm 1 dòng'],
    ],
    flows: [
      { name: 'Việc 1: tới giờ thì nhắc', steps: [
        b('svc', F.server, 'medicationReminder.start();', 'Bật cùng lúc với máy chủ', 'Máy chủ vừa khởi động là job chạy theo. Tắt máy chủ thì job cũng tắt.', { truoc: 2, sau: 1 }),
        b('svc', F.job, 'function start() {', 'Cứ 60 giây chạy một lần', '<code>setInterval</code> giống đồng hồ báo thức lặp lại. Một lượt bị lỗi thì chỉ ghi ra log, lượt sau vẫn chạy.', { truoc: 0, sau: 4 }),
        b('svc', F.job, 'async function createDueDoses(now) {', 'Xét từng thuốc, từng giờ', 'Vòng lặp ngoài đi qua từng thuốc, vòng trong đi qua từng giờ uống của thuốc đó.', { truoc: 0, sau: 20 }),
        b('db', F.sMed, 'function findMedicationsOn(date, filter = {}) {', 'Lấy các thuốc phải uống hôm nay', 'Ba điều kiện: chưa ngừng, đã tới ngày bắt đầu, chưa qua ngày kết thúc.', { truoc: 2, sau: 7, db: 'Đọc medications' }),
        b('svc', F.sMed, 'function isDue(medication, scheduledAt, now) {', 'Đã tới lúc nhắc chưa?', 'Trả <code>true</code> khi đã tới giờ, trễ chưa quá 30 phút, và thuốc được lưu trước giờ đó. Thêm thuốc lúc 8:10 thì hôm nay không nhắc giờ 8:00.', { truoc: 1, sau: 6 }),
        b('db', F.job, 'await MedicationLog.create({', 'Thêm một dòng “chờ uống”', 'Tên và liều được <b>chép</b> sang dòng này. Mai sửa tên thuốc thì lịch sử hôm nay vẫn đúng như lúc uống.', { truoc: 1, sau: 7, db: 'medication_logs  + 1 dòng\n{\n  medicationId, elderId,\n  name, dose,                 // chép từ thuốc\n  scheduledAt: 8:00 ngày 24,\n  status: "PENDING"           // chờ uống\n}' }),
        b('svc', F.job, 'if (err.code === 11000) return false;', 'Phút sau chạy lại thì sao?', 'Database không cho hai dòng trùng (cùng thuốc, cùng giờ). Lần thứ hai bị báo lỗi số 11000, code hiểu là “có rồi” và bỏ qua. Nhờ vậy không nhắc hai lần.', { truoc: 3, sau: 2 }),
        b('db', F.mLog, 'medicationLogSchema.index({ medicationId: 1, scheduledAt: 1 }, { unique: true });', 'Chính dòng này chặn trùng', '<code>unique: true</code> là luật đặt ngay trong database: mỗi thuốc, mỗi giờ uống chỉ một dòng.', { truoc: 1, sau: 2 }),
        b('svc', F.noti, 'async function notifyDevice(elderId, type, refId) {', 'Gửi thông báo tới máy người già', 'Lấy địa chỉ máy (<code>fcmToken</code>) lưu từ lúc gắn máy rồi gửi qua Firebase. Câu hiện trên màn khóa chỉ là “Đến giờ uống thuốc.”, không có tên thuốc.', { truoc: 2, sau: 7 }),
      ] },
      { name: 'Việc 2: quá 30 phút thì báo bỏ liều', steps: [
        b('db', F.job, 'const deadline = new Date(now.getTime()', 'Tìm liều chờ quá lâu', 'Lấy mốc 30 phút trước. Liều có giờ uống trước mốc đó mà vẫn <code>PENDING</code> là bỏ liều.', { truoc: 1, sau: 1, db: 'Đọc medication_logs: status = PENDING và scheduledAt ≤ 30 phút trước' }),
        b('db', F.job, 'const result = await MedicationLog.updateOne({ _id: dose._id', 'Đổi PENDING → MISSED', 'Điều kiện <code>status: \'PENDING\'</code> nằm ngay trong lệnh. Bà vừa bấm “Đã uống” đúng lúc này thì lệnh không đổi được gì (<code>modifiedCount = 0</code>) và bỏ qua.', { truoc: 4, sau: 6, db: 'medication_logs: status "PENDING" → "MISSED"' }),
        b('svc', F.job, "await notifications.notify([elder.familyId], 'MEDICATION_MISSED'", 'Gộp thành một thông báo', 'Bỏ 3 thuốc cùng lúc cũng chỉ 1 thông báo, ghi đủ tên cả 3.', { truoc: 5, sau: 2 }),
        b('db', F.noti, 'await Notification.insertMany(', 'Lưu thông báo rồi mới gửi', 'Câu lưu trong app có tên bà và tên thuốc (phải đăng nhập mới xem). Người thân đã tắt nhóm “Nhắc uống thuốc” ở F22 thì không nhận push, nhưng vẫn thấy ở F20.', { truoc: 5, sau: 7, db: 'notifications  + 1 dòng: "Nguyễn Thị Hoa chưa uống: Amlodipin 5 mg."' }),
        b('app', F.push, "case 'MEDICATION_MISSED':", 'Chạm thông báo → mở F26', 'App nhìn <code>type</code> để biết mở màn nào. <code>id</code> đi kèm là id của ông bà.', { truoc: 0, sau: 1 }),
      ] },
    ],
    hoi: [
      ['Job là gì, khác API chỗ nào?', 'API chỉ chạy khi có người bấm. Job tự chạy theo giờ, không cần ai bấm. Đến 8 giờ sáng không ai bấm gì cả nên phải có job.'],
      ['Máy chủ tắt đúng lúc 8:00 thì sao?', 'Bật lại trước 8:30 vẫn nhắc bù vì <code>isDue</code> nhìn lại 30 phút. Sau đó thì liều ấy không được tạo.'],
      ['Hai máy chủ cùng chạy thì có nhắc hai lần không?', 'Không. Index <code>unique</code> chỉ cho một máy tạo được dòng, máy kia gặp lỗi 11000 và không gửi thông báo.'],
      ['Thông báo có thể trễ bao lâu?', 'Tối đa khoảng 1 phút, vì job chạy mỗi 60 giây.'],
    ],
  },
  {
    id: 'thuoc-hom-nay', name: 'Thuốc hôm nay trên máy người già', man: 'E05, E03',
    tom: 'Tới giờ, máy người già tự bật màn chữ to, đọc tên thuốc thành tiếng, có nút lớn “Đã uống”.',
    nut: [
      ['(E03 hỏi mỗi 60 giây, hoặc có push)', F.e03, 'Future<void> checkMedications() async {', 'GET /device/medications/today', F.sMed, 'async function today(elder, now = new Date()) {', 'đọc medications, medication_logs'],
      ['Thuốc hôm nay (ở E03)', F.e03, 'onPressed: openMedications,', 'không gọi, mở E05', null, null, '—'],
      ['(E05 tự tải mỗi 30 giây)', F.e05, 'timer = Timer.periodic(const Duration(seconds: 30)', 'GET /device/medications/today', F.sMed, 'async function today(elder, now = new Date()) {', 'đọc medications, medication_logs'],
      ['Đã uống', F.e05, "onPressed: sending ? null : () => markTaken(dose['logId']),", 'POST /device/medication-logs/:id/taken', F.sMed, 'async function markTaken(elder, logId) {', 'medication_logs: PENDING → TAKEN, takenAt'],
      ['Về màn hình chính', F.e05, 'onPressed: () => Navigator.pop(context),', 'không gọi', null, null, '—'],
    ],
    flows: [
      { name: 'Tới giờ: E05 tự mở và đọc thành tiếng', steps: [
        b('app', F.e03, 'sub = pushEvents.stream.listen((data) {', 'E03 nhận thông báo', 'Có push bất kỳ là E03 gọi <code>load()</code> ngay. Không có push thì vẫn tự hỏi mỗi 60 giây (dòng <code>poll</code> phía trên), nên mất push vẫn được nhắc.', { truoc: 4, sau: 1 }),
        b('app', F.e03, 'Future<void> checkMedications() async {', 'SOS luôn quan trọng hơn thuốc', 'Ba dòng <code>return</code>: đang có sự cố, đang giữ nút SOS, hoặc đang ở màn khác thì chưa mở E05, để lượt sau.', { truoc: 1, sau: 24 }),
        b('api', F.rDev, '  medications.today,', 'Route #99', 'Máy người già không đăng nhập bằng số điện thoại. Nó dùng khóa thiết bị <code>X-Device-Key</code> có từ lúc quét QR.', { truoc: 4, sau: 1 }),
        b('api', F.cMed, 'async function today(req, res) {', 'Controller kiểm khóa máy', 'Để ý khác với các hàm trên: gọi <code>checkDevice</code> thay cho <code>checkLogin</code>.', { truoc: 1, sau: 3 }),
        b('svc', F.sMed, '// Bước 1: liều đã tới giờ của hôm nay.', 'Bước 1: liều đã tới giờ', 'Lấy sẵn trong <code>medication_logs</code>. Kèm liều còn chờ của tối qua, để thuốc 23:50 qua nửa đêm vẫn bấm được.', { truoc: 0, sau: 16, db: 'Đọc medication_logs' }),
        b('svc', F.sMed, '// Bước 2: liều chưa tới giờ.', 'Bước 2: liều chưa tới giờ', 'Tính từ lịch thuốc. Trạng thái <code>UPCOMING</code> chỉ để hiện trên màn, <b>không có trong database</b>.', { truoc: 0, sau: 21 }),
        b('app', F.e05, 'void speakNewDoses() {', 'Đọc thành tiếng, mỗi liều một lần', 'Id liều đã đọc được nhớ trong <code>spokenIds</code>. 30 giây sau tải lại sẽ không đọc lại.', { truoc: 1, sau: 10 }),
      ] },
      { name: 'Bà bấm “Đã uống”', steps: [
        b('app', F.e05, 'Future<void> markTaken(String logId) async {', 'Gửi lên máy chủ', '<code>logId</code> là id của đúng liều đó. Gửi xong đọc “Đã ghi nhận” rồi tải lại danh sách.', { truoc: 1, sau: 17 }),
        b('api', F.rDev, '  medications.markTaken,', 'Route #100', 'Controller kiểm khóa máy để biết là máy của ai, rồi gọi service.', { truoc: 4, sau: 1 }),
        b('db', F.sMed, 'const updated = await MedicationLog.findOneAndUpdate(', 'Tìm và đổi trong MỘT lệnh', 'Phần đầu là điều kiện: đúng liều, đúng ông bà, <b>còn PENDING</b>. Phần hai là thay đổi. Gộp một lệnh để không đụng với job đang đổi sang bỏ liều.', { truoc: 1, sau: 5, db: 'medication_logs:\n  status:  "PENDING" → "TAKEN"\n  takenAt: 8:05 ngày 24' }),
        b('svc', F.sMed, "if (log.status === 'MISSED') throw new AppError('MEDICATION_LOG_CLOSED');", 'Không đổi được thì xem vì sao', 'Đã quá 30 phút → báo lỗi. Đã uống rồi mà bấm lần hai → không lỗi, giữ giờ uống lần đầu.', { truoc: 3, sau: 1, loi: true }),
        b('app', F.e05, 'Widget buildList() {', 'Màn vẽ lại', 'Liều vừa bấm không còn là <code>PENDING</code> nên rơi xuống nhóm dưới, hiện “Đã uống”, hết nút.', { truoc: 0, sau: 22 }),
      ] },
    ],
    hoi: [
      ['Không có mạng Firebase thì có nhắc được không?', 'Được, nếu app đang mở ở E03: nó tự hỏi máy chủ mỗi 60 giây. App đã tắt hẳn thì phải nhờ push.'],
      ['Bà bấm “Đã uống” đúng lúc job đổi sang bỏ liều thì ai thắng?', 'Ai tới trước. Cả hai lệnh đều có điều kiện <code>status: \'PENDING\'</code>. Lệnh sau không còn thấy PENDING nên không đổi được.'],
      ['Vì sao có biến <code>isOpen</code>?', 'Để khi E05 đang mở mà chạm thông báo thì không mở chồng thêm một màn nữa. Xem <code>push.dart</code>.'],
    ],
  },
  {
    id: 'lich-su-uong', name: 'Lịch sử uống thuốc', man: 'F26',
    tom: 'Người thân xem từng ngày: liều nào đã uống lúc mấy giờ, liều nào bỏ.',
    nut: [
      ['(vừa mở màn, có push, kéo xuống)', F.f26, 'Future<void> load() async {', 'GET /elders/:id/medication-logs?date=', F.sMed, 'async function logs(user, elderId, { date } = {}) {', 'đọc medication_logs'],
      ['Mũi tên trái', F.f26, 'onPressed: () => changeDay(previousDay),', 'như trên, ngày trước', F.sMed, 'async function logs(user, elderId, { date } = {}) {', 'đọc medication_logs'],
      ['Mũi tên phải', F.f26, 'onPressed: isToday ? null : () => changeDay(nextDay),', 'như trên, ngày sau', F.sMed, 'async function logs(user, elderId, { date } = {}) {', 'đọc medication_logs'],
      ['Chạm vào ngày', F.f26, 'onPressed: pickDay,', 'như trên, ngày đã chọn', F.sMed, 'async function logs(user, elderId, { date } = {}) {', 'đọc medication_logs'],
    ],
    flows: [
      { name: 'Xem một ngày', steps: [
        b('app', F.f26, 'final askedDay = day;', 'Nhớ ngày đang hỏi', 'Bấm mũi tên thật nhanh thì nhiều lần hỏi cùng chờ. Kết quả về mà không còn đúng ngày đang xem thì bỏ, để không hiện nhầm ngày.', { truoc: 1, sau: 11 }),
        b('svc', F.sMed, 'function inDay(date) {', 'Đổi “ngày” thành khoảng giờ', 'Từ 00:00 hôm đó tới trước 00:00 hôm sau, theo giờ Việt Nam. Không gửi ngày thì hiểu là hôm nay.', { truoc: 1, sau: 5 }),
        b('db', F.sMed, 'const items = await MedicationLog.find({ elderId: elder._id, scheduledAt: inDay(date) })', 'Đọc medication_logs', 'Xếp giờ sớm lên trước.', { truoc: 2, sau: 2, db: 'Đọc medication_logs theo elderId và ngày' }),
        b('app', F.f26, 'Widget buildLogCard(Map<String, dynamic> log) {', 'Đổi mã trạng thái thành chữ và màu', '<code>PENDING</code> → Chờ uống, <code>TAKEN</code> → Đã uống lúc…, <code>MISSED</code> → Bỏ liều (đỏ).', { truoc: 1, sau: 20 }),
      ] },
    ],
    hoi: [
      ['Sao liều 20:00 chưa thấy trong lịch sử hôm nay?', 'Vì dòng trong <code>medication_logs</code> chỉ được job tạo khi tới giờ. Chưa tới 20:00 thì chưa có dòng.'],
      ['Sao phải có hai bảng medications và medication_logs?', '<code>medications</code> là <b>lịch</b>: “mỗi ngày uống lúc 8 giờ”. <code>medication_logs</code> là <b>việc đã xảy ra</b>: “ngày 24, 8 giờ: đã uống”. Gộp lại thì không biết ngày nào uống, ngày nào bỏ.'],
    ],
  },
  {
    id: 'cms-thuoc', name: 'Bảng uống thuốc của nhân viên', man: 'C21',
    tom: 'Trên web CMS, nhân viên theo dõi thấy ai bỏ liều và bấm số điện thoại để gọi. Chỉ xem, không sửa.',
    nut: [
      ['Menu “Uống thuốc”', F.capp, "{ key: '/monitor/medications', label: 'Uống thuốc' }", 'mở trang C21', null, null, '—'],
      ['(vừa mở trang) bảng', F.c21, "callApi('GET', '/monitor/medication-logs?' + query)", 'GET /monitor/medication-logs', F.sMed, 'async function listForMonitor(user, query = {}) {', 'đọc medication_logs, elders, users, profiles'],
      ['(vừa mở trang) danh sách tên', F.c21, "callApi('GET', '/monitor/elders')", 'GET /monitor/elders', F.sEld, 'async function listForMonitor(user) {', 'đọc elders'],
      ['Ô ngày / trạng thái / người', F.c21, 'function changeStatus(value) {', 'gọi lại bảng, về trang 1', F.sMed, 'async function listForMonitor(user, query = {}) {', 'đọc'],
      ['Tải lại', F.c21, '<Button onClick={reload}>Tải lại</Button>', 'gọi lại bảng', F.sMed, 'async function listForMonitor(user, query = {}) {', 'đọc'],
    ],
    flows: [
      { name: 'Mở trang và lọc “Bỏ liều”', steps: [
        b('app', F.c21, 'function changeStatus(value) {', 'Đổi ô lọc chỉ là đổi biến', 'CMS viết bằng React. <code>setStatus</code> đổi giá trị, React tự chạy lại phần tải bảng ở bước dưới. Về trang 1 vì kết quả lọc khác đi.', { truoc: 0, sau: 4 }),
        b('app', F.c21, 'let old = false //', 'Tải bảng', '<code>useEffect</code> chạy lại mỗi khi một giá trị trong ngoặc vuông ở cuối thay đổi. Biến <code>old</code> để bỏ kết quả của lần gọi cũ khi đổi lọc nhanh.', { truoc: 2, sau: 22 }),
        b('api', F.rMon, "router.get('/medication-logs'", 'Route #101', 'Các API chỉ dành cho nhân viên theo dõi nằm trong <code>monitor.routes.js</code>.', { truoc: 1, sau: 0 }),
        b('svc', F.sMed, '// Bước 2: những người già nhân viên này được xem', 'Chỉ thấy người mình phụ trách', '<code>$in: [user._id, null]</code> nghĩa là giao cho mình, hoặc chưa giao cho ai.', { truoc: 0, sau: 3, db: 'Đọc elders' }),
        b('svc', F.sMed, '// Bước 5: ghép tên và số điện thoại vào từng liều', 'Ghép số điện thoại', '<code>medication_logs</code> chỉ có id. Tên người thân nằm ở bảng <code>profiles</code>, số điện thoại ở bảng <code>users</code>, nên phải ghép lại.', { truoc: 4, sau: 14 }),
        b('app', F.c21, "<a href={'tel:' + dose.familyPhone}>", 'Bấm số để gọi', 'Địa chỉ bắt đầu bằng <code>tel:</code> thì trình duyệt mở ứng dụng gọi điện.', { truoc: 5, sau: 3 }),
      ] },
    ],
    hoi: [
      ['Admin có xem được trang này không?', 'Không. Service kiểm <code>user.role !== \'MONITOR\'</code> là chặn. Admin không được xem dữ liệu sức khỏe.'],
      ['Bảng có tự cập nhật không?', 'Không tự. Nhân viên bấm “Tải lại” hoặc đổi ô lọc.'],
    ],
  },
];

// ---------- Màn cũ của phần 2 ----------
const f = (id) => cu[id];
const manCu = [
  {
    id: 'mo-app', name: 'Mở app và kiểm tra quyền', man: 'main, E02',
    tom: 'App chỉ có một file cài, nhưng mở ra màn nào thì tùy máy này là của người già hay người thân.',
    nut: [
      ['(vừa mở app)', F.main, 'Future<void> start() async {', 'GET /me (nếu đã đăng nhập)', S + 'services/auth.service.js', 'async function getMe(user) {', 'đọc users, profiles'],
      ['Cho phép (E02)', F.e02, 'Future<void> requestItem(int index) async {', 'không gọi, hỏi quyền của điện thoại', null, null, '—'],
    ],
    flows: [
      { name: 'Mở app: vào màn nào?', steps: [
        b('app', F.main, 'if (session.deviceKey != null) {', 'Có khóa thiết bị → máy người già', 'Máy đã quét QR thì có <code>deviceKey</code> lưu sẵn → vào thẳng E03. Không có gì cả → E01 (có nút Đăng nhập). Có token đăng nhập → hỏi máy chủ là ai rồi mở F04 hoặc R01.', { truoc: 2, sau: 7 }),
        b('app', F.main, "final me = await callApi('GET', '/me');", 'Hỏi lại token còn dùng được không', 'Token hết hạn hoặc đã đổi mật khẩu ở máy khác thì xóa token, về màn đầu.', { truoc: 2, sau: 12 }),
      ] },
      { name: 'Xin quyền trên máy người già', steps: [
        b('app', F.e02, 'const _permissionItems = [', 'Bốn quyền', '<b>Vị trí</b> và <b>Thông báo</b> là bắt buộc. Bluetooth và Chạy nền thì không, vì người chưa có vòng tay vẫn dùng được.', { truoc: 1, sau: 22 }),
        b('app', F.e02, 'Future<void> requestItem(int index) async {', 'Bấm “Cho phép”', 'Điện thoại hiện hộp hỏi. Đã từ chối thì Android không hỏi lại nữa, nên lần sau bấm sẽ mở trang Cài đặt.', { truoc: 1, sau: 8 }),
        b('app', F.e02, 'bool get canFinish {', 'Khi nào nút “Xong” sáng lên', 'Khi mọi mục bắt buộc đều đã được phép.', { truoc: 1, sau: 7 }),
      ] },
    ],
    hoi: [
      ['Màn E02 gọi API nào?', 'Không gọi API nào. Nó chỉ hỏi quyền của điện thoại. Bấm Xong thì sang E03, lúc đó app mới gửi mã nhận thông báo lên máy chủ.'],
    ],
  },
  {
    id: 'ho-so', name: 'Hồ sơ người già', man: 'F04, F05, F06',
    tom: 'Danh sách ông bà, form thêm / sửa / xóa hồ sơ, và trang tổng quan của từng người.',
    nut: [
      ['(vừa mở F04)', F.f04, "final loadedElders = await callApi('GET', '/elders');", 'GET /elders', F.sEld, 'async function list(user) {', 'đọc elders'],
      ['Thêm (F04) → Lưu hồ sơ', F.f05, "final createdElder = await callApi('POST', '/elders', body);", 'POST /elders', F.sEld, 'async function create(user, body) {', 'elders: thêm 1 dòng'],
      ['(vừa mở F06)', F.f06, "final loadedElder = await callApi('GET', '/elders/${widget.elderId}');", 'GET /elders/:id', F.sEld, 'async function get(user, elderId) {', 'đọc elders, gói, camera, vòng, sự cố'],
      ['Sửa (F06) → Lưu', F.f05, "await callApi('PUT', '/elders/${widget.elder!['id']}', body);", 'PUT /elders/:id', F.sEld, 'async function update(user, elderId, body) {', 'elders: sửa'],
      ['Xóa hồ sơ', F.f05, "await callApi('DELETE', '/elders/${widget.elder!['id']}');", 'DELETE /elders/:id', F.sEld, 'async function remove(user, elderId) {', 'elders: status = DELETED; xóa camera, hồ sơ y tế; trả vòng về kho'],
    ],
    flows: [
      { name: 'Mở F04', steps: [
        b('app', F.f04, "final loadedElders = await callApi('GET', '/elders');", 'Hỏi máy chủ danh sách ông bà', 'Chạy khi mở màn, kéo xuống, có push, hoặc quay về từ màn khác.', { truoc: 2, sau: 6 }),
        b('db', F.sEld, 'const elders = await Elder.find({ familyId: user._id', 'Chỉ lấy ông bà của mình', 'Lọc theo <code>familyId</code> = người đang đăng nhập, và <code>status: ACTIVE</code> để bỏ hồ sơ đã xóa.', { truoc: 2, sau: 4, db: 'Đọc elders theo familyId' }),
      ] },
      ...f('ho-so').slice(0, 1),
      { name: 'Sửa hồ sơ', steps: [
        b('app', F.f05, "await callApi('PUT', '/elders/${widget.elder!['id']}', body);", 'Cùng nút Lưu, khác đường gửi', '<code>isEdit</code> là <code>true</code> khi F05 được đưa sẵn một hồ sơ. Khi đó gửi <code>PUT</code> thay cho <code>POST</code>.', { truoc: 2, sau: 5 }),
        b('db', F.sEld, 'elder.set(readElderInput(body));', 'Kiểm lại toàn bộ rồi lưu', 'Kiểm từng ô bằng đúng hàm <code>readElderInput()</code> như lúc thêm.', { truoc: 3, sau: 3, db: 'elders: sửa dòng đó' }),
      ] },
      ...f('ho-so').slice(1),
    ],
    hoi: [
      ['Người thân A có xem được ông bà của người thân B không?', 'Không. Mọi API có id người già đều qua <code>canAccessElder</code>: người thân chỉ qua được nếu <code>familyId</code> là mình. Sai → <code>FORBIDDEN</code>.'],
      ['Xóa hồ sơ có mất hẳn không?', 'Không. Chỉ đổi <code>status</code> thành <code>DELETED</code> (gọi là xóa mềm) để còn tra lịch sử sự cố. Còn gói đang dùng hoặc có sự cố mở thì không cho xóa.'],
      ['Chú thích đầu file F06 ghi nhịp tim gọi mỗi 3 giây, code là mấy giây?', '1 giây (<code>Duration(seconds: 1)</code> trong <code>initState</code>). Chú thích đã cũ, trả lời theo code.'],
    ],
  },
  {
    id: 'y-te', name: 'Hồ sơ y tế', man: 'F08, F09',
    tom: 'Mỗi lần đi khám là một bản ghi, có thể kèm ảnh giấy khám.',
    nut: [
      ['(vừa mở F08)', F.f08, "callApi('GET', '/elders/${widget.elderId}/medical-records'),", 'GET /elders/:id/medical-records', F.sRec, 'async function list(user, elderId', 'đọc medical_records'],
      ['Thêm lần khám → Lưu', F.f09, "await callApi('POST', '/elders/${widget.elderId}/medical-records', form", 'POST /elders/:id/medical-records', F.sRec, 'async function create(user, elderId', 'Cloudinary: ảnh; medical_records: thêm'],
      ['Chạm lần khám → Lưu', F.f09, "await callApi('PUT', '/medical-records/${widget.record!['id']}', form", 'PUT /medical-records/:id', F.sRec, 'async function update(user, recordId', 'medical_records: sửa'],
      ['Xóa lần khám', F.f09, "await callApi('DELETE', '/medical-records/${widget.record!['id']}');", 'DELETE /medical-records/:id', F.sRec, 'async function remove(user, recordId) {', 'medical_records: xóa; Cloudinary: xóa ảnh'],
    ],
    flows: [
      { name: 'Mở F08: gọi 2 API cùng lúc', steps: [
        b('app', F.f08, "callApi('GET', '/elders/${widget.elderId}/medical-records'),", 'Tải song song cho nhanh', '<code>Future.wait</code> chờ cả hai: thông tin ông bà (tiền sử bệnh) và các lần khám.', { truoc: 4, sau: 10 }),
      ] },
      ...f('y-te').slice(0, 1),
      { name: 'Xóa lần khám', steps: [
        b('app', F.f09, "await callApi('DELETE', '/medical-records/${widget.record!['id']}');", 'Hỏi lại rồi xóa', 'Bấm Hủy thì không gọi máy chủ.', { truoc: 3, sau: 4 }),
        b('db', F.sRec, 'async function remove(user, recordId) {', 'Xóa bản ghi trước, ảnh sau', 'Xóa database trước. Lỡ xóa ảnh bị lỗi thì cũng chỉ còn một tệp không ai mở được.', { truoc: 1, sau: 5, db: 'medical_records: xóa 1 dòng; Cloudinary: xóa ảnh' }),
      ] },
      ...f('y-te').slice(1),
    ],
    hoi: [
      ['Ảnh giấy khám lưu ở đâu? Ai có link cũng mở được à?', 'Lưu trên Cloudinary ở chế độ <code>authenticated</code>. Database chỉ giữ mã tệp. Mỗi lần xem, máy chủ tạo link có chữ ký, hết hạn sau 60 phút.'],
      ['Sao gửi kiểu multipart mà không gửi JSON?', 'JSON chỉ chứa chữ. Có kèm ảnh nên phải gửi dạng nhiều phần (multipart/form-data): mỗi ô một phần, ảnh một phần.'],
    ],
  },
  {
    id: 'gan-may', name: 'Gắn máy người già bằng QR', man: 'F07, E01, E02',
    tom: 'Máy người thân hiện QR, máy người già quét. Xong thì máy người già có một “chìa khóa” riêng để gọi máy chủ mà không cần đăng nhập.',
    nut: [
      ['Chạm để gắn máy (F06)', F.f07, "/pair-code'", 'POST /elders/:id/pair-code', F.sEld, 'async function createPairCode(user, elderId) {', 'elders: pairCodeHash, pairCodeExpiresAt'],
      ['(máy người già quét được QR)', F.e01, "await callApi('POST', '/device/pair', {'code': code});", 'POST /device/pair', F.sDev, 'async function pair({ code } = {}) {', 'elders: device.keyHash; xóa pairCodeHash'],
      ['(F07 hỏi mỗi 2 giây)', F.f07, '/pair-status?since=$', 'GET /elders/:id/pair-status', F.sEld, 'async function pairStatus(user, elderId, { since } = {}) {', 'đọc elders.device.pairedAt'],
      ['Gỡ máy (F06)', F.f06, "await callApi('DELETE', '/elders/${widget.elderId}/device');", 'DELETE /elders/:id/device', F.sEld, 'async function unpairDevice(user, elderId) {', 'elders: device = null'],
    ],
    flows: f('gan-may'),
    hoi: [
      ['Máy người già không đăng nhập thì máy chủ biết nó là ai bằng cách nào?', 'Lúc quét QR, máy chủ cấp một khóa ngẫu nhiên. Máy cất khóa và gửi kèm trong <code>X-Device-Key</code> mỗi lần gọi. Máy chủ băm khóa rồi tìm trong <code>elders.device.keyHash</code>.'],
      ['Sao database chỉ lưu bản băm của mã và khóa?', 'Băm là một chiều, từ bản băm không suy ra được khóa thật. Database bị lộ thì kẻ xấu cũng không giả làm máy người già được.'],
      ['Băm khác mã hóa thế nào?', 'Băm không lấy lại được bản gốc, dùng cho thứ chỉ cần so khớp (mã QR, khóa máy). Mã hóa lấy lại được bằng khóa, dùng cho thứ phải dùng lại (địa chỉ camera).'],
      ['Hai máy cùng quét một QR thì sao?', 'Máy chủ tìm mã và xóa mã trong cùng một lệnh <code>findOneAndUpdate</code>. Máy tới trước được, máy sau không còn mã.'],
    ],
  },
  {
    id: 'vong-tay', name: 'Vòng tay', man: 'F13',
    tom: 'Người thân quét mã trên hộp vòng để ghép cho ông bà. Máy người già tự nối Bluetooth.',
    nut: [
      ['Quét mã vòng', F.f13, 'Future<void> scan() async {', 'POST /elders/:id/wearable', F.sBand, 'async function pair(user, elderId', 'wearables: IN_STOCK → ASSIGNED; wearable_events: thêm'],
      ['Nhập mã → Ghép', F.f13, 'Future<void> typeCode() async {', 'POST /elders/:id/wearable', F.sBand, 'async function pair(user, elderId', 'như trên'],
      ['Gỡ vòng tay', F.f13, "await callApi('DELETE', '/elders/${widget.elderId}/wearable');", 'DELETE /elders/:id/wearable', F.sBand, 'async function unpair(user, elderId) {', 'wearables: → IN_STOCK'],
    ],
    flows: [
      ...f('vong-tay'),
      { name: 'Gỡ vòng tay', steps: [
        b('app', F.f13, "await callApi('DELETE', '/elders/${widget.elderId}/wearable');", 'Hỏi lại rồi gửi DELETE', 'Hộp thoại nhắc: trung tâm sẽ không nhận nhịp tim và cảnh báo ngã từ vòng này nữa.', { truoc: 2, sau: 2 }),
        b('db', F.sBand, 'async function unpair(user, elderId) {', 'Trả vòng về kho, báo máy người già', '<code>release()</code> đổi trạng thái vòng về kho. Push <code>WEARABLE_CHANGED</code> làm máy người già hỏi lại ngay và ngắt Bluetooth.', { truoc: 0, sau: 6, db: 'wearables: ASSIGNED → IN_STOCK, elderId = trống' }),
      ] },
    ],
    hoi: [
      ['Máy người già tìm đúng vòng bằng cách nào?', 'Vòng phát Bluetooth với tên bằng đúng mã trên hộp (ví dụ EC-0001). Máy quét theo tên, nối xong đọc lại mã cho chắc.'],
      ['Ghép xong sao máy người già nối gần như ngay?', 'Máy chủ gửi push <code>WEARABLE_CHANGED</code>. E03 nhận push là hỏi lại <code>GET /device/me</code> liền, không chờ 60 giây.'],
    ],
  },
  {
    id: 'nhip-tim', name: 'Nhịp tim', man: 'F14',
    tom: 'Số nhịp tim trực tiếp và biểu đồ 1 giờ, 24 giờ, 7 ngày. Có thêm phần nền: con số đó đi từ cổ tay vào database thế nào.',
    nut: [
      ['(F14 hỏi mỗi giây)', F.f14, '}/heart-rate/latest', 'GET /elders/:id/heart-rate/latest', F.sHr, 'async function latest(user, elderId', 'đọc heart_rate_readings'],
      ['1 giờ / 24 giờ / 7 ngày', F.f14, '}/heart-rate?range=', 'GET /elders/:id/heart-rate?range=', F.sHr, 'async function series(user, elderId', 'gộp heart_rate_readings'],
    ],
    flows: [...f('xem-nhip-tim'), ...f('nhip-tim').map((w) => ({ ...w, name: 'Nền: ' + w.name }))],
    hoi: [
      ['Phát hiện nhịp tim bất thường có dùng AI không?', 'Không. Trong 2 phút gần nhất có ít nhất 6 số đo và <b>tất cả</b> đều trên 130 hoặc đều dưới 45 thì mới tạo sự cố. Một số bình thường xen vào là không báo.'],
      ['Biểu đồ 7 ngày có tải hết từng giây về không?', 'Không. MongoDB tự gộp mỗi giờ thành một điểm (trung bình, thấp nhất, cao nhất) rồi mới trả về.'],
      ['Mất mạng thì nhịp tim có mất không?', 'Không, trong khoảng 1 giờ. Máy người già giữ tối đa 3600 số đo, có mạng thì gửi bù kèm giờ đo thật.'],
    ],
  },
  {
    id: 'mat-ket-noi', name: 'Báo mất kết nối (chạy ngầm)', man: 'Máy chủ',
    tom: 'Thiết bị đã tắt thì không thể tự báo “tôi tắt rồi”. Vì vậy cứ 60 giây máy chủ đi tìm thiết bị im lặng quá 2 phút và báo người thân đúng một lần.',
    nut: [
      ['(mỗi 60 giây) vòng tay, máy người già im lặng', F.mon, 'async function checkOnce() {', 'không qua API', F.noti, 'async function notify(userIds, type, refId, about = null) {', 'wearables, elders.device: offlineNotified = true; notifications: thêm 1 dòng'],
      ['(máy người già gọi bất kỳ API nào)', F.sDev, 'async function checkDevice(req) {', 'mọi API /device/*', F.sDev, 'elder.device.lastSeenAt = new Date();', 'elders.device: lastSeenAt = bây giờ'],
    ],
    flows: f('trang-thai'),
    hoi: [
      ['Thiết bị tắt rồi thì sao máy chủ biết?', 'Mỗi lần thiết bị gửi gì đó, máy chủ ghi <code>lastSeenAt</code> (lần cuối thấy). Job so mốc này với bây giờ, quá 2 phút là mất kết nối.'],
      ['Sao không bị báo lặp mỗi phút?', 'Báo xong đặt cờ <code>offlineNotified = true</code>. Lượt sau thấy cờ thì bỏ qua. Thiết bị gửi lại thì cờ về <code>false</code>.'],
      ['Máy chủ có mấy việc chạy ngầm?', 'Hai: <code>deviceMonitor</code> (mất kết nối) và <code>medicationReminder</code> (nhắc thuốc). Chú thích đầu file <code>deviceMonitor.js</code> còn ghi “việc định kỳ duy nhất” là chữ cũ, trả lời theo code trong <code>server.js</code>.'],
    ],
  },
  {
    id: 'nga', name: 'Ngã và SOS từ vòng tay', man: 'Vòng, E03',
    tom: 'Vòng phát hiện ngã hoặc bấm nút SOS trên vòng → máy người già gửi SOS lên máy chủ → trung tâm nhận cảnh báo.',
    nut: [
      ['(vòng báo ngã / nút SOS trên vòng)', F.band, "listen(_fallChar, (v) => v[0] == 1 ? _alert('FALL') : null);", 'POST /device/sos', F.sDev, 'async function sos(elder, { location, cause', 'incidents: thêm hoặc gộp sự cố'],
    ],
    flows: f('nga-vong-tay'),
    hoi: [
      ['Tháo vòng thả xuống bàn có báo ngã không?', 'Không. Vòng chỉ báo khi đang đeo, hoặc vừa đeo trong 10 giây trước.'],
      ['Không có gói Advanced thì sao?', 'Ngã từ vòng cần gói Advanced, không có thì máy chủ trả <code>PLAN_REQUIRED</code> và bỏ qua. Riêng SOS thì luôn được xử lý: không có gói thì báo cho người thân.'],
      ['Báo nhầm thì hủy thế nào?', 'Ông bà bấm “Tôi ổn” ở E03, app gọi <code>POST /device/incident/ok</code>.'],
    ],
  },
];

// ---------- Database ----------
const bang = [
  ['medications', F.mMed, 'Lịch thuốc', [['name, dose, note', 'tên thuốc, liều, ghi chú'], ['times', 'giờ uống, ví dụ ["08:00", "20:00"]'], ['startDate, endDate', 'uống từ ngày nào tới ngày nào; endDate trống = lâu dài'], ['active', 'false = đã ngừng'], ['elderId, createdBy', 'của ông bà nào, ai thêm']], 'F25 ghi · F24, job, E05 đọc'],
  ['medication_logs', F.mLog, 'Từng liều đã tới giờ', [['scheduledAt', 'thời điểm phải uống'], ['status', 'PENDING, TAKEN hoặc MISSED'], ['takenAt', 'bấm “Đã uống” lúc nào'], ['name, dose', 'chép từ thuốc lúc tạo'], ['medicationId, elderId', 'của thuốc nào, ông bà nào']], 'Job ghi · E05 đổi trạng thái · F26, C21 đọc'],
  ['elders', F.mEld, 'Hồ sơ người già', [['fullName, dob, address, phone…', 'thông tin thường'], ['conditions, treatment, idNumber…', 'tiền sử bệnh, thuốc đang dùng, CCCD'], ['familyId', 'người thân quản lý, gốc của mọi kiểm quyền'], ['assignedTo', 'nhân viên theo dõi được giao'], ['pairCodeHash', 'bản băm của mã QR, sống 5 phút'], ['device', 'máy người già: keyHash, fcmToken, lastSeenAt']], 'F05 ghi · F07, E01 ghi phần device'],
  ['medical_records', F.mRec, 'Từng lần khám', [['recordDate', 'ngày khám'], ['exam', 'mọi kết quả khám, gom trong một ô'], ['file', 'mã ảnh trên Cloudinary, không chứa ảnh']], 'F09 ghi · F08, C05 đọc'],
  ['wearables', F.mBand, 'Kho vòng tay', [['code', 'mã trên hộp'], ['status, elderId', 'trong kho, hay đã giao cho ai'], ['battery, worn, lastSeenAt', 'pin, đang đeo, lần cuối có dữ liệu']], 'F13 ghi · nhịp tim cập nhật'],
  ['heart_rate_readings', F.mHr, 'Nhịp tim từng giây', [['time', 'lúc đo thật'], ['bpm, spo2', 'nhịp tim, oxy trong máu'], ['meta', 'của ông bà nào, vòng nào']], 'Máy người già ghi · F14 đọc · tự xóa sau 30 ngày'],
];

// ---------- Từ điển ----------
const tu = [
  ['await / async', 'Chờ việc này xong rồi mới chạy dòng dưới. Trong lúc chờ, màn hình không bị đứng.', F.f24, "await callApi('GET', '/elders/${widget.elderId}/medications')"],
  ['setState', 'Đổi dữ liệu rồi báo Flutter vẽ lại màn. Quên setState thì dữ liệu đổi mà màn đứng yên.', F.f24, 'medications = result;'],
  ['if (!mounted) return', 'Người dùng đã thoát màn trong lúc chờ thì thôi, đừng vẽ nữa.', F.f24, 'if (!mounted) return; // người dùng đã thoát màn này → thôi'],
  ['Navigator.push / pop', 'push = mở màn mới chồng lên. pop = đóng màn đang mở, về màn dưới.', F.f25, 'Navigator.pop(context);'],
  ['try … on ApiError catch', 'Thử làm. Máy chủ báo lỗi thì nhảy xuống catch thay vì app bị văng.', F.f25, '} on ApiError catch (e) {'],
  ['throw new AppError', 'Dừng ngay và báo lỗi. Các dòng phía sau không chạy.', F.sMed, "if (!medication.active) throw new AppError('MEDICATION_STOPPED');"],
  ['initState', 'Chạy đúng một lần khi màn vừa mở.', F.e05, 'void initState() {'],
  ['Timer.periodic', 'Cứ mỗi khoảng thời gian thì làm lại. Phải tắt trong dispose khi đóng màn.', F.e05, 'timer = Timer.periodic(const Duration(seconds: 30)'],
  ['findOneAndUpdate', 'Tìm một dòng đúng điều kiện và sửa luôn trong một lệnh, không ai chen vào giữa được.', F.sMed, 'const updated = await MedicationLog.findOneAndUpdate('],
  ['sha256 (băm)', 'Xay nát một chuỗi, không ghép lại được. Chỉ dùng để so khớp mã QR và khóa máy.', F.mahoa, 'function sha256(text) {'],
];

module.exports = { nen, thuoc, manCu, bang, tu, F };
