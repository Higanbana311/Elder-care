// SCR-F10 — Camera (FR-13, FR-33, FR-41). API #22 GET /elders/:id/cameras
// Mỗi camera: tên, phòng, chip trạng thái, lần hoạt động cuối, nút xem trực tiếp (F12, chỉ khi đã duyệt và đang hoạt động).
// Camera mới thêm / vừa đổi nguồn hình chờ Admin duyệt: chip "Chờ duyệt"; bị từ chối: chip "Bị từ chối" + lý do (sửa lại để gửi duyệt lại).
// Chạm → F11 sửa, nút "+" → F11 thêm (ẩn khi đủ 4 camera).
//
// Mở từ: F06 (trang người cao tuổi) → mục "Camera".
// Gọi máy chủ: GET /elders/:id/cameras (lấy danh sách camera của người cao tuổi).
//
// Luồng chính:
//   Bước 1: Mở màn → tải danh sách camera (hiện vòng xoay trong lúc chờ).
//   Bước 2: Lỗi → hiện câu lỗi + nút "Thử lại". Chưa có camera → hiện nút "Thêm camera".
//   Bước 3: Có camera → mỗi camera một thẻ. Kéo xuống để tải lại.
//   Bước 4: Camera đã duyệt và đang hoạt động → bấm nút ▶ để xem trực tiếp (F12).
//   Bước 5: Chạm thẻ → F11 sửa. Bấm "+" → F11 thêm. Quay về từ F11 → tự tải lại.
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/theme.dart';
import 'f11_camera_form_screen.dart';
import 'f12_live_screen.dart';

const maxCameras = 4; // CFG-14

// Chip trạng thái (FSD SCR-F10)
const cameraStateLabels = {
  'ONLINE': 'Đang hoạt động',
  'OFFLINE': 'Mất kết nối',
  'DISABLED': 'Đã tắt giám sát',
};

// Chip duyệt (camera chưa được Admin duyệt thì hiện chip này thay chip trạng thái)
const cameraApprovalLabels = {
  'PENDING': 'Chờ duyệt',
  'REJECTED': 'Bị từ chối',
};
const _pendingColor = Color(0xFFB26A00);

class CamerasScreen extends StatefulWidget {
  const CamerasScreen({super.key, required this.elderId});

  final String elderId; // id người cao tuổi đang xem

  @override
  State<CamerasScreen> createState() => _CamerasScreenState();
}

class _CamerasScreenState extends State<CamerasScreen> {
  // ---------- Trạng thái của màn hình ----------
  List<dynamic>? cameras; // danh sách camera. null = chưa tải xong
  String? error; // câu lỗi khi tải thất bại. null = không có lỗi

  // initState: chạy 1 lần khi màn hình vừa được tạo → bắt đầu tải dữ liệu.
  @override
  void initState() {
    super.initState();
    loadCameras();
  }

  // ---------- Gọi máy chủ ----------

