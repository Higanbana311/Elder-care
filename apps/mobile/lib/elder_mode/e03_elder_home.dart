// SCR-E03 — Màn hình chính máy NCT (FR-32, FR-33). API #43 GET /device/me
// Tên NCT, giờ, ngày; nút SOS đỏ: giữ 3 giây (CFG-12, vòng tiến trình + rung mỗi giây) → E04 gửi SOS; thả sớm → không gửi.
// Không có gói → dòng "Chưa có gói dịch vụ — SOS sẽ báo người thân". Máy bị gỡ (DEVICE_KEY_INVALID) → xóa khóa → về E01.
// Push INCIDENT_DISPATCHED khi đang mở → mở E04 "Người hỗ trợ đang đến".
// Có vòng tay (Advanced): BandService nối BLE theo wearableCode, dòng 3 hiện trạng thái vòng; hỏi lại #43 mỗi 60 giây
// để biết vòng mới ghép / bị gỡ (LLD §2.7).
// Có thuốc hôm nay → nút "Thuốc hôm nay" mở E05; có liều đến giờ chưa nhắc lần nào thì tự mở E05 (API #99, hỏi cùng nhịp với #43
// nên nhắc được cả khi máy không nhận được push). Đang có sự cố, đang giữ nút SOS hoặc đang ở màn khác thì không tự mở.
// Thiếu quyền vị trí / thông báo → banner "Điện thoại chưa đủ quyền", chạm → E02. Kiểm tra lại mỗi khi app trở lại màn hình.
import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../shared/api_client.dart';
import '../shared/push.dart';
import '../shared/session.dart';
import '../shared/theme.dart';
import 'e01_pair_screen.dart';
import 'band_service.dart';
import 'e02_permissions_screen.dart';
import 'e04_help_screen.dart';
import 'e05_medications_today_screen.dart';
import 'sos.dart';

const _bandLabels = {
  'measuring': ('Vòng tay đang đo', primaryStrong),
  'notWorn': (
    'Vòng tay chưa đeo',
    textElder,
  ), // cam cũ chỉ đạt 4:1 — chế độ NCT cần ≥ 7:1
  'lowBattery': ('Vòng tay sắp hết pin — hãy sạc', textElder),
  'off': ('Mất kết nối vòng tay', emergency),
};

const sosHoldSeconds = 3; // CFG-12

class ElderHome extends StatefulWidget {
  const ElderHome({super.key});

  @override
  State<ElderHome> createState() => _ElderHomeState();
}

