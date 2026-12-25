// Các bước giải thích cho màn cũ của phần 2. st = ở đâu: app | api (cửa vào) | svc (nghiệp vụ) | db | band (vòng tay).
// find = đoạn chữ có ở ĐÚNG 1 dòng của file; build.js tự tìm số dòng.
module.exports = {
 "ho-so": [
  {
   "name": "Thêm hồ sơ (bấm \"Lưu hồ sơ\")",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f04_family_home.dart",
     "find": "label: const Text('Thêm'),",
     "title": "F04: bấm nút \"Thêm\"",
     "say": "Ở màn danh sách người già, người thân bấm nút <b>Thêm</b> ở góc dưới. App mở F05, các ô còn trống."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f05_elder_form_screen.dart",
     "find": "'fullName': nameController.text.trim(),",
     "title": "F05: gom các ô thành một gói dữ liệu",
     "say": "Bấm <b>Lưu hồ sơ</b> chạy hàm <code>saveElder()</code>. Hàm lấy chữ trong từng ô (controller của ô nhập) gom vào một Map tên <code>body</code>. Bệnh đã tick gửi dạng danh sách mã."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f05_elder_form_screen.dart",
     "find": "final createdElder = await callApi('POST', '/elders', body);",
     "title": "F05: gọi POST /elders",
     "say": "Thêm mới thì gọi <code>POST /elders</code>, sửa thì gọi <code>PUT /elders/:id</code> (dòng ngay phía trên). <code>await</code> nghĩa là chờ backend trả lời, màn hình không bị đứng."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/shared/api_client.dart",
     "find": "headers['Authorization'] = 'Bearer ${session.token}';",
     "title": "callApi gắn \"thẻ ra vào\" rồi gửi qua mạng",
     "say": "Mọi màn hình đều gọi chung hàm <code>callApi()</code>. Hàm này gắn token đăng nhập của người thân vào header <code>Authorization</code>, rồi thư viện Dio gửi yêu cầu HTTP tới backend. Dữ liệu đi dưới dạng JSON."
    },
    {
     "st": "api",
     "file": "backend/src/app.js",
     "find": "app.use('/api/v1/elders', require('./routes/elders.routes'));",
     "title": "app.js: chia đường theo địa chỉ",
     "say": "Backend Express nhận yêu cầu. Địa chỉ bắt đầu bằng <code>/api/v1/elders</code> nên chuyển cho file <code>elders.routes.js</code>. Trước đó yêu cầu đã qua bộ chống spam (300 lần / phút / IP) và <code>express.json()</code> đổi chữ JSON thành object <code>req.body</code>."
    },
    {
     "st": "api",
     "file": "backend/src/routes/elders.routes.js",
     "find": "// #11 Thêm NCT",
     "title": "elders.routes: POST / → controller.create",
     "say": "File route chỉ khai \"địa chỉ nào → hàm nào\". <code>POST /</code> (tức <code>POST /elders</code>) gọi <code>controller.create</code>. Số #11 là số API trong api-spec."
    },
    {
     "st": "svc",
     "file": "backend/src/controllers/elders.controller.js",
     "find": "res.status(201).json({ data: await eldersService.create(user, req.body) });",
     "title": "Controller: kiểm đăng nhập rồi giao cho service",
     "say": "Controller rất mỏng: kiểm ai đang gọi, đưa <code>req.body</code> cho service, nhận kết quả và trả về mã 201 (đã tạo) kèm <code>{ data }</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/services/auth.service.js",
     "find": "if (!user || user.tokenVersion !== payload.tv) throw new AppError('AUTH_TOKEN_INVALID');",
     "title": "checkLogin: ai đang gọi?",
     "say": "Controller luôn gọi <code>authService.checkLogin(req)</code> ở dòng đầu. Hàm đọc token, tìm người dùng trong collection <code>users</code>. Token sai, hết hạn hoặc đã đăng xuất thì trả lỗi <code>AUTH_TOKEN_INVALID</code>, app tự về màn đăng nhập.",
     "db": "Đọc users (tìm theo id trong token)"
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "fullName: check.fullName(fullName),",
     "title": "Service: kiểm từng ô",
     "say": "Hàm <code>readElderInput()</code> kiểm mọi ô theo quy tắc V-xxx trong SRS: họ tên, ngày sinh, CCCD, địa chỉ ≤ 300 ký tự, số điện thoại, mã bệnh có trong danh sách 21 bệnh… Ô nào sai thì gom lại, ném lỗi <code>VALIDATION_ERROR</code> kèm danh sách ô sai."
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "idNumber: idNumber || null,",
     "title": "Service: làm sạch dữ liệu trước khi lưu",
     "say": "Bỏ khoảng trắng thừa, ô để trống thì lưu <code>null</code>. Danh sách bệnh lưu thành một mảng mã bệnh, ví dụ <code>[\"HYPERTENSION\", \"DIABETES\"]</code>."
    },
    {
     "st": "db",
     "file": "backend/src/services/elders.service.js",
     "find": "const elder = await Elder.create({ ...data, familyId: user._id });",
     "title": "Ghi vào MongoDB: collection elders",
     "say": "Mongoose thêm một document mới vào collection <code>elders</code>. <code>familyId</code> = id người thân đang đăng nhập, nhờ đó sau này chỉ người này xem được hồ sơ (QT-02).",
     "db": "elders  + 1 document\n{\n  _id: ObjectId(\"6761…a1\"),\n  fullName: \"Nguyễn Thị Hoa\",\n  dob: ISODate(\"1948-03-15\"),\n  gender: \"FEMALE\", bloodType: \"O\",\n  address: \"12 Lê Lợi, Quận 1, TP.HCM\",\n  phone: \"0912000009\",\n  idNumber: \"079148000123\",\n  conditions: [\"HYPERTENSION\", \"DIABETES\"],\n  familyHistory: \"Mẹ bị tai biến\",\n  treatment: \"Amlodipin 5 mg: 1 viên sáng\",\n  note: \"Hay quên, đi lại chậm\",\n  familyId: ObjectId(\"<id người thân>\"),\n  device: null,  status: \"ACTIVE\",\n  createdAt, updatedAt\n}"
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "return toElder(elder, null);",
     "title": "Service: đổi document thành dữ liệu trả về",
     "say": "Hàm <code>toElder()</code> chọn các trường cần trả, tính tuổi, gắn trạng thái máy, vòng tay, camera. Gói mới tạo chưa có nên <code>plan = null</code>."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f05_elder_form_screen.dart",
     "find": "Navigator.pushReplacement(context, MaterialPageRoute(builder: (_) => ElderScreen(elderId: createdElder['id'])));",
     "title": "App: báo \"Đã thêm\" và mở F06",
     "say": "App nhận <code>data</code>, hiện thông báo \"Đã thêm người cao tuổi\", rồi mở F06 của người vừa tạo bằng <code>id</code> backend trả về."
    }
   ]
  },
  {
   "name": "Lỗi: bỏ trống họ tên",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f05_elder_form_screen.dart",
     "find": "final createdElder = await callApi('POST', '/elders', body);",
     "title": "Gửi form có họ tên rỗng",
     "say": "Người thân quên nhập họ tên rồi bấm <b>Lưu hồ sơ</b>. App vẫn gửi lên, việc kiểm tra chính nằm ở backend."
    },
    {
     "st": "svc",
     "loi": true,
     "file": "backend/src/services/elders.service.js",
     "find": "fullName: check.fullName(fullName),",
     "title": "Service phát hiện ô sai",
     "say": "<code>check.fullName(\"\")</code> trả câu lỗi. <code>throwIfInvalid</code> thấy có ô sai nên ném <code>AppError(\"VALIDATION_ERROR\")</code> kèm danh sách ô. Không có gì được ghi vào database."
    },
    {
     "st": "api",
     "loi": true,
     "file": "backend/src/app.js",
     "find": "return res.status(err.status).json({ error: { code: err.code, message: err.message, details: err.details } });",
     "title": "app.js: một chỗ xử lý lỗi duy nhất",
     "say": "Mọi lỗi nghiệp vụ đều chạy về đây và được đóng gói cùng một dạng, mã HTTP 400."
    },
    {
     "st": "app",
     "loi": true,
     "file": "apps/mobile/lib/shared/api_client.dart",
     "find": "throw ApiError(err['code'], err['message'], err['details']);",
     "title": "callApi đổi thành ApiError",
     "say": "Hàm <code>callApi</code> thấy phần <code>error</code> nên ném <code>ApiError</code> để màn hình bắt."
    },
    {
     "st": "app",
     "loi": true,
     "file": "apps/mobile/lib/family_mode/f05_elder_form_screen.dart",
     "find": "fieldErrors = {for (final field in _fields) field: apiError.fieldError(field)};",
     "title": "F05 hiện chữ đỏ dưới ô Họ và tên",
     "say": "Màn F05 lấy câu lỗi theo tên ô (<code>fieldError(\"fullName\")</code>) và vẽ lại; kèm thông báo \"Vui lòng kiểm tra các ô báo đỏ\"."
    }
   ]
  },
  {
   "name": "Xóa hồ sơ",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f05_elder_form_screen.dart",
     "find": "await callApi('DELETE', '/elders/${widget.elder!['id']}');",
     "title": "F05: bấm \"Xóa hồ sơ người cao tuổi\" → xác nhận \"Xóa\"",
     "say": "App hỏi lại \"Xóa hồ sơ {tên}? Máy NCT sẽ bị gỡ, camera và hồ sơ y tế bị xóa.\" Bấm <b>Xóa</b> thì gửi <code>DELETE /elders/:id</code>, không có body."
    },
    {
     "st": "api",
     "file": "backend/src/routes/elders.routes.js",
     "find": "// #14 Xóa NCT (xóa mềm)",
     "title": "Route: DELETE /:id → controller.remove",
     "say": "Route khai đúng một dòng cho thao tác xóa."
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "if (hasOpenIncident || (await billingService.hasPaidTime(elder._id))) throw new AppError('ELDER_HAS_ACTIVE_SUBSCRIPTION');",
     "title": "Service: còn gói hoặc sự cố thì không cho xóa",
     "say": "Quy tắc QT-12: người già còn gói đã trả tiền hoặc đang có sự cố mở thì báo <code>ELDER_HAS_ACTIVE_SUBSCRIPTION</code>."
    },
    {
     "st": "db",
     "file": "backend/src/services/elders.service.js",
     "find": "elder.status = 'DELETED';",
     "title": "Xóa mềm: chỉ đổi trạng thái",
     "say": "Document không bị xóa khỏi database mà đổi <code>status</code> thành <code>DELETED</code> và ghi <code>deletedAt</code>, để còn tra lịch sử sự cố cũ. Mọi truy vấn khác đều lọc <code>status: \"ACTIVE\"</code> nên hồ sơ biến mất khỏi app.",
     "db": "elders: status \"ACTIVE\" → \"DELETED\", deletedAt = bây giờ, device = null"
    },
    {
     "st": "db",
     "file": "backend/src/services/elders.service.js",
     "find": "await camerasService.removeAllOfElder(elder._id);",
     "title": "Dọn dữ liệu đi kèm",
     "say": "Xóa hết camera, hồ sơ y tế (kèm tệp trên Cloudinary) và trả vòng tay về kho (<code>IN_STOCK</code>).",
     "db": "cameras: xóa của người này · medical_records: xóa · wearables: ASSIGNED → IN_STOCK"
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f05_elder_form_screen.dart",
     "find": "showToast(context, 'Đã xóa hồ sơ', success: true);",
     "title": "App: \"Đã xóa hồ sơ\"",
     "say": "Backend trả mã 204 (thành công, không có nội dung). App báo đã xóa và quay về danh sách."
    }
   ]
  }
 ],
 "y-te": [
  {
   "name": "Thêm lần khám có ảnh giấy khám",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f06_elder_screen.dart",
     "find": "'Hồ sơ y tế',",
     "title": "F06: chạm dòng \"Hồ sơ y tế\"",
     "say": "Ở trang người già, nhóm <b>Khác</b>, chạm <b>Hồ sơ y tế</b> để mở F08."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f08_medical_records_screen.dart",
     "find": "label: const Text('Thêm lần khám'),",
     "title": "F08: bấm \"Thêm lần khám\"",
     "say": "F08 mở F09, các ô còn trống."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f09_medical_record_form_screen.dart",
     "find": "final photo = await ImagePicker().pickImage(source: ImageSource.camera, imageQuality: 80);",
     "title": "F09: chụp ảnh giấy khám",
     "say": "Bấm <b>Chụp ảnh</b> mở camera điện thoại (thư viện image_picker), ảnh nén chất lượng 80%. Bấm <b>Chọn tệp</b> thì chọn JPG / PNG / PDF có sẵn."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f09_medical_record_form_screen.dart",
     "find": "final form = FormData.fromMap({",
     "title": "F09: đóng gói multipart",
     "say": "Vì có tệp nên không gửi JSON mà gửi <b>multipart/form-data</b>: mỗi ô là một phần chữ, tệp là một phần nhị phân tên <code>file</code>. Ô trống gửi chuỗi rỗng."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f09_medical_record_form_screen.dart",
     "find": "await callApi('POST', '/elders/${widget.elderId}/medical-records', form);",
     "title": "F09: gọi POST /elders/:id/medical-records",
     "say": "Sửa một lần khám thì gọi <code>PUT /medical-records/:id</code> ở dòng trên, có thêm <code>removeFile=true</code> nếu bỏ ảnh cũ."
    },
    {
     "st": "api",
     "file": "backend/src/routes/elders.routes.js",
     "find": "uploadOne('file'),",
     "title": "Route: chạy multer trước controller",
     "say": "Route này chèn <code>uploadOne(\"file\")</code> trước controller: middleware multer đọc phần tệp, đặt vào <code>req.file</code>, các ô chữ vào <code>req.body</code>."
    },
    {
     "st": "api",
     "file": "backend/src/utils/media.js",
     "find": "const uploadOne = (field) =>",
     "title": "utils/media.js: multer giữ tệp trong RAM",
     "say": "Tệp không ghi xuống ổ đĩa máy chủ, chỉ nằm trong bộ nhớ. Quá 5 MB thì multer tự báo lỗi ô <code>file</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/controllers/medicalRecords.controller.js",
     "find": "res.status(201).json({ data: await medicalRecordsService.create(user, req.params.id, req.body, req.file) });",
     "title": "Controller: đưa body + file cho service",
     "say": "<code>req.params.id</code> là id người già lấy từ địa chỉ."
    },
    {
     "st": "svc",
     "file": "backend/src/utils/access.js",
     "find": "if (user.role === 'FAMILY' && elder.familyId.toString() === me) return elder;",
     "title": "canAccessElder: đúng người già của mình chưa?",
     "say": "Mọi API có <code>:id</code> người già đều qua hàm này. Người thân chỉ được đụng vào người già có <code>familyId</code> là mình, sai thì <code>FORBIDDEN</code>.",
     "db": "Đọc elders theo _id"
    },
    {
     "st": "svc",
     "file": "backend/src/services/medicalRecords.service.js",
     "find": "const n = Number(String(raw).replace(',', '.')); // người Việt hay gõ 52,5",
     "title": "Service: đọc số, nhận cả dấu phẩy",
     "say": "Multipart nên mọi ô đều là chữ. Service đổi \"56,5\" thành số 56.5 và kiểm khoảng hợp lệ (cân nặng 20–250 kg, huyết áp tâm thu 50–300…)."
    },
    {
     "st": "svc",
     "file": "backend/src/services/medicalRecords.service.js",
     "find": "if (!hasResult && !hasFile) errors.exam =",
     "title": "Phải có ít nhất 1 kết quả hoặc ảnh",
     "say": "Không nhập ô nào và không có ảnh thì báo lỗi ô <code>exam</code>: \"Nhập ít nhất một kết quả khám hoặc đính kèm ảnh giấy khám\"."
    },
    {
     "st": "db",
     "file": "backend/src/services/medicalRecords.service.js",
     "find": "const saved = await media.upload(file.buffer, { folder: 'eldercare/medical/' + elderId });",
     "title": "Tải ảnh lên Cloudinary trước",
     "say": "Ảnh được đẩy lên Cloudinary vào thư mục theo người già, chế độ <b>authenticated</b>: không ai mở được nếu không có link có chữ ký. Cloudinary trả lại mã tệp (<code>publicId</code>).",
     "db": "Cloudinary: + eldercare/medical/6761…a1/abc123.jpg"
    },
    {
     "st": "db",
     "file": "backend/src/services/medicalRecords.service.js",
     "find": "const record = await MedicalRecord.create({ ...data, elderId: elder._id, file: saved, createdBy: user._id });",
     "title": "Ghi vào collection medical_records",
     "say": "Một document cho một lần khám. Nếu bước này lỗi, khối <code>catch</code> ngay dưới xóa ảnh vừa tải để không có tệp mồ côi.",
     "db": "medical_records  + 1 document\n{\n  elderId: ObjectId(\"6761…a1\"),\n  recordDate: ISODate(\"2026-11-20\"),\n  exam: { bpSys: 150, bpDia: 90, pulse: 82, … },\n  file: { publicId: \"eldercare/medical/6761…a1/abc123\",\n          resourceType: \"image\", format: \"jpg\",\n          bytes: 1234567, originalName: \"giaykham.jpg\" },\n  createdBy: ObjectId(\"<id người thân>\"),\n  createdAt, updatedAt\n}"
    },
    {
     "st": "svc",
     "file": "backend/src/services/medicalRecords.service.js",
     "find": "? { url: media.signedUrl(r.file), format: r.file.format, bytes: r.file.bytes, originalName: r.file.originalName }",
     "title": "Trả về: kết quả khám + link ảnh có hạn",
     "say": "<code>toRecord()</code> lấy kết quả khám, tính BMI, và tạo link tải ảnh có chữ ký, hết hạn sau 60 phút (CFG-15). Link lộ ra ngoài cũng chỉ dùng được 1 giờ."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f09_medical_record_form_screen.dart",
     "find": "showToast(context, 'Đã lưu', success: true);",
     "title": "App: \"Đã lưu\", về F08",
     "say": "F08 tự tải lại danh sách: lần khám mới nhất lên đầu, huyết áp ≥ 140/90 tô đỏ."
    }
   ]
  },
  {
   "name": "Nhân viên theo dõi xem trên CMS (C05)",
   "steps": [
    {
     "st": "app",
     "file": "cms/src/pages/monitor/C05ElderPage.jsx",
     "find": "callApi('GET', `/elders/${id}/medical-records`),",
     "title": "C05: CMS tải hồ sơ y tế",
     "say": "Trang C05 trên web CMS (React) gọi 3 API cùng lúc khi mở: hồ sơ người già, hồ sơ y tế, 5 sự cố gần nhất."
    },
    {
     "st": "svc",
     "file": "backend/src/utils/access.js",
     "find": "if (user.role === 'MONITOR' && (!elder.assignedTo || elder.assignedTo.toString() === me)) return elder;",
     "title": "Nhân viên chỉ xem người già được giao",
     "say": "Vai trò <code>MONITOR</code>: được xem nếu <code>assignedTo</code> là mình hoặc chưa giao cho ai. Admin bị chặn hẳn (không xem dữ liệu sức khỏe — NFR-16)."
    },
    {
     "st": "db",
     "file": "backend/src/services/medicalRecords.service.js",
     "find": "const records = await MedicalRecord.find({ elderId: elder._id }).sort({ recordDate: -1, createdAt: -1 });",
     "title": "Đọc medical_records, mới nhất trước",
     "say": "Truy vấn theo <code>elderId</code>, có index <code>{ elderId: 1, recordDate: -1 }</code> nên nhanh.",
     "db": "Đọc medical_records"
    },
    {
     "st": "svc",
     "file": "backend/src/services/medicalRecords.service.js",
     "find": "const exam = r.exam || {};",
     "title": "Chuẩn bị dữ liệu trả về",
     "say": "Lấy kết quả khám, ô nào bỏ trống thì trả <code>null</code>, tính thêm BMI rồi gửi về CMS."
    }
   ]
  }
 ],
 "gan-may": [
  {
   "name": "Gắn máy (máy người thân hiện QR → máy người già quét)",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f06_elder_screen.dart",
     "find": "onTap: () => openScreen(PairCodeScreen(elderId: widget.elderId)),",
     "title": "F06: chạm ô \"Máy người cao tuổi\"",
     "say": "Ô hiện <b>Chưa gắn · Chạm để gắn máy</b>. Chạm vào mở F07."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f07_pair_code_screen.dart",
     "find": "final data = await callApi('POST', '/elders/${widget.elderId}/pair-code');",
     "title": "F07: xin mã gắn máy",
     "say": "Vừa mở F07, app gọi <code>POST /elders/:id/pair-code</code>, không gửi body."
    },
    {
     "st": "api",
     "file": "backend/src/routes/elders.routes.js",
     "find": "router.post('/:id/pair-code'",
     "title": "Route #15",
     "say": "Chuyển tới <code>controller.createPairCode</code>, rồi tới service."
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "const code = randomToken(16);",
     "title": "Sinh mã ngẫu nhiên 16 byte",
     "say": "Dùng bộ sinh số ngẫu nhiên an toàn của Node (<code>crypto.randomBytes</code>), đổi sang chữ base64url để nhét được vào QR. Hạn = bây giờ + 5 phút (CFG-01)."
    },
    {
     "st": "db",
     "file": "backend/src/services/elders.service.js",
     "find": "elder.pairCodeHash = sha256(code); // DB chỉ giữ bản băm, mã thật chỉ trả 1 lần ở đây",
     "title": "Lưu BẢN BĂM của mã, không lưu mã thật",
     "say": "Database chỉ giữ SHA-256 của mã. Ai đọc trộm database cũng không dựng lại được mã để gắn máy lạ. Tạo mã mới thì ghi đè, mã cũ mất hiệu lực.",
     "db": "elders: pairCodeHash = \"9f2c…(64 ký tự hex)\", pairCodeExpiresAt = bây giờ + 5 phút"
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "return { code, qrText: 'eldercare://pair?code=' + code, expiresAt };",
     "title": "Trả mã thật về (chỉ một lần)",
     "say": "Mã thật chỉ xuất hiện trong câu trả lời này."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f07_pair_code_screen.dart",
     "find": "QrImageView(data: qrText!, size: 260),",
     "title": "Vẽ mã QR và đồng hồ đếm ngược",
     "say": "Thư viện qr_flutter vẽ chuỗi <code>qrText</code> thành ảnh QR. Đồng hồ \"Còn m:ss\" chạy mỗi giây; hết giờ thì hiện <b>Mã đã hết hạn</b> và nút <b>Tạo mã mới</b>."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/e01_pair_screen.dart",
     "find": "return uri.queryParameters['code'];",
     "title": "E01 (máy người già): camera đọc QR",
     "say": "Máy người già mở app lần đầu, chưa có khóa nên vào E01. Thư viện mobile_scanner đọc QR; app chỉ nhận chuỗi đúng dạng <code>eldercare://pair?code=…</code>, QR khác thì bỏ qua."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/e01_pair_screen.dart",
     "find": "final data = await callApi('POST', '/device/pair', {'code': code});",
     "title": "E01: gửi mã lên POST /device/pair",
     "say": "API duy nhất của máy người già không cần khóa (vì chưa có)."
    },
    {
     "st": "api",
     "file": "backend/src/app.js",
     "find": "app.use('/api/v1/device/pair', limiter(60 * 1000, 10));",
     "title": "Chống dò mã: 10 lần / phút / IP",
     "say": "API này không cần đăng nhập nên bị giới hạn riêng, kẻ xấu không thể thử hàng loạt mã."
    },
    {
     "st": "api",
     "file": "backend/src/routes/device.routes.js",
     "find": "// #42 Máy NCT gửi mã vừa quét được từ QR",
     "title": "device.routes: POST /pair",
     "say": "Chuyển tới <code>device.controller.pair</code> → <code>deviceService.pair()</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/services/device.service.js",
     "find": "const key = randomToken(32);",
     "title": "Sinh khóa thiết bị 32 byte",
     "say": "Đây là \"chìa khóa\" riêng của máy người già, dùng cho mọi lần gọi sau."
    },
    {
     "st": "db",
     "file": "backend/src/services/device.service.js",
     "find": "{ pairCodeHash: sha256(code), pairCodeExpiresAt: { $gt: now }, status: 'ACTIVE' },",
     "title": "Tìm mã: băm rồi so, còn hạn mới tính",
     "say": "Backend băm mã vừa nhận, tìm người già có <code>pairCodeHash</code> trùng và <code>pairCodeExpiresAt</code> còn lớn hơn bây giờ. Tìm và ghi trong <b>một lệnh</b> <code>findOneAndUpdate</code>, nên hai máy quét cùng lúc thì chỉ một máy thắng.",
     "db": "Đọc elders theo pairCodeHash + hạn"
    },
    {
     "st": "db",
     "file": "backend/src/services/device.service.js",
     "find": "$set: { device: { keyHash: sha256(key), pairedAt: now, lastSeenAt: now, offlineNotified: false } },",
     "title": "Ghi máy mới, xóa mã",
     "say": "Ghi đè object <code>device</code> (máy cũ nếu có mất hiệu lực ngay) và xóa mã QR (<code>$unset</code>) để mã chỉ dùng được 1 lần.",
     "db": "elders (cùng document):\n  device: {\n    keyHash: \"c71e…(SHA-256 của khóa)\",\n    pairedAt: ISODate(\"2026-12-19T03:01:12Z\"),\n    lastSeenAt: ISODate(\"2026-12-19T03:01:12Z\"),\n    offlineNotified: false\n  }\n  pairCodeHash, pairCodeExpiresAt: (đã xóa)"
    },
    {
     "st": "svc",
     "file": "backend/src/services/device.service.js",
     "find": "return { deviceKey: key, elder: { id: elder.id, fullName: elder.fullName } };",
     "title": "Trả khóa thật về máy người già",
     "say": "Khóa thật chỉ đi qua mạng đúng lần này, database không có."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/shared/session.dart",
     "find": "await _store.write(key: 'deviceKey', value: key);",
     "title": "Máy người già cất khóa vào bộ nhớ an toàn",
     "say": "<code>flutter_secure_storage</code> lưu vào Android Keystore (mã hóa bởi hệ điều hành). Lần mở app sau, <code>main.dart</code> thấy có khóa thì vào thẳng E03. Sau đó app mở E02."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f07_pair_code_screen.dart",
     "find": "'/elders/${widget.elderId}/pair-status?since=${Uri.encodeQueryComponent(since)}',",
     "title": "Trong lúc đó F07 hỏi mỗi 2 giây",
     "say": "Máy người thân không biết khi nào máy người già quét, nên cứ 2 giây hỏi <code>GET /pair-status?since=…</code> (kỹ thuật \"polling\"). <code>since</code> = lúc tạo mã."
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "return { paired: !!pairedAt && pairedAt > sinceDate, pairedAt };",
     "title": "Backend: máy gắn sau lúc tạo mã chưa?",
     "say": "So <code>device.pairedAt</code> với <code>since</code>. Đã gắn sau mốc đó → <code>paired: true</code>."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f07_pair_code_screen.dart",
     "find": "showToast(context, 'Đã gắn máy', success: true);",
     "title": "F07: \"Đã gắn máy\", về F06",
     "say": "F06 tải lại, ô Máy người cao tuổi đổi thành <b>Đang hoạt động</b>."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/shared/push.dart",
     "find": "final path = session.deviceKey != null ? '/device/push-token' : '/me/push-token';",
     "title": "E03: gửi push token của máy người già",
     "say": "Bấm <b>Xong</b> ở E02 thì vào E03. E03 lấy token Firebase của máy và gửi <code>PUT /device/push-token</code> (kèm <code>X-Device-Key</code>) để backend gửi thông báo đẩy tới máy này được."
    },
    {
     "st": "db",
     "file": "backend/src/services/device.service.js",
     "find": "elder.device.fcmToken = fcmToken;",
     "title": "Lưu push token vào elders.device",
     "say": "Từ giờ backend tìm token ở đây khi cần gửi push cho máy người già (ví dụ <code>WEARABLE_CHANGED</code>).",
     "db": "elders: device.fcmToken = \"fG7d…\""
    }
   ]
  },
  {
   "name": "Gỡ máy",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f06_elder_screen.dart",
     "find": "await callApi('DELETE', '/elders/${widget.elderId}/device');",
     "title": "F06: \"Gỡ máy\" → xác nhận \"Gỡ máy\"",
     "say": "Chạm ô máy đang gắn mở bảng chọn, bấm <b>Gỡ máy</b>. Hộp thoại: \"Điện thoại người cao tuổi sẽ không gửi SOS được nữa cho tới khi gắn lại.\""
    },
    {
     "st": "db",
     "file": "backend/src/services/elders.service.js",
     "find": "// #17 DELETE /elders/:id/device",
     "title": "Service: xóa object device",
     "say": "Hàm <code>unpairDevice</code> đặt <code>elder.device = null</code> rồi lưu. Khóa băm biến mất.",
     "db": "elders: device = null"
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/e03_elder_home.dart",
     "find": "final data = await callApi('GET', '/device/me');",
     "title": "Máy người già vẫn hỏi định kỳ",
     "say": "E03 gọi <code>GET /device/me</code> lúc mở và mỗi 60 giây, kèm khóa cũ."
    },
    {
     "st": "svc",
     "loi": true,
     "file": "backend/src/services/device.service.js",
     "find": "if (!elder) throw new AppError('DEVICE_KEY_INVALID');",
     "title": "checkDevice: không có máy nào mang khóa này",
     "say": "Không còn document nào có <code>device.keyHash</code> khớp → lỗi 401 <code>DEVICE_KEY_INVALID</code>."
    },
    {
     "st": "app",
     "loi": true,
     "file": "apps/mobile/lib/elder_mode/e03_elder_home.dart",
     "find": "await session.clearDeviceKey();",
     "title": "Máy người già xóa khóa, về E01",
     "say": "Ngắt vòng tay, xóa khóa khỏi bộ nhớ an toàn, mở lại màn quét QR."
    }
   ]
  },
  {
   "name": "Lỗi: mã đã hết hạn",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/e01_pair_screen.dart",
     "find": "final data = await callApi('POST', '/device/pair', {'code': code});",
     "title": "Quét mã cũ",
     "say": "Mã tạo lúc 10:00, quét lúc 10:06."
    },
    {
     "st": "svc",
     "loi": true,
     "file": "backend/src/services/device.service.js",
     "find": "if (!elder) throw new AppError('PAIR_CODE_INVALID');",
     "title": "Không có mã còn hạn",
     "say": "Điều kiện <code>pairCodeExpiresAt: { $gt: now }</code> không khớp nên không có document nào được cập nhật."
    },
    {
     "st": "app",
     "loi": true,
     "file": "apps/mobile/lib/elder_mode/e01_pair_screen.dart",
     "find": "textToSpeech.speak(e.message);",
     "title": "E01 đọc câu lỗi thành tiếng",
     "say": "Người già có thể không đọc rõ chữ nên app dùng flutter_tts đọc tiếng Việt. Người thân bấm <b>Tạo mã mới</b> ở F07."
    }
   ]
  }
 ],
 "vong-tay": [
  {
   "name": "Ghép vòng → máy người già tự nối Bluetooth",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f06_elder_screen.dart",
     "find": "onTap: () => openScreen(WearableScreen(elderId: widget.elderId)),",
     "title": "F06: chạm ô \"Vòng tay\"",
     "say": "Không có gói Advanced thì ô bị khóa \"Cần Advanced\"."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f13_wearable_screen.dart",
     "find": "label: const Text('Quét mã vòng'),",
     "title": "F13: \"Quét mã vòng\" (hoặc \"Nhập mã\")",
     "say": "Camera đọc QR trên hộp vòng, lấy ra mã vòng."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f13_wearable_screen.dart",
     "find": "await callApi('POST', '/elders/${widget.elderId}/wearable', {'wearableCode': code});",
     "title": "F13: POST /elders/:id/wearable",
     "say": "Chỉ gửi đúng một trường."
    },
    {
     "st": "api",
     "file": "backend/src/routes/elders.routes.js",
     "find": "// #27 Ghép vòng tay (cần Advanced) · #28 gỡ vòng tay (vòng về kho)",
     "title": "Route #27 → controller.pairWearable",
     "say": "Controller gọi <code>wearablesService.pair()</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/services/wearables.service.js",
     "find": "if (await assignedOf(elder._id)) throw new AppError('WEARABLE_NOT_AVAILABLE'); // mỗi NCT 1 vòng",
     "title": "Kiểm gói Advanced, mỗi người 1 vòng",
     "say": "Dòng trên kiểm gói: không có Advanced còn hạn → <code>PLAN_REQUIRED</code>. Dòng này: người già đã có vòng → <code>WEARABLE_NOT_AVAILABLE</code>.",
     "db": "Đọc subscriptions (gói), wearables theo elderId"
    },
    {
     "st": "db",
     "file": "backend/src/services/wearables.service.js",
     "find": "{ code: wearableCode.trim().toUpperCase(), status: 'IN_STOCK' },",
     "title": "Tìm vòng còn trong kho",
     "say": "Điều kiện: đúng mã (viết hoa) <b>và</b> đang <code>IN_STOCK</code>. Vòng đã giao cho người khác hoặc hỏng thì không khớp.",
     "db": "Đọc wearables theo code + status"
    },
    {
     "st": "db",
     "file": "backend/src/services/wearables.service.js",
     "find": "$set: { status: 'ASSIGNED', elderId: elder._id, offlineNotified: false },",
     "title": "Chuyển vòng sang người già",
     "say": "Cùng lệnh <code>findOneAndUpdate</code>: đổi trạng thái, gắn <code>elderId</code>, xóa số liệu cũ (pin, đeo, lần cuối thấy).",
     "db": "wearables (EC-0001):\n  status: \"IN_STOCK\" → \"ASSIGNED\"\n  elderId: ObjectId(\"6761…a1\")\n  battery, worn, lastSeenAt: (xóa, chờ dữ liệu mới)"
    },
    {
     "st": "db",
     "file": "backend/src/services/wearables.service.js",
     "find": "await logEvent(w._id, 'PAIR', {",
     "title": "Ghi lịch sử vòng: wearable_events",
     "say": "Mỗi lần vòng đổi trạng thái thêm 1 dòng (chỉ thêm, không sửa), Admin xem ở C12 → Chi tiết.",
     "db": "wearable_events + { wearableId, action: \"PAIR\", fromStatus: \"IN_STOCK\", toStatus: \"ASSIGNED\", elderId, reason: \"Người thân ghép vòng\", by: <id người thân> }"
    },
    {
     "st": "db",
     "file": "backend/src/services/wearables.service.js",
     "find": "w._id); // máy NCT nối vòng ngay; push lỗi chỉ ghi log",
     "title": "Đẩy thông báo WEARABLE_CHANGED tới máy người già",
     "say": "Không chờ máy người già tự hỏi (60 giây), backend gửi push qua Firebase Cloud Messaging tới <code>elders.device.fcmToken</code>."
    },
    {
     "st": "db",
     "file": "backend/src/services/notifications.service.js",
     "find": "const bad = await push.send([token], { type, id: refId, body: BODIES[type] });",
     "title": "FCM chuyển push tới điện thoại",
     "say": "Gói push chỉ có loại + id, không có tên hay chỉ số sức khỏe (đi qua máy chủ Google). Token chết thì xóa khỏi database."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/e03_elder_home.dart",
     "find": "sub = pushEvents.stream.listen((data) {",
     "title": "E03 nhận push → tải lại",
     "say": "Có push bất kỳ là E03 gọi lại <code>load()</code> ngay."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/e03_elder_home.dart",
     "find": "BandService.instance.setCode(data['wearableCode']);",
     "title": "E03: GET /device/me → lấy mã vòng",
     "say": "Gọi <code>GET /device/me</code> kèm khóa thiết bị, nhận <code>wearableCode</code> rồi đưa cho dịch vụ Bluetooth <code>BandService</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/services/device.service.js",
     "find": "wearableCode: band ? band.code : null,",
     "title": "Backend trả mã vòng đang gán",
     "say": "Lấy từ <code>wearables</code> có <code>elderId</code> = người già này. Gỡ vòng thì trường này thành <code>null</code>, máy người già tự ngắt Bluetooth."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "await FlutterBluePlus.startScan(withNames: [target], timeout: const Duration(seconds: 30));",
     "title": "Máy người già quét Bluetooth theo TÊN",
     "say": "Thư viện flutter_blue_plus quét thiết bị BLE có tên đúng bằng mã vòng, mỗi lượt 30 giây, không thấy thì nghỉ 10 giây rồi quét lại."
    },
    {
     "st": "band",
     "file": "firmware/band/band.ino",
     "find": "Bluefruit.setName(BAND_CODE);",
     "title": "Vòng tay quảng bá tên \"EC-0001\"",
     "say": "Firmware đặt tên quảng bá BLE = <code>BAND_CODE</code> (mỗi vòng nạp một mã, trùng với <code>wearables.code</code> in trên hộp)."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "if (codeValue != target) {",
     "title": "Nối rồi đọc lại mã cho chắc",
     "say": "Nối xong, máy đọc đặc tính <code>wearableCode</code> (UUID 4ec10002-…). Mã đọc được khác thì ngắt, quét tiếp — tránh nối nhầm vòng của nhà bên cạnh."
    },
    {
     "st": "band",
     "file": "firmware/band/band.ino",
     "find": "codeChr.write(BAND_CODE, strlen(BAND_CODE));",
     "title": "Vòng trả mã trong đặc tính code",
     "say": "Firmware ghi sẵn mã vào đặc tính để máy đọc."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f13_wearable_screen.dart",
     "find": "poll = Timer.periodic(const Duration(seconds: 5), (_) => load());",
     "title": "F13 hỏi lại mỗi 5 giây",
     "say": "Khi máy người già bắt đầu gửi dữ liệu (luồng FR-31), <code>wearables.lastSeenAt</code> được cập nhật, F13 đổi từ \"Chưa kết nối\" sang <b>Đã kết nối</b>, hiện pin và đang đeo."
    }
   ]
  }
 ],
 "nhip-tim": [
  {
   "name": "Một nhịp tim đi từ cổ tay vào MongoDB",
   "steps": [
    {
     "st": "band",
     "file": "firmware/band/band.ino",
     "find": "if (nowWorn != worn) { worn = nowWorn; wornAt = millis(); notify8(wornChr, worn); }",
     "title": "Vòng biết đang đeo hay không",
     "say": "Cảm biến chiếu hồng ngoại; áp vào da thì lượng hồng ngoại dội lại cao (≥ 50 000). Trạng thái đổi thì vòng báo ngay qua đặc tính <code>worn</code>."
    },
    {
     "st": "band",
     "file": "firmware/band/band.ino",
     "find": "hrm.notify(m, 2);",
     "title": "Vòng gửi nhịp tim qua Bluetooth",
     "say": "Dùng đặc tính Heart Rate chuẩn quốc tế (UUID 0x2A37): 2 byte, byte cờ <code>0x06</code> + số nhịp. Vòng lấy số giữa của 9 lần đo gần nhất để bỏ số nhiễu, và chỉ gửi khi đã đeo ổn định 5 giây."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "_bpm = (v[0] & 1) == 0 ? v[1] : v[1] | (v[2] << 8);",
     "title": "Máy người già đọc 2 byte thành số",
     "say": "Bit 0 của byte cờ = 0 nghĩa là nhịp tim 8 bit nằm ở byte thứ 2. Máy nhớ số này và thời điểm nhận (<code>_bpmAt</code>)."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "_tick = Timer.periodic(_sampleEvery, (_) => _sample());",
     "title": "Đồng hồ 1 giây (CFG-04)",
     "say": "Mỗi giây gọi <code>_sample()</code> một lần. Dịch vụ nền (thông báo cố định) giữ app chạy cả khi tắt màn hình."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "_buffer.add({",
     "title": "Thêm 1 bản ghi vào hàng đợi",
     "say": "Mỗi bản ghi có nhịp tim, SpO2, đang đeo, pin, thời điểm đo thật (giờ UTC). Không đeo, hoặc 30 giây chưa có số mới thì <code>bpm = null</code> — không bao giờ gửi lại số cũ."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "await callApi('POST', '/device/heart-rate', {'readings': batch});",
     "title": "Gửi lô ≤ 300 bản ghi cũ nhất",
     "say": "Bình thường mỗi lô chỉ có 1 bản ghi. Mất mạng thì hàng đợi dồn lại (tối đa 3600 = 1 giờ), có mạng lại thì mỗi giây gửi bù 300 bản."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/shared/api_client.dart",
     "find": "headers['X-Device-Key'] = session.deviceKey!;",
     "title": "Máy người già gửi kèm khóa thiết bị",
     "say": "Máy người già không có tài khoản. Nó chứng minh \"tôi là máy đã gắn\" bằng khóa thiết bị lưu trong bộ nhớ an toàn, gửi trong header <code>X-Device-Key</code>. Chỉ các đường dẫn <code>/device/*</code> mới gửi khóa này."
    },
    {
     "st": "api",
     "file": "backend/src/routes/device.routes.js",
     "find": "// #46 Nhịp tim từ vòng tay (cần Advanced + vòng đã ghép); gửi bù tối đa 1200 bản ghi / 1 giờ",
     "title": "device.routes: POST /heart-rate",
     "say": "Chuyển tới <code>device.controller.heartRate</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/controllers/device.controller.js",
     "find": "res.json({ data: await heartRateService.ingest(elder, req.body) });",
     "title": "Controller: kiểm máy rồi giao cho heartRate.service",
     "say": "Dòng trên là <code>checkDevice(req)</code> để biết máy của người già nào."
    },
    {
     "st": "svc",
     "file": "backend/src/services/device.service.js",
     "find": "const elder = await Elder.findOne({ 'device.keyHash': sha256(key), status: 'ACTIVE' });",
     "title": "checkDevice: khóa này của máy nào?",
     "say": "Backend băm khóa vừa nhận bằng SHA-256 rồi tìm người già có <code>device.keyHash</code> trùng. Không thấy (máy đã bị gỡ, hoặc người thân đã gắn máy khác) thì trả <code>DEVICE_KEY_INVALID</code>.",
     "db": "Đọc elders theo device.keyHash"
    },
    {
     "st": "db",
     "file": "backend/src/services/device.service.js",
     "find": "elder.device.lastSeenAt = new Date();",
     "title": "Ghi nhận máy người già còn sống",
     "say": "Mỗi lần máy gọi API, <code>device.lastSeenAt</code> được cập nhật (tối đa 30 giây một lần cho đỡ ghi database). Đây là căn cứ của trạng thái \"máy mất kết nối\".",
     "db": "elders: device.lastSeenAt = bây giờ, device.offlineNotified = false"
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "(r.bpm === null || (Number.isInteger(r.bpm) && r.bpm >= 20 && r.bpm <= 250)) &&",
     "title": "Kiểm từng bản ghi",
     "say": "bpm 20–250 hoặc null, SpO2 70–100, pin 0–100, thời điểm không cũ hơn 1 giờ và không ở tương lai quá 1 phút. Một bản sai là từ chối cả lô."
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "if (!band) throw new AppError('WEARABLE_NOT_AVAILABLE');",
     "title": "Cần gói Advanced và vòng đang ghép",
     "say": "Không có → lỗi; máy người già xóa hàng đợi và tạm dừng gửi tới lần hỏi <code>/device/me</code> kế.",
     "db": "Đọc subscriptions, wearables"
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "const worn = rows.filter((r) => r.worn && r.bpm !== null);",
     "title": "Chỉ giữ bản ghi đang đeo và có số",
     "say": "Bản không đeo vẫn dùng để cập nhật trạng thái vòng (bước sau), nhưng không lưu vào bảng nhịp tim."
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "await HeartRateReading.insertMany(worn.map((r) => ({ time: r.time, meta: { elderId: elder._id, wearableId: band._id }, bpm: r.bpm, spo2: r.spo2 })));",
     "title": "Lưu vào heart_rate_readings",
     "say": "Đây là <b>time-series collection</b> của MongoDB: tối ưu cho dữ liệu theo thời gian, tự xóa sau 30 ngày (TTL, CFG-08).",
     "db": "heart_rate_readings  + 1 document\n{\n  time: ISODate(\"2026-12-19T03:10:05Z\"),\n  meta: { elderId: ObjectId(\"6761…a1\"), wearableId: ObjectId(\"…\") },\n  bpm: 78,\n  spo2: 97\n}"
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "const set = { battery: last.battery, worn: last.worn, lastSeenAt: last.time, offlineNotified: false };",
     "title": "Cập nhật trạng thái vòng",
     "say": "Lấy bản ghi mới nhất của lô: pin, đang đeo, lần cuối thấy. F13, F14, C04 đọc các trường này.",
     "db": "wearables (EC-0001): battery = 85, worn = true, lastSeenAt = 03:10:05, offlineNotified = false"
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "if (lowBattery) await notifications.notify([elder.familyId], 'WEARABLE_LOW_BATTERY', elder._id, { elderId: elder._id, battery: last.battery });",
     "title": "Pin < 20% → báo người thân (1 lần / ngày)",
     "say": "Ghi 1 dòng vào <code>notifications</code> và gửi push \"Vòng tay sắp hết pin.\"",
     "db": "notifications + { userId: <người thân>, type: \"WEARABLE_LOW_BATTERY\", content: \"Vòng tay của Nguyễn Thị Hoa sắp hết pin (còn 18%).\" }"
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "time: { $gt: new Date(end.getTime() - C.HR_WINDOW_MINUTES * 60e3), $lte: end },",
     "title": "Đọc lại 2 phút gần nhất",
     "say": "Lấy mọi bản ghi đang đeo trong 2 phút (CFG-03) tính tới bản mới nhất vừa nhận.",
     "db": "Đọc heart_rate_readings: 2 phút gần nhất của người già"
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "if (rows.every((r) => r.bpm > high)) return 'HIGH';",
     "title": "Quy tắc ngưỡng: tất cả đều cao (hoặc đều thấp)",
     "say": "Cần ít nhất 6 bản ghi, và <b>mọi</b> bản đều > 130 (hoặc đều < 45). Chỉ một bản bình thường xen vào là không tính — tránh báo nhầm do nhiễu. Không dùng AI, giải thích được."
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "await incidentsService.raise(elder._id, 'HEART_RATE', { series: window.map((r) => ({ bpm: r.bpm, time: r.time })) });",
     "title": "Bất thường → tạo sự cố HEART_RATE",
     "say": "Chuỗi nhịp tim 2 phút được lưu vào sự cố để nhân viên xem. Đã có sự cố nhịp tim đang mở thì chỉ cập nhật chuỗi, không báo lại. (Phần xử lý sự cố là Phần 4–5.)",
     "db": "incidents + { elderId, sources: [{ source: \"HEART_RATE\" }], heartRateSeries: [...], status: \"NEW\" }  → CMS kêu"
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "return { accepted: worn.length };",
     "title": "Trả số bản ghi đã nhận",
     "say": "Bản không đeo không được tính."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "_buffer.removeRange(0, batch.length);",
     "title": "Máy người già xóa phần đã gửi",
     "say": "Chỉ xóa khỏi hàng đợi khi backend đã nhận. Lỗi mạng thì giữ lại để lần sau gửi bù."
    }
   ]
  },
  {
   "name": "Mất mạng: giữ lại rồi gửi bù",
   "steps": [
    {
     "st": "app",
     "loi": true,
     "file": "apps/mobile/lib/shared/api_client.dart",
     "find": "throw ApiError('NETWORK', 'Không có kết nối mạng. Vui lòng thử lại.', null);",
     "title": "Không tới được server → lỗi NETWORK",
     "say": "Dio không nhận được phản hồi nào."
    },
    {
     "st": "app",
     "loi": true,
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "if (e.code != 'NETWORK') {",
     "title": "Lỗi mạng thì KHÔNG xóa hàng đợi",
     "say": "Chỉ khi backend từ chối thật (hết gói, vòng bị gỡ, dữ liệu quá cũ) mới bỏ đệm."
    },
    {
     "st": "app",
     "loi": true,
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "if (_buffer.length > _maxBuffer) _buffer.removeRange(0, _buffer.length - _maxBuffer);",
     "title": "Giữ tối đa 1 giờ",
     "say": "Quá 3600 bản thì bỏ bản cũ nhất (backend cũng không nhận bản cũ hơn 1 giờ)."
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": ".sort((a, b) => a.time - b.time);",
     "title": "Backend sắp lại theo thời gian thật",
     "say": "Bản ghi gửi bù giữ nguyên <code>time</code> lúc đo nên biểu đồ vẫn đúng giờ."
    }
   ]
  }
 ],
 "xem-nhip-tim": [
  {
   "name": "Mở F14: số trực tiếp và biểu đồ",
   "steps": [
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f06_elder_screen.dart",
     "find": "onTap: () => openScreen(HeartRateScreen(elderId: widget.elderId)),",
     "title": "F06: chạm ô \"Nhịp tim\"",
     "say": "Ô này cũng tự hỏi số mới nhất mỗi giây khi F06 đang mở."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f14_heart_rate_screen.dart",
     "find": "Timer.periodic(const Duration(seconds: 1), (_) => loadLatest()),",
     "title": "F14: hẹn giờ 1 giây",
     "say": "Ba đồng hồ: số mới nhất mỗi giây, biểu đồ mỗi phút, chữ \"cập nhật n giây trước\" mỗi giây."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f14_heart_rate_screen.dart",
     "find": "final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate/latest');",
     "title": "GET /elders/:id/heart-rate/latest",
     "say": "Không có body; id người già nằm trong địa chỉ."
    },
    {
     "st": "api",
     "file": "backend/src/routes/elders.routes.js",
     "find": "router.get('/:id/heart-rate/latest'",
     "title": "Route #30",
     "say": "→ <code>controller.heartRateLatest</code> → <code>heartRateService.latest()</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "const elder = await canAccessElder(user, elderId);",
     "title": "Kiểm quyền + gói Advanced",
     "say": "<code>canAccessElder</code> (người thân của người này / nhân viên được giao), rồi kiểm gói Advanced; không có → <code>PLAN_REQUIRED</code>, app hiện thẻ khóa."
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "const r = await HeartRateReading.findOne({ 'meta.elderId': elderId }).sort({ time: -1 });",
     "title": "Lấy bản ghi mới nhất",
     "say": "Sắp theo thời gian giảm dần, lấy 1 bản. Index <code>{ meta.elderId: 1, time: -1 }</code> làm việc này rất nhanh.",
     "db": "Đọc heart_rate_readings (1 bản mới nhất)"
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "return { ...((await latestOf(elder._id)) || { bpm: null }), wearable };",
     "title": "Trả số + trạng thái vòng",
     "say": "<code>abnormal</code> = ngoài 45–130. <code>wearable.state</code> tính từ <code>lastSeenAt</code>: trong 2 phút là ONLINE."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f14_heart_rate_screen.dart",
     "find": "final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate?range=$range');",
     "title": "Biểu đồ: GET /heart-rate?range=1h|24h|7d",
     "say": "Bấm nút <b>1 giờ / 24 giờ / 7 ngày</b> đổi <code>range</code> rồi tải lại."
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "'24h': { ms: 86400e3, unit: 'minute', binSize: 10 },",
     "title": "Mỗi khoảng gộp một kiểu",
     "say": "1 giờ: mỗi điểm = 1 phút · 24 giờ: mỗi điểm = 10 phút · 7 ngày: mỗi điểm = 1 giờ. Nhờ vậy app không phải tải hàng chục nghìn bản ghi."
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "{ $group: { _id: { $dateTrunc: { date: '$time', unit, binSize } }, avg: { $avg: '$bpm' }, min: { $min: '$bpm' }, max: { $max: '$bpm' } } },",
     "title": "MongoDB tự gộp (aggregation)",
     "say": "<code>$dateTrunc</code> làm tròn thời điểm xuống đầu phút / 10 phút / giờ, rồi <code>$group</code> tính trung bình, thấp nhất, cao nhất của mỗi nhóm. Song song đếm số bản ngoài ngưỡng.",
     "db": "Aggregate heart_rate_readings → ~144 điểm cho 24 giờ"
    },
    {
     "st": "svc",
     "file": "backend/src/services/heartRate.service.js",
     "find": "points: points.map((p) => ({ time: p._id, avg: Math.round(p.avg), min: p.min, max: p.max })),",
     "title": "Trả danh sách điểm",
     "say": "App vẽ đường trung bình + vạch thấp–cao, chấm đỏ chỗ ngoài ngưỡng."
    },
    {
     "st": "app",
     "file": "cms/src/pages/monitor/C05ElderPage.jsx",
     "find": "const timer = setInterval(loadLatest, 1000) // CFG-04",
     "title": "C05 trên CMS dùng y hệt 2 API này",
     "say": "Thẻ nhịp tim ở C05 (React) cũng hỏi số mới nhất mỗi giây và gọi cùng API biểu đồ. Backend phân biệt người thân / nhân viên qua token, quyền kiểm ở <code>canAccessElder</code>."
    }
   ]
  }
 ],
 "trang-thai": [
  {
   "name": "Vòng tay tắt → người thân nhận 1 thông báo",
   "steps": [
    {
     "st": "svc",
     "file": "backend/src/server.js",
     "find": "deviceMonitor.start(); // FR-33: báo mất kết nối vòng tay / máy NCT",
     "title": "Backend khởi động việc chạy nền",
     "say": "Ngay khi mở cổng, server bật <code>deviceMonitor</code>."
    },
    {
     "st": "svc",
     "file": "backend/src/jobs/deviceMonitor.js",
     "find": "setInterval(() => checkOnce().catch((err) => console.error('deviceMonitor lỗi:', err.message)), 60000);",
     "title": "Mỗi 60 giây chạy checkOnce()",
     "say": "Lỗi một lượt chỉ ghi log, lượt sau chạy tiếp."
    },
    {
     "st": "svc",
     "file": "backend/src/jobs/deviceMonitor.js",
     "find": "const cutoff = new Date(Date.now() - C.OFFLINE_AFTER_MINUTES * 60000);",
     "title": "Mốc: 2 phút trước",
     "say": "Thiết bị có <code>lastSeenAt</code> trước mốc này coi là mất kết nối (QT-10)."
    },
    {
     "st": "db",
     "file": "backend/src/jobs/deviceMonitor.js",
     "find": "const bands = await Wearable.find({ status: 'ASSIGNED', lastSeenAt: { $lt: cutoff }, offlineNotified: { $ne: true } });",
     "title": "Tìm vòng tay im lặng, chưa báo",
     "say": "Điều kiện <code>offlineNotified ≠ true</code> giúp không báo lặp mỗi phút.",
     "db": "Đọc wearables"
    },
    {
     "st": "db",
     "file": "backend/src/jobs/deviceMonitor.js",
     "find": "const r = await Wearable.updateOne({ _id: b._id, offlineNotified: { $ne: true } }, { offlineNotified: true });",
     "title": "Đánh dấu TRƯỚC rồi mới báo",
     "say": "Chỉ báo khi lệnh này thật sự sửa được document (<code>modifiedCount</code>), nên hai lượt chạy chồng nhau cũng chỉ báo 1 lần.",
     "db": "wearables: offlineNotified = true"
    },
    {
     "st": "db",
     "file": "backend/src/services/notifications.service.js",
     "find": "await Notification.insertMany(userIds.map((userId) => ({ userId, type, refId, title: 'ElderCare', content })));",
     "title": "Lưu thông báo cho người thân",
     "say": "Dòng này hiện ở F20 của người thân, có tên người già.",
     "db": "notifications + { userId, type: \"DEVICE_OFFLINE\", refId: <elderId>, content: \"Vòng tay của Nguyễn Thị Hoa đã mất kết nối.\" }"
    },
    {
     "st": "db",
     "file": "backend/src/services/notifications.service.js",
     "find": "const bad = await push.send(users.flatMap((u) => u.fcmTokens), { type, id: refId, body });",
     "title": "Gửi push tới mọi máy của người thân",
     "say": "Câu trên màn khóa chung chung \"Một thiết bị đã mất kết nối.\" (không lộ tên). Chạm vào mở F06."
    },
    {
     "st": "db",
     "file": "backend/src/jobs/deviceMonitor.js",
     "find": "const elders = await Elder.find({ status: 'ACTIVE', 'device.lastSeenAt': { $lt: cutoff }, 'device.offlineNotified': { $ne: true } });",
     "title": "Làm tương tự với máy người già",
     "say": "<code>device.lastSeenAt</code> do <code>checkDevice</code> cập nhật mỗi khi máy người già gọi API (ít nhất mỗi 60 giây nhờ <code>GET /device/me</code>).",
     "db": "Đọc elders → device.offlineNotified = true → notify \"Điện thoại của … đã mất kết nối.\""
    },
    {
     "st": "svc",
     "file": "backend/src/services/cameras.service.js",
     "find": "const online = await imou.isOnline(cam.serial).catch(() => null);",
     "title": "Camera Imou: hỏi cloud Imou",
     "say": "Cùng lượt 60 giây, backend hỏi cloud Imou camera có online không. (Camera RTSP do dịch vụ AI báo qua <code>PUT /internal/cameras/:id/status</code>.)"
    },
    {
     "st": "db",
     "file": "backend/src/services/cameras.service.js",
     "find": "if (status === 'OFFLINE') await notifications.notify([elder.familyId], 'DEVICE_OFFLINE', elder._id, { elderId: elder._id, device: `Camera \"${cam.name}\"` });",
     "title": "Camera vừa chuyển sang OFFLINE → báo",
     "say": "Chỉ báo khi trạng thái thật sự đổi. Đồng thời bắn Socket.IO để dòng đó ở C04 của nhân viên đổi màu ngay.",
     "db": "cameras: status = \"OFFLINE\", statusChangedAt · notifications + DEVICE_OFFLINE"
    },
    {
     "st": "svc",
     "file": "backend/src/services/elders.service.js",
     "find": "return lastSeenAt && lastSeenAt.getTime() > limit ? 'ONLINE' : 'OFFLINE';",
     "title": "Hiển thị: tính lúc đọc",
     "say": "Trạng thái trả cho F06 / C04 không lưu sẵn mà tính từ <code>lastSeenAt</code> mỗi lần đọc — luôn đúng, không cần job cập nhật."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/family_mode/f06_elder_screen.dart",
     "find": "if (elder['device'] != null && elder['device']['state'] != 'ONLINE') 'Máy người cao tuổi mất kết nối',",
     "title": "F06 hiện \"Cần kiểm tra\"",
     "say": "F06 gom các vấn đề thành một bảng vàng: máy mất kết nối, vòng mất kết nối, pin < 20%, camera mất kết nối hoặc bị từ chối."
    },
    {
     "st": "db",
     "file": "backend/src/services/heartRate.service.js",
     "find": "const set = { battery: last.battery, worn: last.worn, lastSeenAt: last.time, offlineNotified: false };",
     "title": "Vòng gửi lại → mở khóa báo",
     "say": "Lần đầu có dữ liệu trở lại, <code>offlineNotified</code> về <code>false</code>; lần mất kết nối sau sẽ được báo tiếp.",
     "db": "wearables: lastSeenAt = mới, offlineNotified = false"
    }
   ]
  }
 ],
 "nga-vong-tay": [
  {
   "name": "Vòng phát hiện ngã → sự cố WEARABLE_FALL",
   "steps": [
    {
     "st": "band",
     "file": "firmware/band/band.ino",
     "find": "if (fall.step(a, now) && !cooling) {",
     "title": "Vòng đọc gia tốc 50 lần / giây",
     "say": "Thuật toán trong <code>fall.h</code> nhận độ lớn gia tốc (đơn vị g). Sau mỗi lần báo, nghỉ 30 giây mới xét tiếp."
    },
    {
     "st": "band",
     "file": "firmware/band/band.ino",
     "find": "bool wornRecently = worn || (lastWornAt && millis() - lastWornAt <= FALL_WORN_GRACE);",
     "title": "Chỉ báo khi đang đeo (hoặc vừa đeo 10 giây trước)",
     "say": "Tháo vòng thả xuống giường thì không báo nhầm. Vòng bị lệch khỏi da lúc ngã vẫn báo nhờ 10 giây ân hạn."
    },
    {
     "st": "band",
     "file": "firmware/band/band.ino",
     "find": "notify8(fallChr, 1);",
     "title": "Gửi 1 byte qua đặc tính fall",
     "say": "Đặc tính riêng của ElderCare (UUID 4ec10006-…). Nút SOS trên vòng dùng đặc tính sos (4ec10005-…) theo cách y hệt."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "listen(_fallChar, (v) => v[0] == 1 ? _alert('FALL') : null);",
     "title": "Máy người già nhận → _alert(\"FALL\")",
     "say": "Chạy cả khi tắt màn hình nhờ dịch vụ nền."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/sos.dart",
     "find": "return {'lat': p.latitude, 'lng': p.longitude, 'accuracyM': p.accuracy, 'at': p.timestamp.toUtc().toIso8601String()};",
     "title": "Lấy vị trí GPS (chờ tối đa 10 giây)",
     "say": "Không có quyền hoặc không lấy được thì gửi không vị trí."
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/sos.dart",
     "find": "final data = await callApi('POST', '/device/sos', {'location': location, 'cause': cause});",
     "title": "POST /device/sos",
     "say": "Mất mạng thì thử lại mỗi 10 giây tới khi gửi được."
    },
    {
     "st": "svc",
     "file": "backend/src/services/device.service.js",
     "find": "const elder = await Elder.findOne({ 'device.keyHash': sha256(key), status: 'ACTIVE' });",
     "title": "checkDevice: khóa này của máy nào?",
     "say": "Backend băm khóa vừa nhận bằng SHA-256 rồi tìm người già có <code>device.keyHash</code> trùng. Không thấy (máy đã bị gỡ, hoặc người thân đã gắn máy khác) thì trả <code>DEVICE_KEY_INVALID</code>.",
     "db": "Đọc elders theo device.keyHash"
    },
    {
     "st": "svc",
     "file": "backend/src/services/device.service.js",
     "find": "if (!plan || plan.tier !== 'ADVANCED') throw new AppError('PLAN_REQUIRED');",
     "title": "Ngã qua vòng cần gói Advanced",
     "say": "Không có → <code>PLAN_REQUIRED</code>, máy người già bỏ qua, không mở E04."
    },
    {
     "st": "db",
     "file": "backend/src/services/device.service.js",
     "find": "const { incident, noPlan } = await incidentsService.raise(elder._id, cause === 'FALL' ? 'WEARABLE_FALL' : 'SOS', { location: loc });",
     "title": "Tạo (hoặc gộp) sự cố nguồn WEARABLE_FALL",
     "say": "Đã có sự cố mở thì gộp thêm nguồn (QT-05), cập nhật vị trí. Nhân viên theo dõi nhận cảnh báo trên CMS.",
     "db": "incidents + { elderId, sources: [{ source: \"WEARABLE_FALL\" }], location: { lat, lng, … }, status: \"NEW\" }"
    },
    {
     "st": "app",
     "file": "apps/mobile/lib/elder_mode/band_service.dart",
     "find": "if (!HelpScreen.isOpen) navigatorKey.currentState?.push(MaterialPageRoute(builder: (_) => const HelpScreen()));",
     "title": "Mở E04 \"Phát hiện ngã — đã báo trung tâm\"",
     "say": "App được đưa lên trước màn hình và đọc câu thông báo. Người già bấm <b>Tôi ổn</b> ở E03 để tự hủy nếu báo nhầm."
    }
   ]
  }
 ]
};
