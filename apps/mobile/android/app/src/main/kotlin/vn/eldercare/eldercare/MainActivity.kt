package vn.eldercare.eldercare

import android.app.NotificationChannel
import android.app.NotificationManager
import android.media.AudioAttributes
import android.net.Uri
import android.os.Bundle
import android.view.WindowManager
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {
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
    }

    // Kênh thông báo (FSD §2.5): sự cố mới ưu tiên cao; nhiệm vụ cứu hộ ưu tiên cao + âm riêng; còn lại mặc định.
    // Backend chọn kênh theo type (backend/src/utils/push.js). minSdk 26 nên luôn có NotificationChannel.
    private fun createNotificationChannels() {
        val manager = getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel("urgent", "Sự cố khẩn cấp", NotificationManager.IMPORTANCE_HIGH))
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
