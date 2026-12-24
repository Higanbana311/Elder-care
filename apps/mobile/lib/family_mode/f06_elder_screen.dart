// SCR-F06 — Trang người cao tuổi (FR-10, FR-12, FR-33, FR-45).
// Mở từ: chạm thẻ ở F04, sau khi thêm mới ở F05, hoặc chạm thông báo đẩy (SOS chưa có gói, máy mất kết nối, vòng tay yếu pin).
// API: #12 GET /elders/:id · #30 GET /elders/:id/heart-rate/latest (chỉ khi có Advanced, mỗi 3 giây) · #17 DELETE /elders/:id/device
//
// Bố cục từ trên xuống:
//   Thanh tiêu đề: tên người cao tuổi.
//   1. Đầu trang: chữ cái đầu tên, tuổi · giới tính, địa chỉ, nhãn gói; tóm tắt sức khỏe (nhóm máu, bệnh, thuốc đang dùng).
//   2. Một dòng tình trạng chung: đỏ = có sự cố đang mở (chạm → F19), cam = có thiết bị cần xem, xanh = mọi thứ bình thường.
//   3. Lưới 4 ô "Theo dõi": Nhịp tim (F14), Vòng tay (F13), Camera (F10), Máy người cao tuổi (gắn / gỡ máy).
//      Nhịp tim, Vòng tay khi chưa có Advanced → ô mờ + ổ khóa, chạm mở bảng "Cần gói Advanced".
//   4. Nhóm "Khác": Hồ sơ y tế (F08), Gói dịch vụ (F15), Lịch sử sự cố (F18).
//
// Luồng chính:
//   Bước 1: Mở màn → gọi GET /elders/:id. Có Advanced thì gọi thêm nhịp tim mới nhất, rồi cứ 3 giây gọi lại.
//   Bước 2: Đang tải → vòng xoay. Lỗi → khung lỗi + nút thử lại.
//   Bước 3: Chạm 1 ô / 1 dòng → mở màn đó. Quay về → tải lại trang này. Kéo xuống cũng tải lại.
//   Gỡ máy: ô Máy người cao tuổi → bảng dưới → "Gỡ máy" → hỏi xác nhận → DELETE /elders/:id/device → tải lại.
import 'dart:async';

import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/error_view.dart';
import '../shared/theme.dart';
import 'f05_elder_form_screen.dart';
import 'f07_pair_code_screen.dart';
import 'f08_medical_records_screen.dart';
import 'f10_cameras_screen.dart';
import 'f13_wearable_screen.dart';
import 'f14_heart_rate_screen.dart';
import 'f15_packages_screen.dart';
import 'f18_incident_history_screen.dart';
import 'f19_incident_screen.dart';
import 'f24_medications_screen.dart';

// Màu trạng thái dùng trong màn này
const _ok = Color(0xFF2E9E5B); // xanh lá: bình thường
const _warn = Color(0xFFB26A00); // cam: cần xem

class ElderScreen extends StatefulWidget {
  const ElderScreen({super.key, required this.elderId});

  final String elderId; // mã người cao tuổi cần xem

  @override
  State<ElderScreen> createState() => _ElderScreenState();
}

// RefreshOnPush: khi có thông báo đẩy (push) tới, màn tự gọi load() để tải lại
class _ElderScreenState extends State<ElderScreen> with RefreshOnPush {
  // ---------- Trạng thái của màn hình ----------

  Map<String, dynamic>? elder; // thông tin người cao tuổi từ máy chủ · null = chưa tải xong
  Map<String, dynamic>? heartRate; // nhịp tim mới nhất (#30) · null = chưa có / không có Advanced
  ApiError? error; // lỗi khi tải · null = không có lỗi
  Timer? heartRateTimer; // gọi lại nhịp tim mỗi CFG-04 khi màn đang mở

