// Bài "Từ service đến database". Sửa ở đây rồi chạy:  node docs/huong-dan-phan-2/build.js
// chay: 4 hàm thật chạy từng dòng. Mỗi bước: d = đoạn chữ của dòng đang chạy (tìm bên trong hàm đó),
//   say = giải thích, tay = service đang cầm gì, cham = chạm bảng nào (bỏ trống = chưa chạm database),
//   thuoc / lieu = bảng medications / medication_logs SAU dòng này (không ghi = giữ như bước trước)
const { F } = require('./noi-dung.js');

// Một dòng trong bảng: [ô…, ghi chú]. Id rút gọn cho dễ đọc.
const aml = (o = {}) => ({ id: 'm1', name: 'Amlodipin 5 mg', dose: '1 viên', times: '08:00', active: 'true', elderId: 'hoa', ...o });
const canxi = (o = {}) => ({ id: 'm2', name: 'Canxi', dose: '1 viên', times: '09:00', active: 'false', elderId: 'hoa', ...o });
const cuaBinh = (o = {}) => ({ id: 'm3', name: 'Metformin', dose: '1 viên', times: '07:00', active: 'true', elderId: 'binh', ...o });
const goc = [canxi(), aml(), cuaBinh()];
const lieuGoc = [
  { id: 'L1', medicationId: 'm1', scheduledAt: 'hôm qua 08:00', status: 'TAKEN' },
  { id: 'L2', medicationId: 'm1', scheduledAt: 'hôm nay 08:00', status: 'PENDING' },
];

