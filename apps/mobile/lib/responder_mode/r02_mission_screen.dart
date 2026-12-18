// SCR-R02 — Chi tiết nhiệm vụ (FR-51, FR-52). API #49 GET /missions/:id (khi vào, mỗi 10 giây) · #50 PUT /missions/:id/status
// Một nút theo bước (swimlane Receive → Handle → Complete): "Bắt đầu xử lý" → "Hoàn tất" (ghi chú tùy chọn + xác nhận).
// Nhiệm vụ bị hủy (NV theo dõi hủy / người thân tự xử lý) → hộp "Nhiệm vụ đã bị hủy: {lý do}" → về R01.
import 'dart:async';

import 'package:dio/dio.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:url_launcher/url_launcher.dart';

import '../shared/api_client.dart';
import '../shared/error_view.dart';
import '../shared/push.dart';
import '../shared/theme.dart';
import 'r01_responder_home.dart';

// Kết quả hộp "Hoàn tất nhiệm vụ?": ghi chú tùy chọn + ảnh bằng chứng bắt buộc (FR-51)
class _CompleteResult {
  _CompleteResult(this.note, this.photoBytes);
  final String note;
  final List<int> photoBytes;
}

class MissionScreen extends StatefulWidget {
  const MissionScreen({super.key, required this.missionId});

  final String missionId;

  @override
  State<MissionScreen> createState() => _MissionScreenState();
}

class _MissionScreenState extends State<MissionScreen> {
  Map<String, dynamic>? mission;
  ApiError? error;
  bool busy = false;
  bool cancelShown = false;
  _CompleteResult? draft; // ghi chú + ảnh đã xác nhận nhưng gửi lỗi → mở lại hộp Hoàn tất không phải chụp lại
  Timer? timer;
  StreamSubscription? sub;

  @override
  void initState() {
    super.initState();
    load();
    timer = Timer.periodic(const Duration(seconds: 10), (_) => load());
    sub = pushEvents.stream.listen((_) => load()); // MISSION_CANCELLED → hiện hộp hủy ngay
  }