  // initState() chạy 1 lần khi màn vừa mở → tải dữ liệu ngay
  @override
  void initState() {
    super.initState();
    load();
    heartRateTimer = Timer.periodic(const Duration(seconds: 1), (_) => loadHeartRate()); // CFG-04
  }

  @override
  void dispose() {
    heartRateTimer?.cancel();
    super.dispose();
  }

  bool get hasAdvanced => elder?['plan']?['tier'] == 'ADVANCED';

  // ---------- Gọi máy chủ ----------

  // Tải thông tin người cao tuổi (GET /elders/:id). Chạy khi mở màn, kéo xuống, quay về từ màn khác, có push.
  @override
  Future<void> load() async {
    try {
      final loadedElder = await callApi('GET', '/elders/${widget.elderId}');
      if (mounted) {
        setState(() {
          elder = loadedElder;
          error = null;
        });
      }
      await loadHeartRate();
    } on ApiError catch (apiError) {
      if (mounted) setState(() => error = apiError);
    }
  }

  // Nhịp tim mới nhất cho ô Nhịp tim. Lỗi thì bỏ qua: ô chỉ hiện chữ, không làm hỏng cả màn.
  Future<void> loadHeartRate() async {
    if (!hasAdvanced) return;
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/heart-rate/latest');
      if (mounted) setState(() => heartRate = data);
    } on ApiError {
      // giữ số cũ
    }
  }

  // Gỡ máy NCT: hỏi xác nhận → DELETE /elders/:id/device → máy NCT cũ tự về màn gắn máy (E01)
  Future<void> unpairDevice() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Gỡ máy người cao tuổi'),
        content: const Text('Điện thoại người cao tuổi sẽ không gửi SOS được nữa cho tới khi gắn lại.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Hủy')),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            style: TextButton.styleFrom(foregroundColor: danger),
            child: const Text('Gỡ máy'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await callApi('DELETE', '/elders/${widget.elderId}/device');
      if (mounted) showToast(context, 'Đã gỡ máy', success: true);
      load();
    } on ApiError catch (apiError) {
      if (mounted) showToast(context, apiError.message);
    }
  }

  // ---------- Chuyển màn ----------

  // Mở màn khác, quay về thì tải lại trang này
  Future<void> openScreen(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  // Mục cần Advanced khi chưa có gói (FSD §2.3): bảng dưới, nút "Xem gói dịch vụ" → F15
  void tapLockedItem(Map<String, dynamic> elder) =>
      showAdvancedRequired(context, () => openScreen(PackagesScreen(elderId: widget.elderId, elderName: elder['fullName'])));

  // Bảng dưới của ô Máy người cao tuổi: thông tin + Gắn máy khác + Gỡ máy
  void openDeviceSheet(Map<String, dynamic> device) {
    showModalBottomSheet(
      context: context,
      builder: (sheetContext) => Padding(
        padding: const EdgeInsets.fromLTRB(24, 24, 24, 32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Máy người cao tuổi', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            Text('Đã gắn lúc ${formatDateTime(device['pairedAt'])}'),
            Text(
              device['state'] == 'ONLINE'
                  ? 'Hoạt động ${timeAgo(device['lastSeenAt'])}'
                  : 'Mất kết nối · lần cuối ${timeAgo(device['lastSeenAt'])}',
              style: TextStyle(color: device['state'] == 'ONLINE' ? _ok : danger),
            ),
            const SizedBox(height: 20),
            FilledButton.icon(
              icon: const Icon(Icons.qr_code),
              label: const Text('Gắn máy khác'),
              onPressed: () {
                Navigator.pop(sheetContext);
                openScreen(PairCodeScreen(elderId: widget.elderId));
              },
            ),
            const SizedBox(height: 8),
            TextButton(
              style: TextButton.styleFrom(foregroundColor: danger),
              onPressed: () {
                Navigator.pop(sheetContext);
                unpairDevice();
              },
              child: const Text('Gỡ máy'),
            ),
          ],
        ),
      ),
    );
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    final elder = this.elder;
    if (elder == null) return loadingOrErrorScreen();

    return Scaffold(
      appBar: AppBar(
        title: Text(elder['fullName'], overflow: TextOverflow.ellipsis),
        actions: [
          TextButton.icon(
            icon: const Icon(Icons.edit_outlined, size: 18),
            label: const Text('Sửa'),
            onPressed: () => openScreen(ElderFormScreen(elder: elder)),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            header(elder),
            const SizedBox(height: 12),
            statusBanner(elder),
            const SizedBox(height: 20),
            sectionTitle('Theo dõi'),
            // Lưới 2 x 2: Row + Expanded cho dễ đọc, không cần GridView
            Row(
              children: [
                Expanded(child: heartRateTile(elder)),
                const SizedBox(width: 12),
                Expanded(child: wearableTile(elder)),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(child: cameraTile(elder)),
                const SizedBox(width: 12),
                Expanded(child: deviceTile(elder)),
              ],
            ),
            const SizedBox(height: 20),
            sectionTitle('Khác'),
            otherList(elder),
          ],
        ),
      ),
    );
  }

  // Màn khi chưa có dữ liệu: vòng xoay đang tải, hoặc khung lỗi có nút thử lại
  Widget loadingOrErrorScreen() {
    return Scaffold(
      appBar: AppBar(),
      body: Center(child: error == null ? const CircularProgressIndicator() : ErrorView(error!, onRetry: load)),
    );
  }

  Widget sectionTitle(String text) => Padding(
    padding: const EdgeInsets.only(left: 4, bottom: 8),
    child: Text(
      text,
      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: textMuted),
    ),
  );

  // 1. Đầu trang: vòng tròn chữ cái đầu tên + tuổi · giới tính, địa chỉ, nhãn gói; dưới là tóm tắt sức khỏe.
  // Tên đã ở thanh tiêu đề nên không lặp lại.
  Widget header(Map<String, dynamic> elder) {
    final String name = elder['fullName'];
    final initial = name.trim().split(' ').last.characters.first.toUpperCase(); // người Việt gọi theo tên cuối
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: const LinearGradient(colors: [primary, primaryStrong]),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Column(
        children: [
          Row(
            children: [
              CircleAvatar(
                radius: 30,
                backgroundColor: Colors.white,
                child: Text(
                  initial,
                  style: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold, color: primary),
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      [
                        '${elder['age']} tuổi',
                        if (genderLabels[elder['gender']] != null) genderLabels[elder['gender']]!,
                      ].join(' · '),
                      style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.white),
                    ),
                    const SizedBox(height: 2),
                    Row(
                      children: [
                        const Icon(Icons.place_outlined, size: 16, color: Colors.white70),
                        const SizedBox(width: 4),
                        Expanded(
                          child: Text(
                            elder['address'],
                            style: const TextStyle(color: Colors.white70),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    planChip(elder['plan']),
                  ],
                ),
              ),
            ],
          ),
          const Divider(color: Colors.white24, height: 24),
          healthSummary(elder),
        ],
      ),
    );
  }

  // Tóm tắt sức khỏe trong thẻ đầu trang: nhóm máu, bệnh đã khai, thuốc đang dùng. Chạm → hồ sơ y tế (F08).
  Widget healthSummary(Map<String, dynamic> elder) {
    final names = conditionNames(elder);
    Widget line(IconData icon, String text) => Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 16, color: Colors.white70),
          const SizedBox(width: 6),
          Expanded(
            child: Text(text, style: const TextStyle(color: Colors.white), maxLines: 2, overflow: TextOverflow.ellipsis),
          ),
        ],
      ),
    );
    return InkWell(
      onTap: () => openScreen(MedicalRecordsScreen(elderId: widget.elderId)),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                line(Icons.bloodtype_outlined, 'Nhóm máu ${elder['bloodType'] ?? 'chưa rõ'}'),
                line(Icons.healing_outlined, names.isEmpty ? 'Chưa khai tiền sử bệnh' : names.join(', ')),
                if (elder['treatment'] != null) line(Icons.medication_outlined, elder['treatment']),
                if (names.isEmpty && elder['treatment'] == null)
                  const Text(
                    'Chạm để khai tiền sử bệnh, giúp trung tâm cứu hộ chính xác hơn',
                    style: TextStyle(color: Colors.white70),
                  ),
              ],
            ),
          ),
          const Icon(Icons.chevron_right, color: Colors.white70),
        ],
      ),
    );
  }

  // 2. Dòng tình trạng chung — câu đầu tiên người thân đọc khi mở màn
  Widget statusBanner(Map<String, dynamic> elder) {
    final incident = elder['openIncident'];
    if (incident != null) {
      final sourceText = sourceLabels[incident['source']] ?? incident['source'];
      final statusText = incident['status'] == 'NEW' ? 'Đang chờ trung tâm' : 'Trung tâm đang xử lý';
      return banner(
        color: danger,
        icon: Icons.warning_amber_rounded,
        title: 'Có sự cố đang mở',
        lines: ['$sourceText · ${formatDateTime(incident['createdAt'])}', statusText, missionLine(incident['mission'])],
        onTap: () => openScreen(IncidentScreen(incidentId: incident['id'])),
      );
    }
    final problems = <String>[
      if (elder['device'] == null) 'Chưa gắn máy người cao tuổi',
      if (elder['device'] != null && elder['device']['state'] != 'ONLINE') 'Máy người cao tuổi mất kết nối',
      if (hasAdvanced && elder['wearable'] != null && elder['wearable']['state'] != 'ONLINE') 'Vòng tay mất kết nối',
      if (hasAdvanced && (elder['wearable']?['battery'] ?? 100) < 20) 'Vòng tay sắp hết pin',
      if ((elder['cameras'] as List).any((c) => _approved(c) && c['state'] == 'OFFLINE')) 'Có camera mất kết nối',
      if ((elder['cameras'] as List).any((c) => c['approval'] == 'REJECTED')) 'Có camera bị từ chối, cần sửa lại',
    ];
    if (problems.isNotEmpty) {
      return banner(color: _warn, icon: Icons.info_outline, title: 'Cần kiểm tra', lines: problems);
    }
    return banner(
      color: _ok,
      icon: Icons.check_circle_outline,
      title: 'Mọi thứ đang bình thường',
      lines: ['Không có sự cố, thiết bị đều đang kết nối'],
    );
  }

  // Khung màu nhạt + viền trái đậm, dùng cho dòng tình trạng
  Widget banner({required Color color, required IconData icon, required String title, required List<String> lines, VoidCallback? onTap}) {
    // ClipRRect: cắt viền trái đậm theo góc bo của khung
    return ClipRRect(
      borderRadius: BorderRadius.circular(16),
      child: Material(
        color: color.withValues(alpha: 0.08),
        child: InkWell(
          onTap: onTap,
          child: Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              border: Border(left: BorderSide(color: color, width: 5)),
            ),
            child: Row(
              children: [
                Icon(icon, color: color, size: 30),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        title,
                        style: TextStyle(color: color, fontWeight: FontWeight.bold, fontSize: 17),
                      ),
                      for (final line in lines.where((l) => l.isNotEmpty)) Text(line),
                    ],
                  ),
                ),
                if (onTap != null) Icon(Icons.chevron_right, color: color),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // Dòng nhiệm vụ cứu hộ trên khung sự cố (FSD SCR-F06) — cùng câu với dòng thời gian F19
  String missionLine(Map<String, dynamic>? mission) {
    if (mission == null) return '';
    final name = mission['responderName'] ?? 'nhân viên hiện trường';
    return switch (mission['status']) {
      'ASSIGNED' => 'Đã điều $name',
      'HANDLING' => '$name đang xử lý tại chỗ',
      'COMPLETED' => '$name đã hoàn tất',
      _ => 'Đã hủy nhiệm vụ của $name',
    };
  }

  // 3. Một ô trong lưới "Theo dõi": biểu tượng tròn màu, tên, giá trị chính, dòng phụ. locked = chưa có Advanced.
  Widget tile({
    required IconData icon,
    required String title,
    required String value,
    String? note,
    Color color = primary,
    bool locked = false,
    required VoidCallback onTap,
  }) {
    return Opacity(
      opacity: locked ? 0.55 : 1,
      child: Material(
        color: const Color(0xFFEFF4F5),
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: onTap,
          child: Container(
            height: 128,
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    CircleAvatar(
                      radius: 18,
                      backgroundColor: color.withValues(alpha: 0.14),
                      child: Icon(icon, color: color, size: 20),
                    ),
                    const Spacer(),
                    Icon(locked ? Icons.lock_outline : Icons.chevron_right, color: textMuted, size: 20),
                  ],
                ),
                const Spacer(),
                Text(title, style: const TextStyle(color: textMuted)),
                Text(
                  value,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: color),
                ),
                if (note != null)
                  Text(
                    note,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 12, color: textMuted),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // Ô Nhịp tim → F14: số đang đo, hoặc trạng thái vòng (cùng cách tính với F14)
  Widget heartRateTile(Map<String, dynamic> elder) {
    final heart = heartRate;
    if (!hasAdvanced || heart == null) {
      return tile(
        icon: Icons.favorite_border,
        title: 'Nhịp tim',
        value: hasAdvanced ? 'Đang tải…' : 'Cần Advanced',
        locked: !hasAdvanced,
        onTap: () => hasAdvanced ? openScreen(HeartRateScreen(elderId: widget.elderId)) : tapLockedItem(elder),
      );
    }
    final state = heartLiveOf(heart);
    final abnormal = heart['abnormal'] == true;
    final (String value, Color color, String? note) = switch (state) {
      HeartLive.live => (
        '${heart['bpm']} lần/phút',
        abnormal ? danger : const Color(0xFFE0322B),
        abnormal ? 'Ngoài ngưỡng' : 'Đang đo trực tiếp',
      ),
      HeartLive.measuring => ('Đang đo…', primary, null),
      HeartLive.notWorn => ('Chưa đeo vòng', textMuted, null),
      HeartLive.offline => ('Mất kết nối', danger, null),
      HeartLive.noBand => ('Chưa ghép vòng', textMuted, null),
    };
    return tile(
      icon: state == HeartLive.live ? Icons.favorite : Icons.favorite_border,
      title: 'Nhịp tim',
      value: value,
      note: note,
      color: color,
      onTap: () => openScreen(HeartRateScreen(elderId: widget.elderId)),
    );
  }

  // Ô Vòng tay → F13: trạng thái kết nối + pin
  Widget wearableTile(Map<String, dynamic> elder) {
    final wearable = elder['wearable'];
    if (!hasAdvanced) {
      return tile(icon: Icons.watch_outlined, title: 'Vòng tay', value: 'Cần Advanced', locked: true, onTap: () => tapLockedItem(elder));
    }
    final online = wearable?['state'] == 'ONLINE';
    final battery = wearable?['battery'];
    return tile(
      icon: Icons.watch_outlined,
      title: 'Vòng tay',
      value: wearable == null ? 'Chưa ghép' : wearableStateLabels[wearable['state']]!,
      note: battery == null ? null : 'Pin $battery%',
      color: wearable == null ? textMuted : (online ? _ok : danger),
      onTap: () => openScreen(WearableScreen(elderId: widget.elderId)),
    );
  }

  // Ô Camera → F10: số camera, số mất kết nối (chỉ camera đã duyệt), số bị từ chối / chờ duyệt
  Widget cameraTile(Map<String, dynamic> elder) {
    final cameras = elder['cameras'] as List;
    final offline = cameras.where((camera) => _approved(camera) && camera['state'] == 'OFFLINE').length;
    final rejected = cameras.where((camera) => camera['approval'] == 'REJECTED').length;
    final pending = cameras.where((camera) => camera['approval'] == 'PENDING').length;
    return tile(
      icon: Icons.videocam_outlined,
      title: 'Camera',
      value: cameras.isEmpty ? 'Chưa có' : '${cameras.length} camera',
      note: offline > 0
          ? '$offline mất kết nối'
          : rejected > 0
          ? '$rejected bị từ chối'
          : pending > 0
          ? '$pending chờ duyệt'
          : (cameras.isEmpty ? 'Chạm để thêm' : 'Đều đang hoạt động'),
      color: cameras.isEmpty ? textMuted : (offline > 0 || rejected > 0 ? danger : (pending > 0 ? _warn : _ok)),
      onTap: () => openScreen(CamerasScreen(elderId: widget.elderId)),
    );
  }

  // Ô Máy người cao tuổi: chưa gắn → F07 để gắn; đã gắn → bảng dưới (gắn máy khác / gỡ máy)
  Widget deviceTile(Map<String, dynamic> elder) {
    final device = elder['device'];
    if (device == null) {
      return tile(
        icon: Icons.phone_android,
        title: 'Máy người cao tuổi',
        value: 'Chưa gắn',
        note: 'Chạm để gắn máy',
        color: _warn,
        onTap: () => openScreen(PairCodeScreen(elderId: widget.elderId)),
      );
    }
    final online = device['state'] == 'ONLINE';
    return tile(
      icon: Icons.phone_android,
      title: 'Máy người cao tuổi',
      value: online ? 'Đang hoạt động' : 'Mất kết nối',
      note: 'Hoạt động ${timeAgo(device['lastSeenAt'])}',
      color: online ? _ok : danger,
      onTap: () => openDeviceSheet(device),
    );
  }

  // 4. Nhóm "Khác": một thẻ, các dòng cách nhau bằng đường kẻ mảnh
  Widget otherList(Map<String, dynamic> elder) {
    final plan = elder['plan'];
    Widget row(IconData icon, String title, String? subtitle, VoidCallback onTap) => ListTile(
      leading: Icon(icon, color: primary),
      title: Text(title),
      subtitle: subtitle == null ? null : Text(subtitle, style: const TextStyle(color: textMuted)),
      trailing: const Icon(Icons.chevron_right),
      onTap: onTap,
    );
    return Card(
      margin: EdgeInsets.zero,
      child: Column(
        children: [
          row(
            Icons.medical_information_outlined,
            'Hồ sơ y tế',
            'Tiền sử bệnh, các lần khám sức khỏe',
            () => openScreen(MedicalRecordsScreen(elderId: widget.elderId)),
          ),
          const Divider(height: 1, indent: 56),
          row(
            Icons.medication_outlined,
            'Thuốc',
            'Lịch nhắc uống thuốc, lịch sử uống',
            () => openScreen(MedicationsScreen(elderId: widget.elderId)),
          ),
          const Divider(height: 1, indent: 56),
          row(
            Icons.workspace_premium_outlined,
            'Gói dịch vụ',
            plan == null ? 'Chưa có gói' : '${plan['tier'] == 'ADVANCED' ? 'Advanced' : 'Basic'} · còn ${plan['daysLeft']} ngày',
            () => openScreen(PackagesScreen(elderId: widget.elderId, elderName: elder['fullName'])),
          ),
          const Divider(height: 1, indent: 56),
          row(Icons.history, 'Lịch sử sự cố', null, () => openScreen(IncidentHistoryScreen(elderId: widget.elderId))),
        ],
      ),
    );
  }
}

// Camera đã được Admin duyệt (camera cũ không có trường approval = đã duyệt)
bool _approved(dynamic camera) => (camera['approval'] ?? 'APPROVED') == 'APPROVED';