  // Tải danh sách camera. Chạy khi mở màn, khi bấm "Thử lại", khi kéo xuống, khi quay về từ F11.
  // async/await: chờ máy chủ trả lời mà không làm đứng app.
  // try / on ApiError catch: nếu máy chủ báo lỗi thì nhảy vào nhánh catch.
  Future<void> loadCameras() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/cameras');
      // mounted: màn hình còn đang mở không (người dùng có thể đã thoát trong lúc chờ).
      if (mounted) {
        // setState: đổi dữ liệu rồi báo Flutter vẽ lại màn hình.
        setState(() {
          cameras = data;
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      if (mounted) setState(() => error = apiError.message);
    }
  }

  // ---------- Chuyển màn ----------

  // Mở F11: không truyền camera = thêm mới, có camera = sửa camera đó. Quay về thì tải lại.
  // Navigator.push: mở màn mới đè lên; await chờ tới khi màn đó đóng lại.
  Future<void> openForm([Map<String, dynamic>? camera]) async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => CameraFormScreen(elderId: widget.elderId, camera: camera)),
    );
    loadCameras();
  }

  // Mở F12 xem trực tiếp camera. Chạy khi bấm nút ▶ trên thẻ camera.
  void openLive(dynamic camera) {
    Navigator.push(context, MaterialPageRoute(builder: (_) => LiveScreen(camera: camera)));
  }

  // ---------- Giao diện ----------

  // Khung màn hình: thanh tiêu đề, nút "+" (ẩn khi đang tải, chưa có camera, hoặc đã đủ 4), phần thân.
  @override
  Widget build(BuildContext context) {
    final cameraList = cameras;
    final hideAddButton = cameraList == null || cameraList.isEmpty || cameraList.length >= maxCameras;
    return Scaffold(
      appBar: AppBar(title: const Text('Camera')),
      floatingActionButton: hideAddButton
          ? null
          : FloatingActionButton(onPressed: openForm, tooltip: 'Thêm camera', child: const Icon(Icons.add)),
      body: buildBody(),
    );
  }

  // Phần thân: chọn vẽ đang tải / lỗi, danh sách trống, hoặc danh sách camera.
  Widget buildBody() {
    final cameraList = cameras;
    if (cameraList == null) return buildLoadingOrError();
    if (cameraList.isEmpty) return buildEmptyState();
    return buildCameraList(cameraList);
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
                TextButton(onPressed: loadCameras, child: const Text('Thử lại')),
              ],
            ),
    );
  }

  // Chưa có camera nào: dòng chữ + nút "Thêm camera".
  Widget buildEmptyState() {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Text('Chưa có camera'),
          const SizedBox(height: 16),
          FilledButton(onPressed: openForm, child: const Text('Thêm camera')),
        ],
      ),
    );
  }

  // Danh sách thẻ camera. RefreshIndicator: kéo danh sách xuống để tải lại.
  Widget buildCameraList(List<dynamic> cameraList) {
    return RefreshIndicator(
      onRefresh: loadCameras,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 88),
        children: [
          for (final camera in cameraList) buildCameraCard(camera),
        ],
      ),
    );
  }

  // Thẻ một camera: nút ▶ (chỉ khi đã duyệt và ONLINE), tên, phòng + lần hoạt động cuối, chữ trạng thái / duyệt. Chạm → sửa.
  Widget buildCameraCard(dynamic camera) {
    final state = camera['state'];
    final approval = camera['approval'] ?? 'APPROVED'; // camera cũ không có trường = đã duyệt
    final approved = approval == 'APPROVED';
    final canWatch = approved && state == 'ONLINE';
    final rejectReason = camera['rejectReason'];
    return Card(
      child: ListTile(
        leading: canWatch
            ? IconButton(
                tooltip: 'Xem trực tiếp',
                icon: const Icon(Icons.play_circle_fill, color: primary),
                onPressed: () => openLive(camera),
              )
            : const Icon(Icons.videocam_outlined),
        title: Text(camera['name']),
        subtitle: Text(
          approval == 'REJECTED' && rejectReason != null
              ? '${cameraSubtitle(camera)}\nLý do: $rejectReason · chạm để sửa và gửi duyệt lại'
              : approval == 'PENDING'
              ? '${cameraSubtitle(camera)}\nĐang chờ trung tâm duyệt'
              : cameraSubtitle(camera),
          style: const TextStyle(color: textMuted),
        ),
        isThreeLine: !approved,
        trailing: approved
            ? Text(
                cameraStateLabels[state] ?? state,
                style: TextStyle(color: state == 'OFFLINE' ? danger : textMuted),
              )
            : Text(
                cameraApprovalLabels[approval] ?? approval,
                style: TextStyle(color: approval == 'REJECTED' ? danger : _pendingColor),
              ),
        onTap: () => openForm(camera),
      ),
    );
  }

  // Dòng phụ của thẻ: "Phòng khách" hoặc "Phòng khách · lần cuối <ngày giờ>" nếu đã từng hoạt động.
  String cameraSubtitle(dynamic camera) {
    final kind = camera['provider'] == 'IMOU' ? 'Imou' : 'RTSP'; // loại camera (F11)
    final head = '${camera['roomLocation']} · $kind';
    if (camera['lastSeenAt'] == null) return head;
    return '$head · lần cuối ${formatDateTime(camera['lastSeenAt'])}';
  }
}
