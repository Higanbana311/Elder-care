// SCR-F06 — Trang người cao tuổi (FR-10, FR-12, FR-33, FR-45).
// Mở từ: chạm thẻ ở F04, sau khi thêm mới ở F05, hoặc chạm thông báo đẩy (SOS chưa có gói, máy mất kết nối, vòng tay yếu pin).
// API: #12 GET /elders/:id · #17 DELETE /elders/:id/device
// Có: thông tin NCT + nút Sửa (F05), thẻ Sự cố đang mở (F19), thẻ Máy NCT (gắn → F07, gỡ máy), mục Hồ sơ y tế (F08),
// Camera (F10), Vòng tay (F13) và Nhịp tim (F14) — khóa khi không có Advanced, Gói dịch vụ (F15), Lịch sử sự cố (F18).
//
// Luồng chính:
//   Bước 1: Mở màn → gọi GET /elders/:id để lấy thông tin 1 người cao tuổi.
//   Bước 2: Đang tải → vòng xoay. Lỗi → khung lỗi + nút thử lại.
//   Bước 3: Có dữ liệu → hiện từ trên xuống: thông tin, sự cố đang mở, máy NCT, các mục.
//   Bước 4: Chạm 1 mục → mở màn đó. Quay về → tải lại trang này. Kéo xuống cũng tải lại.
//   Bước 5: Vòng tay / Nhịp tim khi chưa có gói Advanced → hiện bảng "Cần gói Advanced".
//   Gỡ máy: hỏi xác nhận → DELETE /elders/:id/device → tải lại trang.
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
  ApiError? error; // lỗi khi tải · null = không có lỗi

  // initState() chạy 1 lần khi màn vừa mở → tải dữ liệu ngay
  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  // Tải thông tin người cao tuổi (GET /elders/:id). Chạy khi mở màn, kéo xuống, quay về từ màn khác, có push.
  // async/await: chờ máy chủ trả lời xong mới chạy dòng tiếp theo, app không bị đứng.
  @override
  Future<void> load() async {
    try {
      final loadedElder = await callApi('GET', '/elders/${widget.elderId}');
      // mounted = màn còn đang mở. setState(): đổi dữ liệu rồi báo Flutter vẽ lại màn.
      if (mounted) {
        setState(() {
          elder = loadedElder;
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      // try / on ApiError catch: máy chủ báo lỗi thì nhảy vào đây thay vì làm app bị văng
      if (mounted) setState(() => error = apiError);
    }
  }

  // Gỡ máy NCT: hỏi xác nhận → DELETE /elders/:id/device → máy NCT cũ tự về màn gắn máy (E01)
  Future<void> unpairDevice() async {
    // Hộp thoại trả về true khi bấm "Gỡ máy", false khi bấm "Hủy", null khi chạm ra ngoài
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
  // Navigator.push: mở màn mới đè lên màn này; await chờ tới khi người dùng quay lại.
  Future<void> openScreen(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  // Mục cần Advanced khi chưa có gói (FSD §2.3): bottom sheet, nút "Xem gói dịch vụ" → F15
  void tapLockedItem(Map<String, dynamic> elder) =>
      showAdvancedRequired(context, () => openScreen(PackagesScreen(elderId: widget.elderId, elderName: elder['fullName'])));

  // ---------- Câu chữ hiển thị ----------

  // Dòng nhiệm vụ cứu hộ trên thẻ sự cố (FSD SCR-F06) — cùng câu với dòng thời gian F19
  String missionLine(Map<String, dynamic>? mission) {
    if (mission == null) return '';
    final name = mission['responderName'] ?? 'nhân viên hiện trường';
    return switch (mission['status']) {
      'ASSIGNED' => '\nĐã điều $name',
      'HANDLING' => '\n$name đang xử lý tại chỗ',
      'COMPLETED' => '\n$name đã hoàn tất',
      _ => '\nĐã hủy nhiệm vụ của $name',
    };
  }

  // Dòng phụ của mục Vòng tay: chưa có gói / chưa ghép / trạng thái + pin
  String wearableSubtitle(bool hasAdvanced, dynamic wearable) {
    if (!hasAdvanced) return 'Cần gói Advanced';
    if (wearable == null) return 'Chưa ghép';
    final batteryText = wearable['battery'] != null ? ' · pin ${wearable['battery']}%' : '';
    return '${wearableStateLabels[wearable['state']]}$batteryText';
  }

  // ---------- Giao diện ----------

  // build() vẽ lại màn mỗi khi gọi setState()
  @override
  Widget build(BuildContext context) {
    // Chép ra biến tạm để Dart biết chắc elder không null sau dòng kiểm tra
    final elder = this.elder;
    if (elder == null) return loadingOrErrorScreen();

    final device = elder['device']; // máy NCT đã gắn · null = chưa gắn
    final cameras = elder['cameras'] as List;
    final incident = elder['openIncident']; // sự cố đang mở · null = không có
    final hasAdvanced = elder['plan']?['tier'] == 'ADVANCED';
    final wearable = elder['wearable']; // vòng tay · null = chưa ghép
    return Scaffold(
      appBar: AppBar(
        title: Text(elder['fullName']),
        actions: [
          TextButton(
            onPressed: () => openScreen(ElderFormScreen(elder: elder)),
            child: const Text('Sửa'),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // 1. Tên, tuổi, địa chỉ, nhãn gói
            Text('${elder['fullName']} · ${elder['age']} tuổi', style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 4),
            Text(elder['address']),
            if (healthLine(elder).isNotEmpty) Text(healthLine(elder), style: const TextStyle(color: textMuted)),
            const SizedBox(height: 8),
            Align(alignment: Alignment.centerLeft, child: planChip(elder['plan'])),
            const SizedBox(height: 16),

            // 2. Thẻ Sự cố đang mở → F19
            if (incident != null) incidentCard(incident),

            // 3. Thẻ Máy NCT
            deviceCard(device),
            const SizedBox(height: 8),

            // 4. Lưới mục
            medicalRecordsItem(),
            camerasItem(cameras),
            // Vòng tay, Nhịp tim: không có Advanced → mờ + khóa, chạm mở bottom sheet "Cần gói Advanced…" (FSD §2.3)
            wearableItem(elder, hasAdvanced, wearable),
            heartRateItem(elder, hasAdvanced),
            packagesItem(elder),
            incidentHistoryItem(),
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

  // Thẻ đỏ "Sự cố đang mở": nguồn · giờ, trạng thái, dòng nhiệm vụ. Chạm → F19
  Widget incidentCard(dynamic incident) {
    final sourceText = sourceLabels[incident['source']] ?? incident['source'];
    final statusText = incident['status'] == 'NEW' ? 'Đang chờ trung tâm' : 'Trung tâm đang xử lý';
    return Card(
      color: const Color(0xFFFDECEA),
      child: ListTile(
        leading: const Icon(Icons.warning_amber, color: danger),
        title: const Text(
          'Sự cố đang mở',
          style: TextStyle(color: danger, fontWeight: FontWeight.bold),
        ),
        subtitle: Text(
          '$sourceText · ${formatDateTime(incident['createdAt'])}\n'
          '$statusText'
          '${missionLine(incident['mission'])}',
        ),
        isThreeLine: true,
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openScreen(IncidentScreen(incidentId: incident['id'])),
      ),
    );
  }

  // Thẻ "Máy người cao tuổi": đã gắn chưa, còn kết nối không, nút gắn / gỡ máy
  Widget deviceCard(dynamic device) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Máy người cao tuổi', style: TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            if (device == null)
              const Text('Chưa gắn')
            else ...[
              Text('Đã gắn lúc ${formatDateTime(device['pairedAt'])}'),
              deviceStatusText(device),
            ],
            const SizedBox(height: 12),
            FilledButton(
              onPressed: () => openScreen(PairCodeScreen(elderId: widget.elderId)),
              child: Text(device == null ? 'Gắn máy người cao tuổi' : 'Gắn máy khác'),
            ),
            if (device != null)
              TextButton(
                onPressed: unpairDevice,
                style: TextButton.styleFrom(foregroundColor: danger),
                child: const Text('Gỡ máy'),
              ),
          ],
        ),
      ),
    );
  }

  // Dòng "hoạt động … trước"; mất kết nối thì thêm chữ "Mất kết nối" và tô đỏ
  Widget deviceStatusText(dynamic device) {
    final isOnline = device['state'] == 'ONLINE';
    return Text(
      '${isOnline ? '' : 'Mất kết nối · '}hoạt động ${timeAgo(device['lastSeenAt'])}',
      style: TextStyle(color: isOnline ? null : danger),
    );
  }

  // Mục "Hồ sơ y tế" → F08
  Widget medicalRecordsItem() {
    return Card(
      child: ListTile(
        leading: const Icon(Icons.medical_information_outlined),
        title: const Text('Hồ sơ y tế'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openScreen(MedicalRecordsScreen(elderId: widget.elderId)),
      ),
    );
  }

  // Mục "Camera" → F10. Số camera + số mất kết nối (FSD SCR-F06 mục 4)
  Widget camerasItem(List cameras) {
    final offlineCount = cameras.where((camera) => camera['state'] == 'OFFLINE').length;
    return Card(
      child: ListTile(
        leading: const Icon(Icons.videocam_outlined),
        title: const Text('Camera'),
        subtitle: Text(
          cameras.isEmpty
              ? 'Chưa có camera'
              : '${cameras.length} camera${offlineCount > 0 ? ' · $offlineCount mất kết nối' : ''}',
          style: TextStyle(color: offlineCount > 0 ? danger : textMuted),
        ),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openScreen(CamerasScreen(elderId: widget.elderId)),
      ),
    );
  }

  // Mục "Vòng tay" → F13. Chưa có Advanced thì mờ + khóa.
  Widget wearableItem(Map<String, dynamic> elder, bool hasAdvanced, dynamic wearable) {
    // Tô đỏ khi vòng tay đã ghép nhưng không ở trạng thái đang kết nối
    final hasProblem = hasAdvanced && wearable != null && wearable['state'] != 'ONLINE';
    return Card(
      child: Opacity(
        opacity: hasAdvanced ? 1 : 0.5,
        child: ListTile(
          leading: const Icon(Icons.watch_outlined),
          title: const Text('Vòng tay'),
          subtitle: Text(
            wearableSubtitle(hasAdvanced, wearable),
            style: TextStyle(color: hasProblem ? danger : textMuted),
          ),
          trailing: Icon(hasAdvanced ? Icons.chevron_right : Icons.lock_outline),
          onTap: () => hasAdvanced ? openScreen(WearableScreen(elderId: widget.elderId)) : tapLockedItem(elder),
        ),
      ),
    );
  }

  // Mục "Nhịp tim" → F14. Chưa có Advanced thì mờ + khóa.
  Widget heartRateItem(Map<String, dynamic> elder, bool hasAdvanced) {
    return Card(
      child: Opacity(
        opacity: hasAdvanced ? 1 : 0.5,
        child: ListTile(
          leading: const Icon(Icons.favorite_border),
          title: const Text('Nhịp tim'),
          subtitle: hasAdvanced ? null : const Text('Cần gói Advanced', style: TextStyle(color: textMuted)),
          trailing: Icon(hasAdvanced ? Icons.chevron_right : Icons.lock_outline),
          onTap: () => hasAdvanced ? openScreen(HeartRateScreen(elderId: widget.elderId)) : tapLockedItem(elder),
        ),
      ),
    );
  }

  // Mục "Gói dịch vụ" → F15
  Widget packagesItem(Map<String, dynamic> elder) {
    return Card(
      child: ListTile(
        leading: const Icon(Icons.workspace_premium_outlined),
        title: const Text('Gói dịch vụ'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openScreen(PackagesScreen(elderId: widget.elderId, elderName: elder['fullName'])),
      ),
    );
  }

  // Mục "Lịch sử sự cố" → F18
  Widget incidentHistoryItem() {
    return Card(
      child: ListTile(
        leading: const Icon(Icons.history),
        title: const Text('Lịch sử sự cố'),
        trailing: const Icon(Icons.chevron_right),
        onTap: () => openScreen(IncidentHistoryScreen(elderId: widget.elderId)),
      ),
    );
  }
}
