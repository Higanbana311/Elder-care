// SCR-F10 — Camera (FR-13, FR-33, FR-41). API #22 GET /elders/:id/cameras
// Mỗi camera: tên, phòng, chip trạng thái, lần hoạt động cuối, nút xem trực tiếp (F12, chỉ khi đang hoạt động).
// Chạm → F11 sửa, nút "+" → F11 thêm (ẩn khi đủ 4 camera).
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

class CamerasScreen extends StatefulWidget {
  const CamerasScreen({super.key, required this.elderId});

  final String elderId;

  @override
  State<CamerasScreen> createState() => _CamerasScreenState();
}

class _CamerasScreenState extends State<CamerasScreen> {
  List<dynamic>? cameras;
  String? error;

  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/elders/${widget.elderId}/cameras');
      if (mounted) {
        setState(() {
          cameras = data;
          error = null;
        });
      }
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> openForm([Map<String, dynamic>? camera]) async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => CameraFormScreen(elderId: widget.elderId, camera: camera)),
    );
    load();
  }

  @override
  Widget build(BuildContext context) {
    final list = cameras;
    return Scaffold(
      appBar: AppBar(title: const Text('Camera')),
      floatingActionButton: list == null || list.isEmpty || list.length >= maxCameras
          ? null
          : FloatingActionButton(onPressed: openForm, tooltip: 'Thêm camera', child: const Icon(Icons.add)),
      body: buildBody(),
    );
  }

  Widget buildBody() {
    final list = cameras;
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

    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 88),
        children: [
          for (final c in list)
            Card(
              child: ListTile(
                leading: c['state'] == 'ONLINE'
                    ? IconButton(
                        tooltip: 'Xem trực tiếp',
                        icon: const Icon(Icons.play_circle_fill, color: primary),
                        onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => LiveScreen(camera: c))),
                      )
                    : const Icon(Icons.videocam_outlined),
                title: Text(c['name']),
                subtitle: Text(
                  c['lastSeenAt'] == null
                      ? c['roomLocation']
                      : '${c['roomLocation']} · lần cuối ${formatDateTime(c['lastSeenAt'])}',
                  style: const TextStyle(color: textMuted),
                ),
                trailing: Text(
                  cameraStateLabels[c['state']] ?? c['state'],
                  style: TextStyle(color: c['state'] == 'OFFLINE' ? danger : textMuted),
                ),
                onTap: () => openForm(c),
              ),
            ),
        ],
      ),
    );
  }
}
