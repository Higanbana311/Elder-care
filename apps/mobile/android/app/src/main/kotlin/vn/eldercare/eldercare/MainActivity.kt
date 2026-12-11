package vn.eldercare.eldercare

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.media.AudioAttributes
import android.media.Ringtone
import android.media.RingtoneManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.VibrationEffect
import android.os.Vibrator
import android.view.WindowManager
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
    private var alarmTone: Ringtone? = null
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        createNotificationChannels()
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        // Chặn chụp / quay màn hình ở màn nhạy cảm (FSD §2, FLAG_SECURE) — Dart gọi từ lib/shared/secure_screen.dart
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "eldercare/secure").setMethodCallHandler { call, result ->
            if (call.arguments == true) {
                window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
            } else {
                window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE)
            }
            result.success(null)
        }
        // Báo động SOS khi app đang mở (lib/shared/push.dart): chuông báo thức lặp + rung liên tục tới khi người thân bấm "Xem ngay"
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, "eldercare/alarm").setMethodCallHandler { call, result ->
            if (call.method == "start") startAlarm() else stopAlarm()
            result.success(null)
        }
    }

    private fun startAlarm() {
        stopAlarm()
        alarmTone = RingtoneManager.getRingtone(this, RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM))?.apply {
            audioAttributes = AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_ALARM).build() // kêu theo âm lượng báo thức
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) isLooping = true
            play()
        }
        getSystemService(Vibrator::class.java)?.vibrate(VibrationEffect.createWaveform(longArrayOf(0, 1000, 500), 0))
    }

    private fun stopAlarm() {
        alarmTone?.stop()
        alarmTone = null
        getSystemService(Vibrator::class.java)?.cancel()
    }

    override fun onDestroy() {
        stopAlarm()
        super.onDestroy()
    }

    // Kênh thông báo (FSD §2.5): SOS / sự cố mới = báo động; nhiệm vụ cứu hộ ưu tiên cao + âm riêng; còn lại mặc định.
    // Backend chọn kênh theo type (backend/src/utils/push.js). minSdk 26 nên luôn có NotificationChannel.
    // Kênh đã tạo thì Android không cho đổi âm / rung, nên đổi cấu hình phải đổi id kênh.
    private fun createNotificationChannels() {
        val manager = getSystemService(NotificationManager::class.java)
        manager.deleteNotificationChannel("urgent") // kênh cũ, thay bằng "sos"
        val sos = NotificationChannel("sos", "SOS khẩn cấp", NotificationManager.IMPORTANCE_HIGH)
        sos.setSound(
            RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM),
            AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ALARM) // âm lượng báo thức: vẫn kêu khi máy để chế độ rung
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build(),
        )
        sos.enableVibration(true)
        sos.vibrationPattern = longArrayOf(0, 1000, 500, 1000, 500, 1000, 500, 1000, 500, 1000)
        sos.enableLights(true)
        sos.lockscreenVisibility = Notification.VISIBILITY_PUBLIC
        manager.createNotificationChannel(sos)
        val mission = NotificationChannel("mission", "Nhiệm vụ cứu hộ", NotificationManager.IMPORTANCE_HIGH)
        mission.setSound(
            Uri.parse("android.resource://$packageName/${R.raw.mission_alert}"),
            AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build(),
        )
        manager.createNotificationChannel(mission)
        manager.createNotificationChannel(NotificationChannel("general", "Thông báo chung", NotificationManager.IMPORTANCE_DEFAULT))
    }
}