  @override
  void dispose() {
    timer?.cancel();
    sub?.cancel();
    super.dispose();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/missions/${widget.missionId}');
      if (!mounted) return;
      setState(() {
        mission = data;
        error = null;
      });
      if (data['status'] == 'CANCELLED') showCancelled(data['cancelReason']);
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e);
    }
  }

  // Hộp báo nhiệm vụ đã bị hủy → về R01 (chỉ hiện 1 lần)
  Future<void> showCancelled(String? reason) async {
    if (cancelShown) return;
    cancelShown = true;
    timer?.cancel();
    await showDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => AlertDialog(
        title: const Text('Nhiệm vụ đã bị hủy'),
        content: Text(reason ?? ''),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('Đóng'))],
      ),
    );
    if (mounted) Navigator.pop(context);
  }

  // Chỉ đường: tọa độ GPS nếu có, không thì địa chỉ
  void openMap() {
    final loc = mission!['location'];
    final dest = loc != null ? '${loc['lat']},${loc['lng']}' : Uri.encodeComponent(mission!['elder']['address']);
    launchUrl(Uri.parse('https://www.google.com/maps/dir/?api=1&destination=$dest'), mode: LaunchMode.externalApplication);
  }

  void call(String? phone) {
    if (phone != null) launchUrl(Uri.parse('tel:$phone'));
  }

  // LUỒNG CẬP NHẬT (R02):
  // Bước 1: ASSIGNED → "Bắt đầu xử lý" (HANDLING); HANDLING → "Hoàn tất" hỏi ghi chú + ảnh bằng chứng (COMPLETED)
  // Bước 2: PUT /missions/:id/status (multipart kèm ảnh khi Hoàn tất, FR-51) → hiện trạng thái mới;
  //         Hoàn tất → về R01 (backend đã đóng sự cố, chuyển mình về Rảnh)
  // Lỗi:   MISSION_INVALID_TRANSITION + current CANCELLED → hộp "Nhiệm vụ đã bị hủy"
  //        MEDIA_UPLOAD_FAILED / mất mạng → nhiệm vụ vẫn HANDLING, bấm "Hoàn tất" gửi lại ảnh đã chụp
  Future<void> nextStep() async {
    final completing = mission!['status'] == 'HANDLING';
    _CompleteResult? complete;
    if (completing) {
      complete = await askCompleteNote();
      if (complete == null) return; // bấm Hủy
      draft = complete;
    }
    setState(() => busy = true);
    try {
      final body = completing
          ? FormData.fromMap({
              'status': 'COMPLETED',
              if (complete!.note.isNotEmpty) 'note': complete.note,
              'photo': MultipartFile.fromBytes(
                complete.photoBytes,
                filename: 'evidence.jpg',
                contentType: DioMediaType('image', 'jpeg'),
              ),
            })
          : {'status': 'HANDLING'};
      // Hoàn tất: backend tải ảnh lên xong mới trả lời → chờ lâu hơn mặc định
      final data = await callApi(
        'PUT',
        '/missions/${widget.missionId}/status',
        body,
        completing ? const Duration(seconds: 75) : null,
      );
      if (!mounted) return;
      if (completing) {
        finish();
        return;
      }
      setState(() => mission = data);
    } on ApiError catch (e) {
      if (!mounted) return;
      if (e.code == 'MISSION_INVALID_TRANSITION' && e.details is Map && e.details['current'] == 'CANCELLED') {
        load();
      } else {
        await load();
        if (!mounted) return;
        // Mất mạng lúc chờ trả lời nhưng backend đã ghi xong
        if (completing && mission!['status'] == 'COMPLETED') {
          finish();
          return;
        }
        showToast(context, e.message);
      }
    }
    if (mounted) setState(() => busy = false);
  }

  // Hoàn tất xong → về R01
  void finish() {
    showToast(context, 'Đã hoàn tất nhiệm vụ', success: true);
    Navigator.pop(context);
  }

  // Hộp xác nhận Hoàn tất: bắt buộc chụp 1 ảnh bằng chứng (FR-51) + ghi chú tùy chọn. Trả null nếu bấm Hủy.
  Future<_CompleteResult?> askCompleteNote() {
    final controller = TextEditingController(text: draft?.note);
    List<int>? photoBytes = draft?.photoBytes;
    return showDialog<_CompleteResult>(
      context: context,
      builder: (_) => StatefulBuilder(
        builder: (context, setDialogState) {
          Future<void> takePhoto() async {
            // Thu nhỏ + nén ảnh camera cho nhẹ (ảnh gốc dễ vượt 5 MB)
            final photo = await ImagePicker().pickImage(
              source: ImageSource.camera,
              imageQuality: 80,
              maxWidth: 1920,
              maxHeight: 1920,
            );
            if (photo == null) return;
            final bytes = await photo.readAsBytes();
            setDialogState(() => photoBytes = bytes);
          }

          return AlertDialog(
            title: const Text('Hoàn tất nhiệm vụ?'),
            content: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                TextField(
                  controller: controller,
                  maxLines: 3,
                  maxLength: 1000,
                  decoration: const InputDecoration(labelText: 'Ghi chú (không bắt buộc)'),
                ),
                const SizedBox(height: 8),
                OutlinedButton.icon(
                  onPressed: takePhoto,
                  icon: const Icon(Icons.camera_alt),
                  label: Text(photoBytes == null ? 'Chụp ảnh bằng chứng' : 'Chụp lại ảnh bằng chứng'),
                ),
                if (photoBytes != null) ...[
                  const SizedBox(height: 8),
                  const Text('Đã chụp ảnh bằng chứng', style: TextStyle(color: Colors.green)),
                ],
              ],
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(context), child: const Text('Hủy')),
              FilledButton(
                onPressed: photoBytes == null
                    ? null
                    : () => Navigator.pop(context, _CompleteResult(controller.text.trim(), photoBytes!)),
                child: const Text('Hoàn tất'),
              ),
            ],
          );
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final m = mission;
    if (m == null) {
      return Scaffold(
        appBar: AppBar(),
        body: Center(
          child: error == null
              ? const CircularProgressIndicator()
              : ErrorView(error!, onRetry: load),
        ),
      );
    }

    final elder = m['elder'];
    final running = m['status'] == 'ASSIGNED' || m['status'] == 'HANDLING';
    return Scaffold(
      appBar: AppBar(title: const Text('Nhiệm vụ cứu hộ')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          // 1. NCT, nguồn sự cố, thời điểm giao
          Text(
            '${elder['fullName']} · ${elder['age']} tuổi${elder['gender'] != null ? ' · ${genderLabels[elder['gender']]}' : ''}',
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          const SizedBox(height: 4),
          Text('${sourceLabels[m['incidentSource']] ?? m['incidentSource']} · giao lúc ${formatDateTime(m['assignedAt'])}'),
          const SizedBox(height: 16),

          // 2. Địa chỉ + Chỉ đường
          Card(
            child: ListTile(
              leading: const Icon(Icons.place, color: danger),
              title: Text(elder['address']),
              subtitle: m['location'] != null ? const Text('Có vị trí GPS') : null,
              trailing: FilledButton.icon(
                style: FilledButton.styleFrom(minimumSize: const Size(0, 40)),
                onPressed: openMap,
                icon: const Icon(Icons.directions),
                label: const Text('Chỉ đường'),
              ),
            ),
          ),

          // 3. Nút gọi
          Row(
            children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: elder['phone'] == null ? null : () => call(elder['phone']),
                  icon: const Icon(Icons.call),
                  label: const Text('Gọi NCT'),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: () => call(m['assignedBy']['phone']),
                  icon: const Icon(Icons.support_agent),
                  label: const Text('Gọi trung tâm'),
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),

          // 4. Nhóm máu, tiền sử bệnh + thuốc đang dùng (khai ở F05)
          if (elder['treatment'] != null || healthLine(elder).isNotEmpty) ...[
            Text('Lưu ý y tế', style: Theme.of(context).textTheme.titleMedium),
            if (healthLine(elder).isNotEmpty) Text(healthLine(elder), style: const TextStyle(fontWeight: FontWeight.bold)),
            if (elder['treatment'] != null)
              Text('Đang điều trị: ${elder['treatment']}', maxLines: 3, overflow: TextOverflow.ellipsis),
            const SizedBox(height: 16),
          ],

          // 6. Dòng thời gian trạng thái
          Text('Trạng thái: ${missionStatusLabels[m['status']]}', style: Theme.of(context).textTheme.titleMedium),
          Text('Giao: ${formatDateTime(m['assignedAt'])}'),
          if (m['handlingAt'] != null) Text('Bắt đầu: ${formatDateTime(m['handlingAt'])}'),
          if (m['completedAt'] != null) Text('Hoàn tất: ${formatDateTime(m['completedAt'])}'),
          const SizedBox(height: 24),

          // 5. Nút bước lớn
          if (running)
            FilledButton(
              style: FilledButton.styleFrom(minimumSize: const Size.fromHeight(64), textStyle: const TextStyle(fontSize: 20)),
              onPressed: busy ? null : nextStep,
              child: busy ? const CircularProgressIndicator() : Text(m['status'] == 'ASSIGNED' ? 'Bắt đầu xử lý' : 'Hoàn tất'),
            ),
        ],
      ),
    );
  }
}