const chay = [
  {
    id: 'them', ten: 'Thêm thuốc', ham: 'async function create(user, elderId, form) {', thuoc: goc,
    buoc: [
      { d: 'async function create(', say: 'Controller gọi hàm này và đưa cho nó 3 thứ: <b>ai</b> đang bấm, thuốc của <b>ông bà nào</b>, và <b>những gì vừa gõ</b>.', tay: 'user    = người thân, role: "FAMILY"\nelderId = "hoa"\nform    = {\n  name:  "  Vitamin D ",\n  dose:  "1 viên",\n  times: ["20:00", "08:00"], …\n}' },
      { d: 'requireFamily(user);', say: 'Có phải người thân không? Đúng thì đi tiếp. Không đúng thì báo lỗi <code>FORBIDDEN</code> và <b>dừng luôn</b>, các dòng dưới không chạy.', tay: 'user.role = "FAMILY"  → được đi tiếp' },
      { d: 'canAccessElder(user, elderId)', cham: 'Đọc bảng elders', say: 'Tìm hồ sơ bà Hoa, rồi xem bà có thuộc người thân này không. Đúng thì hàm đưa lại hồ sơ, cất vào biến <code>elder</code>.', tay: 'elder = {\n  _id: "hoa",\n  fullName: "Nguyễn Thị Hoa",\n  familyId: id của người thân này, …\n}' },
      { d: 'checkForm(form);', say: 'Soát từng ô: tên có trống không, giờ có đúng dạng không… Có ô sai thì dừng, app hiện chữ đỏ dưới ô đó.', tay: 'form: mọi ô đều đúng  → được đi tiếp' },
      { d: 'const fields = formToFields(form);', say: 'Dọn cho sạch: bỏ khoảng trắng thừa ở tên, xếp giờ sớm lên trước. Kết quả vẫn <b>chỉ nằm trong tay service</b>, bảng bên dưới chưa đổi.', tay: 'fields = {\n  name:  "Vitamin D",\n  dose:  "1 viên",\n  times: ["08:00", "20:00"], …\n}' },
      { d: 'await Medication.create(', cham: 'Ghi vào medications', say: '<b>Đây mới là lúc ghi.</b> <code>...fields</code> nghĩa là đổ hết các ô của <code>fields</code> vào, rồi thêm <code>elderId</code> và <code>createdBy</code>. Ô <code>active</code> không ai gửi, model tự điền <code>true</code>.', tay: 'medication = dòng vừa ghi, đã có id "m4"', thuoc: [...goc, { id: 'm4', name: 'Vitamin D', dose: '1 viên', times: '08:00, 20:00', active: 'true', elderId: 'hoa', moi: 'Vừa thêm' }] },
      { d: 'return toMedication(medication);', say: 'Chọn những ô app cần rồi trả về. Controller bọc lại thành <code>{ data }</code> và gửi cho điện thoại.', tay: 'trả về {\n  id: "m4",\n  name: "Vitamin D",\n  active: true, …\n}' },
    ],
  },
  {
    id: 'doc', ten: 'Đọc danh sách', ham: 'async function list(user, elderId) {', thuoc: goc,
    buoc: [
      { d: 'async function list(', say: 'Mở màn Danh sách thuốc là hàm này chạy. Không có <code>form</code>, vì người dùng chưa gõ gì.', tay: 'user    = người thân\nelderId = "hoa"' },
      { d: 'canAccessElder(user, elderId)', cham: 'Đọc bảng elders', say: 'Lấy hồ sơ bà Hoa và kiểm quyền, giống hệt lúc thêm thuốc. Hàm nào của phần 2 cũng có bước này.', tay: 'elder = hồ sơ bà Hoa (_id: "hoa")' },
      { d: 'await Medication.find(', cham: 'Đọc bảng medications', say: 'Lấy mọi dòng có <code>elderId</code> là bà Hoa. Metformin của người khác nên <b>không lấy</b>. <code>sort</code> xếp thuốc đang uống lên trước, thuốc đã ngừng xuống sau.', tay: 'medications = [\n  Amlodipin 5 mg   (đang uống)\n  Canxi            (đã ngừng)\n]', thuoc: [canxi({ moi: 'Lấy ra' }), aml({ moi: 'Lấy ra' }), cuaBinh()] },
      { d: 'return medications.map(toMedication);', say: '<code>.map(toMedication)</code> nghĩa là: với <b>từng thuốc</b> trong danh sách, chạy <code>toMedication</code> để chọn ô cần trả. Đưa vào 2 thuốc thì ra 2 thuốc.', tay: 'trả về [\n  { name: "Amlodipin 5 mg", active: true, … },\n  { name: "Canxi", active: false, … }\n]', thuoc: goc },
    ],
  },
  {
    id: 'sua', ten: 'Sửa thuốc', ham: 'async function update(user, medicationId, form) {', thuoc: goc,
    buoc: [
      { d: 'async function update(', say: 'Lần này nhận <code>medicationId</code>: sửa <b>dòng thuốc nào</b>. Người dùng đổi liều Amlodipin từ 1 viên thành 2 viên.', tay: 'medicationId = "m1"\nform = {\n  name: "Amlodipin 5 mg",\n  dose: "2 viên", …\n}' },
      { d: 'await findMyMedication(', cham: 'Đọc medications và elders', say: 'Tìm dòng <code>m1</code>, rồi kiểm thuốc này có phải của ông bà mình không. <code>medication</code> là <b>bản đang cầm trên tay</b> của dòng đó.', tay: 'medication = { name: "Amlodipin 5 mg",\n               dose: "1 viên", … }', thuoc: [canxi(), aml({ moi: 'Lấy ra' }), cuaBinh()] },
      { d: 'if (!medication.active)', say: 'Thuốc đã ngừng thì không cho sửa. Thuốc này còn uống nên đi tiếp.', tay: 'medication.active = true  → được đi tiếp', thuoc: goc },
      { d: 'checkForm(form);', say: 'Soát các ô vừa gõ, giống lúc thêm.', tay: 'form: mọi ô đều đúng  → được đi tiếp' },
      { d: 'medication.set(', say: 'Đổi trên bản đang cầm: liều thành 2 viên. <b>Nhìn xuống bảng: vẫn là 1 viên.</b> Database chưa biết gì.', tay: 'medication = { name: "Amlodipin 5 mg",\n               dose: "2 viên", … }   ← đã đổi' },
      { d: 'await medication.save();', cham: 'Ghi vào medications', say: '<code>save()</code> mới là ghi thật, giống bấm Lưu trong Excel. Quên dòng này thì app báo xong mà mở lại vẫn thấy 1 viên.', tay: 'medication: đã lưu xong', thuoc: [canxi(), aml({ dose: '2 viên', moi: 'Vừa sửa' }), cuaBinh()] },
      { d: 'return toMedication(medication);', say: 'Trả thuốc đã sửa về cho app.', tay: 'trả về { id: "m1", dose: "2 viên", … }' },
    ],
  },
  {
    id: 'ngung', ten: 'Ngừng thuốc', ham: 'async function stop(user, medicationId) {', thuoc: goc, lieu: lieuGoc,
    buoc: [
      { d: 'async function stop(', say: 'Bấm “Ngừng thuốc”. Hàm này đụng tới <b>hai bảng</b>: lịch thuốc và các liều.', tay: 'user         = người thân\nmedicationId = "m1"' },
      { d: 'await findMyMedication(', cham: 'Đọc medications và elders', say: 'Tìm dòng <code>m1</code> và kiểm quyền.', tay: 'medication = { name: "Amlodipin 5 mg",\n               active: true, … }', thuoc: [canxi(), aml({ moi: 'Lấy ra' }), cuaBinh()] },
      { d: 'medication.active = false;', say: 'Đổi trên bản đang cầm. Bảng bên dưới vẫn là <code>true</code>.', tay: 'medication.active = false   ← đã đổi', thuoc: goc },
      { d: 'await medication.save();', cham: 'Ghi vào medications', say: 'Giờ mới ghi. Thuốc <b>không bị xóa</b>, chỉ đánh dấu đã ngừng, để còn xem lại lịch sử.', tay: 'medication: đã lưu xong', thuoc: [canxi(), aml({ active: 'false', moi: 'Vừa sửa' }), cuaBinh()] },
      { d: 'await MedicationLog.deleteMany(', cham: 'Xóa trong medication_logs', say: 'Xóa các liều của thuốc này đang <b>chờ uống</b>, để lát nữa không báo nhầm là bỏ liều. Liều hôm qua đã uống thì giữ.', tay: 'điều kiện xóa:\n  medicationId = "m1"  VÀ  status = "PENDING"', thuoc: [canxi(), aml({ active: 'false' }), cuaBinh()], lieu: [lieuGoc[0], { ...lieuGoc[1], xoa: true, moi: 'Vừa xóa' }] },
      { d: 'return toMedication(medication);', say: 'Trả thuốc về, app vẽ lại danh sách.', tay: 'trả về { id: "m1", active: false, … }', lieu: [lieuGoc[0]] },
    ],
  },
];