class _ElderHomeState extends State<ElderHome>
    with WidgetsBindingObserver, SingleTickerProviderStateMixin {
  Map<String, dynamic>? info;
  bool missingPermissions = false;
  String? error;
  bool offline = false; // mất mạng → dải nhỏ "Đang chờ mạng", tự thử lại (FSD §2.1 chế độ NCT)
  Timer? retry;
  Timer? clock; // giờ trên màn chạy đúng phút, không chờ lần tải sau
  late final hold = AnimationController(
    vsync: this,
    duration: const Duration(seconds: sosHoldSeconds),
  );
  Timer? vibrate;
  Timer? poll;
  StreamSubscription? sub;
  bool hasMedications = false; // hôm nay có thuốc → hiện nút "Thuốc hôm nay"
  final reminded = <String>[]; // id các liều đã tự mở E05 để nhắc, không mở lại

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    hold.addStatusListener((s) {
      if (s == AnimationStatus.completed) openHelp();
    });
    load();
    poll = Timer.periodic(const Duration(seconds: 60), (_) => load());
    clock = Timer.periodic(const Duration(seconds: 15), (_) => setState(() {}));
    registerPushToken();
    checkPermissions();
    sub = pushEvents.stream.listen((data) {
      load();
      // E04 đang mở thì nó tự đổi sang "Người hỗ trợ đang đến" — không mở chồng màn thứ hai
      if (data['type'] == 'INCIDENT_DISPATCHED' &&
          mounted &&
          !HelpScreen.isOpen) {
        Navigator.push(
          context,
          MaterialPageRoute(builder: (_) => const HelpScreen()),
        );
      }
    });
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    hold.dispose();
    vibrate?.cancel();
    poll?.cancel();
    retry?.cancel();
    clock?.cancel();
    sub?.cancel();
    super.dispose();
  }

  // FSD SCR-E03: gọi lại khi app trở lại màn hình
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      load();
      checkPermissions();
    }
  }

  Future<void> checkPermissions() async {
    final missing = await missingRequiredPermissions();
    if (mounted) setState(() => missingPermissions = missing);
  }

  Future<void> load() async {
    try {
      final data = await callApi('GET', '/device/me');
      BandService.instance.setCode(data['wearableCode']);
      if (mounted) {
        setState(() {
          info = data;
          error = null;
          offline = false;
        });
        await checkMedications();
      }
    } on ApiError catch (e) {
      if (e.code == 'DEVICE_KEY_INVALID') {
        // Người thân đã gỡ máy hoặc gắn máy khác
        await BandService.instance.stop();
        await session.clearDeviceKey();
        if (mounted) {
          Navigator.of(context).pushAndRemoveUntil(
            MaterialPageRoute(builder: (_) => const PairScreen()),
            (r) => false,
          );
        }
      } else if (e.code == 'NETWORK') {
        retry?.cancel();
        retry = Timer(const Duration(seconds: 10), load);
        if (mounted) setState(() => offline = true);
      } else if (mounted) {
        setState(() => error = e.message);
      }
    }
  }

  // Nhắc uống thuốc: hỏi API #99. Có liều đến giờ mà chưa nhắc → tự mở E05.
  Future<void> checkMedications() async {
    try {
      final doses = await callApi('GET', '/device/medications/today');
      if (!mounted) return;
      setState(() => hasMedications = doses.isNotEmpty);

      // SOS luôn quan trọng hơn thuốc: đang có sự cố, đang giữ nút SOS, hoặc đang ở màn khác → lần sau mới nhắc
      if (info?['openIncident'] != null) return;
      if (hold.isAnimating) return;
      if (ModalRoute.of(context)?.isCurrent != true) return; // màn E03 không nằm trên cùng

      bool needRemind = false;
      for (final dose in doses) {
        if (dose['status'] != 'PENDING') continue; // chỉ nhắc liều đang chờ uống
        if (reminded.contains(dose['logId'])) continue; // liều này nhắc rồi
        reminded.add(dose['logId']);
        needRemind = true;
      }
      if (needRemind) openMedications();
    } on ApiError {
      // Phần thuốc bị lỗi thì bỏ qua, 60 giây sau hỏi lại. Không được ảnh hưởng nút SOS.
    }
  }

  void openMedications() =>
      Navigator.push(context, MaterialPageRoute(builder: (_) => const MedicationsTodayScreen()));

  // Giữ nút: chạy vòng tiến trình, rung ngay và mỗi giây
  void startHold() {
    HapticFeedback.heavyImpact();
    vibrate = Timer.periodic(
      const Duration(seconds: 1),
      (_) => HapticFeedback.heavyImpact(),
    );
    hold.forward(from: 0);
  }

  // Thả tay trước 3 giây → không gửi
  void stopHold() {
    vibrate?.cancel();
    if (hold.status != AnimationStatus.completed) hold.reset();
  }

  // NCT bấm "Tôi ổn" khi đang có sự cố mở: hủy hẳn sự cố (và nhiệm vụ đang chạy, nếu có), nút trở lại SOS bình thường
  Future<void> confirmOk() async {
    try {
      await callApi('POST', '/device/incident/ok');
      await load();
    } on ApiError catch (e) {
      if (mounted) setState(() => error = e.message);
    }
  }

  Future<void> openHelp() async {
    vibrate?.cancel();
    triggerSos('SOS'); // gửi chạy riêng, E04 chỉ hiện trạng thái
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const HelpScreen()),
    );
    hold.reset();
    load();
  }

  @override
  Widget build(BuildContext context) => Theme(
    data: elderTheme,
    child: Builder(builder: buildScreen),
  );

  Widget buildScreen(BuildContext context) {
    final now = DateTime.now();
    final time =
        '${now.hour.toString().padLeft(2, '0')}:${now.minute.toString().padLeft(2, '0')}';
    final size = MediaQuery.sizeOf(context).width * 0.75; // nút SOS ≥ 1/2 màn
    return Scaffold(
      body: SafeArea(
        // Máy màn nhỏ mà hiện đủ các dòng thì cuộn được, không bị cắt; đủ chỗ thì vẫn giãn kín màn như thường
        child: fillOrScroll(Padding(
          padding: const EdgeInsets.all(24),
          // Column co theo bề rộng widget con rộng nhất (nút SOS, chỉ 75% màn hình) nên cần ép full-width
          // ở đây thì center mới canh giữa đúng theo cả màn hình, không phải theo riêng bề rộng nút SOS.
          child: SizedBox(
            width: double.infinity,
            child: Column(
              children: [
                if (offline)
                  Container(
                    width: double.infinity,
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    color: const Color(0xFFFFE08A),
                    child: const Text(
                      'Đang chờ mạng',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 24),
                    ),
                  ),
                // 1. Tên NCT, giờ, ngày — chưa tải xong thì vòng xoay lớn
                if (info == null && error == null && !offline)
                  const SizedBox(
                    width: 48,
                    height: 48,
                    child: CircularProgressIndicator(strokeWidth: 5),
                  )
                else
                  Text(
                    info?['elder']['fullName'] ?? '',
                    style: const TextStyle(
                      fontSize: 32,
                      fontWeight: FontWeight.bold,
                    ),
                    textAlign: TextAlign.center,
                  ),
                Text(
                  '$time · ${formatDate(now.toIso8601String())}',
                  style: const TextStyle(fontSize: 24),
                ),
                const Spacer(),

                // 2. Nút SOS: giữ 3 giây — có sự cố đang mở thì thay bằng nút "Tôi ổn" (chạm để hủy sự cố)
                if (info?['openIncident'] != null)
                  Semantics(
                    button: true,
                    label: 'Nút Tôi ổn. Chạm để báo đã ổn và hủy yêu cầu trợ giúp',
                    child: GestureDetector(
                      onTap: confirmOk,
                      child: Container(
                        width: size,
                        height: size,
                        decoration: const BoxDecoration(color: elderOk, shape: BoxShape.circle),
                        child: const Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(Icons.check_circle, color: Colors.white, size: 64),
                            SizedBox(height: 8),
                            Text(
                              'Tôi ổn',
                              style: TextStyle(fontSize: 40, fontWeight: FontWeight.bold, color: Colors.white),
                            ),
                          ],
                        ),
                      ),
                    ),
                  )
                else
                  Semantics(
                    button: true,
                    label: 'Nút SOS. Giữ 3 giây để gọi trợ giúp',
                    child: Listener(
                      onPointerDown: (_) => startHold(),
                      onPointerUp: (_) => stopHold(),
                      onPointerCancel: (_) => stopHold(),
                      child: SizedBox(
                        width: size,
                        height: size,
                        child: Stack(
                          alignment: Alignment.center,
                          children: [
                            Container(
                              width: size,
                              height: size,
                              decoration: const BoxDecoration(
                                color: emergency,
                                shape: BoxShape.circle,
                              ),
                            ),
                            AnimatedBuilder(
                              animation: hold,
                              builder: (_, _) => SizedBox(
                                width: size - 16,
                                height: size - 16,
                                child: CircularProgressIndicator(
                                  value: hold.value,
                                  strokeWidth: 12,
                                  color: Colors.white,
                                ),
                              ),
                            ),
                            const Column(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Text(
                                  'SOS',
                                  style: TextStyle(
                                    fontSize: 72,
                                    fontWeight: FontWeight.bold,
                                    color: Colors.white,
                                  ),
                                ),
                                Text(
                                  'Giữ 3 giây',
                                  style: TextStyle(
                                    fontSize: 24,
                                    color: Colors.white,
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                const Spacer(),

                // Nút mở E05 — chỉ khi hôm nay có thuốc
                if (hasMedications)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: FilledButton.icon(
                      style: FilledButton.styleFrom(
                        minimumSize: const Size.fromHeight(72),
                        textStyle: const TextStyle(fontSize: 26, fontWeight: FontWeight.bold),
                      ),
                      onPressed: openMedications,
                      icon: const Icon(Icons.medication, size: 32),
                      label: const Text('Thuốc hôm nay'),
                    ),
                  ),

                // 3. Trạng thái vòng tay — chỉ khi có vòng
                ValueListenableBuilder<String?>(
                  valueListenable: BandService.instance.status,
                  builder: (_, status, _) {
                    final label = _bandLabels[status];
                    if (label == null) return const SizedBox.shrink();
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: Text(
                        label.$1,
                        style: TextStyle(
                          fontSize: 24,
                          color: label.$2,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    );
                  },
                ),

                // 4. Dòng gói — chỉ khi không có gói còn hiệu lực
                if (info != null && info!['plan'] == null)
                  const Text(
                    'Chưa có gói dịch vụ — SOS sẽ báo người thân',
                    style: TextStyle(fontSize: 24, color: textElder),
                    textAlign: TextAlign.center,
                  ),
                // 5. Banner thiếu quyền → E02
                if (missingPermissions)
                  Padding(
                    padding: const EdgeInsets.only(top: 12),
                    child: Material(
                      color: const Color(0xFFFFE08A),
                      borderRadius: BorderRadius.circular(12),
                      child: InkWell(
                        borderRadius: BorderRadius.circular(12),
                        onTap: () => Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (_) => const PermissionsScreen(),
                          ),
                        ),
                        child: const Padding(
                          padding: EdgeInsets.all(16),
                          child: Row(
                            children: [
                              Icon(Icons.warning_amber_rounded, size: 32),
                              SizedBox(width: 12),
                              Expanded(
                                child: Text(
                                  'Điện thoại chưa đủ quyền',
                                  style: TextStyle(fontSize: 24),
                                ),
                              ),
                              Icon(Icons.chevron_right, size: 32),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                if (error != null) ...[
                  Text(
                    error!,
                    style: const TextStyle(fontSize: 24, color: emergency),
                    textAlign: TextAlign.center,
                  ),
                  TextButton(
                    onPressed: load,
                    child: const Text(
                      'Thử lại',
                      style: TextStyle(fontSize: 24),
                    ),
                  ),
                ],
              ],
            ),
          ),
        )),
      ),
    );
  }

  // Cao ít nhất bằng màn hình (để Spacer giãn ra), dài hơn thì cuộn
  Widget fillOrScroll(Widget child) => LayoutBuilder(
    builder: (_, box) => SingleChildScrollView(
      child: ConstrainedBox(
        constraints: BoxConstraints(minHeight: box.maxHeight),
        child: IntrinsicHeight(child: child),
      ),
    ),
  );
}
