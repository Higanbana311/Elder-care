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
//   Bước 4: Có người → dòng tóm tắt, nhóm "Cần chú ý" (đang có sự cố) rồi nhóm còn lại. Chạm thẻ → mở F06.
//           Nút "Thêm" ở góc → mở F05.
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
          ? FloatingActionButton.extended(
              onPressed: () => openScreen(const ElderFormScreen()),
              icon: const Icon(Icons.person_add_alt_1),
              label: const Text('Thêm'),
            )
          : null,
    );
  }

  // Phần giữa màn: lỗi, đang tải, danh sách trống, hoặc danh sách
  Widget buildBody() {
    if (error != null) return errorMessage();
    if (elders == null) return const Center(child: CircularProgressIndicator());
    if (elders!.isEmpty) return emptyMessage();
    // Máy chủ đã xếp người có sự cố lên đầu; tách thành 2 nhóm cho dễ thấy
    final urgent = elders!.where((elder) => elder['openIncident'] != null).toList();
    final others = elders!.where((elder) => elder['openIncident'] == null).toList();
    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 96), // chừa chỗ cho nút "Thêm" ở góc dưới
        children: [
          summary(urgent.length),
          if (urgent.isNotEmpty) ...[sectionTitle('Cần chú ý'), for (final elder in urgent) elderCard(elder)],
          if (others.isNotEmpty) ...[sectionTitle(urgent.isEmpty ? 'Tất cả' : 'Khác'), for (final elder in others) elderCard(elder)],
        ],
      ),
    );
  }

  // Dòng tóm tắt đầu danh sách: bao nhiêu người, bao nhiêu người đang có sự cố
  Widget summary(int urgentCount) {
    final ok = urgentCount == 0;
    final color = ok ? const Color(0xFF2E9E5B) : danger;
    return Container(
      margin: const EdgeInsets.only(bottom: 4),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(color: color.withValues(alpha: 0.08), borderRadius: BorderRadius.circular(16)),
      child: Row(children: [
        Icon(ok ? Icons.verified_user_outlined : Icons.warning_amber_rounded, color: color, size: 28),
        const SizedBox(width: 12),
        Expanded(
          child: Text(
            ok ? 'Bạn đang theo dõi ${elders!.length} người. Hiện không có sự cố nào.' : '$urgentCount người đang có sự cố. Chạm vào thẻ để xem chi tiết.',
            style: TextStyle(color: color, fontWeight: FontWeight.w600),
          ),
        ),
      ]),
    );
  }

  Widget sectionTitle(String text) => Padding(
        padding: const EdgeInsets.fromLTRB(4, 16, 4, 8),
        child: Text(text, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: textMuted)),
      );

  // Câu lỗi + nút "Thử lại"
  Widget errorMessage() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off, size: 48, color: textMuted),
            const SizedBox(height: 12),
            Text(error!, textAlign: TextAlign.center),
            const SizedBox(height: 8),
            FilledButton.tonal(onPressed: load, child: const Text('Thử lại')),
          ],
        ),
      ),
    );
  }

  // Chưa có người cao tuổi nào + nút thêm
  Widget emptyMessage() {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            CircleAvatar(radius: 44, backgroundColor: primary.withValues(alpha: 0.1), child: const Icon(Icons.elderly, size: 48, color: primary)),
            const SizedBox(height: 16),
            const Text('Chưa có người cao tuổi nào', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            const Text('Thêm ông bà, cha mẹ để bắt đầu theo dõi và nhận cảnh báo khi có sự cố.',
                textAlign: TextAlign.center, style: TextStyle(color: textMuted)),
            const SizedBox(height: 20),
            FilledButton.icon(
              onPressed: () => openScreen(const ElderFormScreen()),
              icon: const Icon(Icons.person_add_alt_1),
              label: const Text('Thêm người cao tuổi'),
            ),
          ],
        ),
      ),
    );
  }

  // Thẻ 1 người cao tuổi: chữ cái đầu tên, tên, tuổi, nhãn gói, một dòng tình trạng có biểu tượng. Chạm → F06.
  Widget elderCard(dynamic elder) {
    final String name = elder['fullName'];
    final initial = name.trim().split(' ').last.characters.first.toUpperCase(); // người Việt gọi theo tên cuối
    final hasOpenIncident = elder['openIncident'] != null;
    final (IconData icon, String text, Color color) = hasOpenIncident
        ? (Icons.warning_amber_rounded, 'Đang có sự cố', danger)
        : elder['devicePaired']
        ? (Icons.check_circle_outline, 'Đã gắn máy · đang được theo dõi', const Color(0xFF2E9E5B))
        : (Icons.phone_android, 'Chưa gắn máy người cao tuổi', const Color(0xFFB26A00));
    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: hasOpenIncident ? const BorderSide(color: danger, width: 1.5) : BorderSide.none,
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(16),
        onTap: () => openScreen(ElderScreen(elderId: elder['id'])),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(children: [
            CircleAvatar(
              radius: 26,
              backgroundColor: hasOpenIncident ? danger : primary,
              child: Text(initial, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold, color: Colors.white)),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(name, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
                Text('${elder['age']} tuổi', style: const TextStyle(color: textMuted)),
                const SizedBox(height: 6),
                planChip(elder['plan']),
                const SizedBox(height: 6),
                Row(children: [
                  Icon(icon, size: 18, color: color),
                  const SizedBox(width: 6),
                  Expanded(child: Text(text, style: TextStyle(color: color, fontWeight: FontWeight.w600))),
                ]),
              ]),
            ),
            const Icon(Icons.chevron_right, color: textMuted),
          ]),
        ),
      ),
    );
  }
}
