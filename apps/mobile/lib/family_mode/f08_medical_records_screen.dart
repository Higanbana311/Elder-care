// SCR-F08 — Hồ sơ y tế (FR-11). API #18 GET /elders/:id/medical-records
// Nhóm theo loại, mỗi mục: nội dung 2 dòng, ngày ghi nhận, 📎 nếu có tệp. Chạm mục → F09 sửa, nút "+" → F09 thêm.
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

  final String elderId;

  @override
  State<MedicalRecordsScreen> createState() => _MedicalRecordsScreenState();
}

class _MedicalRecordsScreenState extends State<MedicalRecordsScreen> with SecureScreen {
  List<dynamic>? records; // đã xếp ngày ghi nhận mới trước (backend)
  String? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/medical-records');
      if (mounted) {
        setState(() {
          records = data;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> openForm([Map<String, dynamic>? record]) async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => MedicalRecordFormScreen(elderId: widget.elderId, record: record)),
    );
    load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Hồ sơ y tế')),
      floatingActionButton: records == null || records!.isEmpty
          ? null
          : FloatingActionButton(onPressed: openForm, tooltip: 'Thêm', child: const Icon(Icons.add)),
      body: buildBody(),
    );
  }

  Widget buildBody() {
    final list = records;
    if (list == null) {
      return Center(
        child: error == null
            ? const CircularProgressIndicator()
            : Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(error!),
                  TextButton(onPressed: load, child: const Text('Thử lại')),
                ],
              ),
      );
    }
    if (list.isEmpty) {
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

    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 88),
        children: [
          for (final type in medicalTypeLabels.keys)
            if (list.any((r) => r['type'] == type)) ...[
              Padding(
                padding: const EdgeInsets.only(top: 16, bottom: 4),
                child: Text(medicalTypeLabels[type]!, style: Theme.of(context).textTheme.titleMedium),
              ),
              for (final r in list.where((r) => r['type'] == type))
                Card(
                  child: ListTile(
                    title: Text(r['medicalHistory'], maxLines: 2, overflow: TextOverflow.ellipsis),
                    subtitle: Text(formatDate(r['recordDate']), style: const TextStyle(color: textMuted)),
                    trailing: r['file'] != null ? const Icon(Icons.attach_file, semanticLabel: 'Có tệp đính kèm') : null,
                    onTap: () => openForm(r),
                  ),
                ),
            ],
        ],
      ),
    );
  }
}
