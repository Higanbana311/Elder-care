// Màn chính của chế độ người thân.
// Thanh dưới có 3 tab (FSD §3.2): Người cao tuổi (F04) · Thông báo (F20) · Tài khoản (F03).
// Mở từ: sau khi người thân đăng nhập xong (xem shared/open_home.dart).
//
// Trong file có 2 màn:
//   - FamilyHome: khung có thanh 3 tab ở dưới.
//   - ElderListTab: tab đầu tiên, danh sách người cao tuổi (SCR-F04).
import 'package:flutter/material.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/f03_account_screen.dart';
import '../shared/f20_notifications_screen.dart';
import '../shared/theme.dart';
import 'f05_elder_form_screen.dart';
import 'f06_elder_screen.dart';

// StatefulWidget = màn có dữ liệu thay đổi được. Dữ liệu nằm ở lớp State đi kèm (_FamilyHomeState).
class FamilyHome extends StatefulWidget {
  const FamilyHome({super.key});

  @override
  State<FamilyHome> createState() => _FamilyHomeState();
}

class _FamilyHomeState extends State<FamilyHome> {
  // ---------- Trạng thái của màn hình ----------

  int selectedTab = 0; // tab đang chọn: 0 = Người cao tuổi · 1 = Thông báo · 2 = Tài khoản

  // ---------- Giao diện ----------

  // build() vẽ lại màn mỗi khi gọi setState()
  @override
  Widget build(BuildContext context) {
    // Nội dung của 3 tab, đúng thứ tự các nút ở thanh dưới
    final tabs = [
      const ElderListTab(),
      const NotificationsScreen(), // F20
      const AccountScreen(),
    ];

    return Scaffold(
      body: tabs[selectedTab],
      bottomNavigationBar: NavigationBar(
        selectedIndex: selectedTab,
        // setState(): đổi dữ liệu rồi báo Flutter vẽ lại màn
        onDestinationSelected: (index) => setState(() => selectedTab = index),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.elderly), label: 'Người cao tuổi'),
          NavigationDestination(icon: Icon(Icons.notifications), label: 'Thông báo'),
          NavigationDestination(icon: Icon(Icons.person), label: 'Tài khoản'),
        ],
      ),
    );
  }
}

// SCR-F04 — Danh sách người cao tuổi (FR-10).
// Mở từ: tab "Người cao tuổi" của FamilyHome ở trên.
// API: #10 GET /elders
//
// Luồng chính:
//   Bước 1: Mở tab → gọi GET /elders để lấy danh sách.
//   Bước 2: Đang tải → vòng xoay. Lỗi → câu lỗi + nút "Thử lại".
//   Bước 3: Chưa có ai → "Chưa có người cao tuổi nào" + nút "Thêm người cao tuổi" (FSD SCR-F02).
//   Bước 4: Có người → hiện từng thẻ. Chạm thẻ → mở F06. Nút "+" → mở F05 để thêm.
//   Bước 5: Quay về từ F05 / F06 → tải lại danh sách. Kéo xuống cũng tải lại.
class ElderListTab extends StatefulWidget {
  const ElderListTab({super.key});

  @override
  State<ElderListTab> createState() => _ElderListTabState();
}

// RefreshOnPush: khi có thông báo đẩy (push) tới, màn tự gọi load() để tải lại
class _ElderListTabState extends State<ElderListTab> with RefreshOnPush {
  // ---------- Trạng thái của màn hình ----------

  List<dynamic>? elders; // danh sách người cao tuổi · null = đang tải
  String? error; // câu lỗi khi tải hỏng · null = không có lỗi

  // Có ít nhất 1 người cao tuổi → mới hiện nút "+" ở góc
  bool get hasElders => elders != null && elders!.isNotEmpty;

  // initState() chạy 1 lần khi màn vừa mở → tải danh sách ngay
  @override
  void initState() {
    super.initState();
    load();
  }

  // ---------- Gọi máy chủ ----------

  // Tải danh sách người cao tuổi (GET /elders). Chạy khi mở màn, bấm "Thử lại", kéo xuống, quay về từ màn khác.
  // async/await: chờ máy chủ trả lời xong mới chạy dòng tiếp theo, app không bị đứng.
  @override
  Future<void> load() async {
    try {
      final loadedElders = await callApi('GET', '/elders');
      // mounted = màn còn đang mở. Người dùng có thể đã thoát trong lúc chờ → không vẽ lại nữa.
      if (mounted) {
        setState(() {
          elders = loadedElders;
          error = null;
        });
      }
    } on ApiError catch (apiError) {
      // try / on ApiError catch: máy chủ báo lỗi thì nhảy vào đây thay vì làm app bị văng
      if (mounted) setState(() => error = apiError.message);
    }
  }

  // ---------- Chuyển màn ----------

  // Mở màn khác, quay về thì tải lại danh sách (có thể vừa thêm / sửa / xóa)
  // Navigator.push: mở màn mới đè lên màn này; await chờ tới khi người dùng quay lại.
  Future<void> openScreen(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    load();
  }

  // ---------- Giao diện ----------

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Người cao tuổi')),
      body: buildBody(),
      floatingActionButton: hasElders
          ? FloatingActionButton(
              onPressed: () => openScreen(const ElderFormScreen()),
              tooltip: 'Thêm người cao tuổi',
              child: const Icon(Icons.add),
            )
          : null,
    );
  }

  // Phần giữa màn: lỗi, đang tải, danh sách trống, hoặc danh sách thẻ
  Widget buildBody() {
    if (error != null) return errorMessage();
    if (elders == null) return const Center(child: CircularProgressIndicator());
    if (elders!.isEmpty) return emptyMessage();
    return RefreshIndicator(
      onRefresh: load,
      child: ListView(padding: const EdgeInsets.all(12), children: [for (final elder in elders!) elderCard(elder)]),
    );
  }

  // Câu lỗi + nút "Thử lại"
  Widget errorMessage() {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(error!),
          TextButton(onPressed: load, child: const Text('Thử lại')),
        ],
      ),
    );
  }

  // Chưa có người cao tuổi nào + nút thêm
  Widget emptyMessage() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text('Chưa có người cao tuổi nào'),
            const SizedBox(height: 16),
            FilledButton(onPressed: () => openScreen(const ElderFormScreen()), child: const Text('Thêm người cao tuổi')),
          ],
        ),
      ),
    );
  }

  // Thẻ 1 người cao tuổi: tên, tuổi, nhãn gói, máy NCT đã gắn chưa, chấm đỏ nếu có sự cố đang mở
  Widget elderCard(dynamic elder) {
    final hasOpenIncident = elder['openIncident'] != null;
    return Card(
      child: ListTile(
        onTap: () => openScreen(ElderScreen(elderId: elder['id'])),
        title: Row(
          children: [
            Expanded(child: Text('${elder['fullName']} · ${elder['age']} tuổi')),
            if (hasOpenIncident) const Icon(Icons.circle, color: danger, size: 12),
          ],
        ),
        subtitle: Wrap(
          spacing: 8,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            planChip(elder['plan']),
            Text(elder['devicePaired'] ? 'Máy NCT: đã gắn' : 'Máy NCT: chưa gắn'),
            if (hasOpenIncident) const Text('Có sự cố đang xử lý', style: TextStyle(color: danger)),
          ],
        ),
      ),
    );
  }
}
