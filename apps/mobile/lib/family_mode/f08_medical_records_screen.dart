// SCR-F08 — Hồ sơ y tế (FR-11). API #18 GET /elders/:id/medical-records
// Nhóm theo loại, mỗi mục: nội dung 2 dòng, ngày ghi nhận, 📎 nếu có tệp. Chạm mục → F09 sửa, nút "+" → F09 thêm.
//
// Mở từ: F06 (trang người cao tuổi) → mục "Hồ sơ y tế".
// Gọi máy chủ: GET /elders/:id/medical-records (lấy danh sách hồ sơ).
//
// Luồng chính:
//   Bước 1: Mở màn → tải danh sách hồ sơ (hiện vòng xoay trong lúc chờ).
//   Bước 2: Lỗi → hiện câu lỗi + nút "Thử lại". Chưa có hồ sơ → hiện lời mời + nút "Thêm".
//   Bước 3: Có hồ sơ → hiện theo từng nhóm (Bệnh nền, Dị ứng...). Kéo xuống để tải lại.
//   Bước 4: Chạm một mục → mở F09 để sửa. Bấm "+" → mở F09 để thêm.
//   Bước 5: Quay về từ F09 → tự tải lại danh sách.
//
// Màn này có dữ liệu nhạy cảm nên dùng SecureScreen: chặn chụp / quay màn hình.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/secure_screen.dart';
import '../shared/theme.dart';
import 'f09_medical_record_form_screen.dart';

// Thứ tự nhóm và nhãn (FSD SCR-F08)
const medicalTypeLabels = {
  'CHRONIC': 'Bệnh nền',
  'HISTORY': 'Tiền sử bệnh',
  'ALLERGY': 'Dị ứng',
  'MEDICATION': 'Thuốc đang dùng',
  'CHECKUP': 'Kết quả khám sức khỏe',
  'OTHER': 'Khác',
};

class MedicalRecordsScreen extends StatefulWidget {
  const MedicalRecordsScreen({super.key, required this.elderId});

  final String elderId; // id người già đang xem

  @override
  State<MedicalRecordsScreen> createState() => _MedicalRecordsScreenState();
}

// "with SecureScreen": gắn thêm khả năng chặn chụp màn hình khi màn này đang mở.
class _MedicalRecordsScreenState extends State<MedicalRecordsScreen> with SecureScreen {
  // ---------- Trạng thái của màn hình ----------
  List<dynamic>? records; // danh sách hồ sơ, đã xếp ngày ghi nhận mới trước (backend). null = chưa tải xong
  String? error; // câu lỗi khi tải thất bại. null = không có lỗi

  // initState: chạy 1 lần khi màn hình vừa được tạo → bắt đầu tải dữ liệu.
  @override
  void initState() {
    super.initState();
    loadRecords();
  }

  // ---------- Gọi máy chủ ----------

  // Tải danh sách hồ sơ. Chạy khi mở màn, khi bấm "Thử lại", khi kéo xuống, khi quay về từ F09.
  // async/await: chờ máy chủ trả lời mà không làm đứng app.
  // try / on ApiError catch: nếu máy chủ báo lỗi thì nhảy vào nhánh catch.
  Future<void> loadRecords() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/medical-records');
      // mounted: màn hình còn đang mở không (người dùng có thể đã thoát trong lúc chờ).
      if (mounted) {
        // setState: đổi dữ liệu rồi báo Flutter vẽ lại màn hình.
        setState(() {
          records = data;
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      if (mounted) setState(() => error = apiError.message);
    }
  }

  // ---------- Chuyển màn ----------

  // Mở F09: không truyền record = thêm mới, có record = sửa mục đó. Quay về thì tải lại.
  // Navigator.push: mở màn mới đè lên; await chờ tới khi màn đó đóng lại.
  Future<void> openForm([Map<String, dynamic>? record]) async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => MedicalRecordFormScreen(elderId: widget.elderId, record: record)),
    );
    loadRecords();
  }

  // ---------- Giao diện ----------

  // Khung màn hình: thanh tiêu đề, nút "+" (ẩn khi đang tải hoặc chưa có hồ sơ), phần thân.
  @override
  Widget build(BuildContext context) {
    final hasNoRecords = records == null || records!.isEmpty;
    return Scaffold(
      appBar: AppBar(title: const Text('Hồ sơ y tế')),
      floatingActionButton: hasNoRecords
          ? null
          : FloatingActionButton(onPressed: openForm, tooltip: 'Thêm', child: const Icon(Icons.add)),
      body: buildBody(),
    );
  }

  // Phần thân: chọn vẽ đang tải / lỗi, danh sách trống, hoặc danh sách hồ sơ.
  Widget buildBody() {
    final recordList = records;
    if (recordList == null) return buildLoadingOrError();
    if (recordList.isEmpty) return buildEmptyState();
    return buildRecordList(recordList);
  }

  // Chưa có dữ liệu: vòng xoay khi đang tải, hoặc câu lỗi + nút "Thử lại".
  Widget buildLoadingOrError() {
    return Center(
      child: error == null
          ? const CircularProgressIndicator()
          : Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(error!),
                TextButton(onPressed: loadRecords, child: const Text('Thử lại')),
              ],
            ),
    );
  }

  // Chưa có hồ sơ nào: lời giải thích + nút "Thêm".
  Widget buildEmptyState() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'Chưa có hồ sơ y tế. Thông tin này giúp trung tâm xử lý sự cố chính xác hơn.',
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            FilledButton(onPressed: openForm, child: const Text('Thêm')),
          ],
        ),
      ),
    );
  }

  // Danh sách hồ sơ chia nhóm theo loại (theo thứ tự trong medicalTypeLabels); nhóm trống thì bỏ qua.
  // RefreshIndicator: kéo danh sách xuống để tải lại.
  Widget buildRecordList(List<dynamic> recordList) {
    return RefreshIndicator(
      onRefresh: loadRecords,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 88),
        children: [
          for (final type in medicalTypeLabels.keys)
            if (recordList.any((record) => record['type'] == type)) ...[
              buildGroupTitle(type),
              for (final record in recordList.where((record) => record['type'] == type)) buildRecordCard(record),
            ],
        ],
      ),
    );
  }

  // Tiêu đề một nhóm, vd "Dị ứng".
  Widget buildGroupTitle(String type) {
    return Padding(
      padding: const EdgeInsets.only(top: 16, bottom: 4),
      child: Text(medicalTypeLabels[type]!, style: Theme.of(context).textTheme.titleMedium),
    );
  }

  // Thẻ một hồ sơ: nội dung (tối đa 2 dòng), ngày ghi nhận, biểu tượng 📎 nếu có tệp. Chạm → sửa.
  Widget buildRecordCard(dynamic record) {
    final hasFile = record['file'] != null;
    return Card(
      child: ListTile(
        title: Text(record['medicalHistory'], maxLines: 2, overflow: TextOverflow.ellipsis),
        subtitle: Text(formatDate(record['recordDate']), style: const TextStyle(color: textMuted)),
        trailing: hasFile ? const Icon(Icons.attach_file, semanticLabel: 'Có tệp đính kèm') : null,
        onTap: () => openForm(record),
      ),
    );
  }
}