// Bốn việc với database: [việc, lệnh, giống Excel, file, đoạn cần tìm]
const lenh = [
  ['Thêm', '.create({ … })', 'Gõ thêm một dòng mới', F.sMed, 'await Medication.create({ ...fields'],
  ['Đọc nhiều dòng', '.find({ điều kiện })', 'Lọc ra các dòng đúng điều kiện', F.sMed, 'await Medication.find({ elderId: elder._id })'],
  ['Đọc một dòng', '.findById(id)', 'Tìm đúng một dòng theo id', F.sMed, 'await Medication.findById(medicationId)'],
  ['Sửa', 'đổi giá trị rồi .save()', 'Sửa ô rồi bấm Lưu', F.sMed, 'medication.active = false;'],
  ['Xóa', '.deleteMany({ điều kiện })', 'Xóa các dòng đúng điều kiện', F.sMed, 'await MedicationLog.deleteMany({ medicationId: medication._id'],
];

// Ký hiệu hay làm rối mắt
const kyHieu = [
  ['Medication và medication', 'Chữ <b>M hoa</b> là cả bảng. Chữ <b>m thường</b> là một dòng đang cầm trên tay. Thêm <b>s</b> (<code>medications</code>) là nhiều dòng.', F.sMed, 'await Medication.findById(medicationId)'],
  ['{ elderId: elder._id }', 'Điều kiện lọc. Bên trái là <b>tên cột</b>, bên phải là <b>giá trị cần tìm</b>: lấy các dòng có cột elderId bằng id của bà Hoa.', F.sMed, 'await Medication.find({ elderId: elder._id })'],
  ['...fields', 'Ba chấm = đổ hết các ô trong <code>fields</code> vào đây, khỏi viết lại từng ô.', F.sMed, 'await Medication.create({ ...fields'],
  ['.sort({ scheduledAt: 1 })', 'Sắp xếp. <code>1</code> là nhỏ lên trước (sớm trước), <code>-1</code> là lớn lên trước (mới trước).', F.sMed, '.sort({ scheduledAt: 1 })'],
  ['.map(toMedication)', 'Với từng phần tử trong danh sách, chạy hàm <code>toMedication</code>.', F.sMed, 'return medications.map(toMedication);'],
  ['$lte, $gte', '<code>$lte</code> là nhỏ hơn hoặc bằng, <code>$gte</code> là lớn hơn hoặc bằng. Dùng khi lọc theo ngày giờ.', F.sMed, 'startDate: { $lte: date }'],
  ['$or: [ A, B ]', 'Đúng A <b>hoặc</b> đúng B là lấy.', F.sMed, '$or: [{ endDate: null }'],
  ['medication.endDate || null', 'Có ngày kết thúc thì lấy ngày đó, không có thì trả <code>null</code> (trống).', F.sMed, 'endDate: medication.endDate || null,'],
];

// Tự luyện: [file, đoạn code, đáp án]
const luyen = [
  [F.sEld, 'await Elder.find({ familyId: user._id', '<b>Đọc</b> bảng <code>elders</code>: lấy các ông bà đang hoạt động của người thân này, xếp theo tên.'],
  [F.sMed, 'await MedicationLog.find({ elderId: elder._id, scheduledAt: inDay(date) })', '<b>Đọc</b> bảng <code>medication_logs</code>: các liều của một ông bà trong một ngày, giờ sớm xếp trước.'],
  [F.sEld, 'elder.set(readElderInput(body));', '<b>Chưa chạm database.</b> Mới đổi trên bản đang cầm. Dòng ngay dưới, <code>await elder.save()</code>, mới ghi.'],
  [F.sRec, 'await MedicalRecord.create({', '<b>Thêm</b> một dòng vào bảng <code>medical_records</code>: một lần khám mới.'],
  [F.sRec, 'await record.deleteOne();', '<b>Xóa</b> đúng một dòng: lần khám đang cầm trong biến <code>record</code>. Chữ thường, nên nó xóa một dòng chứ không phải cả bảng.'],
];

module.exports = { chay, lenh, kyHieu, luyen };
