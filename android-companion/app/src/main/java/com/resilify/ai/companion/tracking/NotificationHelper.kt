package com.resilify.ai.companion.tracking

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.ActivityCompat
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import com.resilify.ai.companion.R
import com.resilify.ai.companion.ui.MainActivity

class NotificationHelper(private val context: Context) {

    companion object {
        const val CHANNEL_LIMITS_ID = "channel_resilify_app_limits"
        const val CHANNEL_SYNC_ID = "channel_resilify_sync"
    }

    init {
        createNotificationChannels()
    }

    fun createNotificationChannels() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

            // App limits channel (High importance with sound and banner)
            val limitsChannel = NotificationChannel(
                CHANNEL_LIMITS_ID,
                context.getString(R.string.channel_limits_name),
                NotificationManager.IMPORTANCE_HIGH
            ).apply {
                description = context.getString(R.string.channel_limits_desc)
                enableVibration(true)
            }
            manager.createNotificationChannel(limitsChannel)

            // Background sync channel (Low importance for background notices)
            val syncChannel = NotificationChannel(
                CHANNEL_SYNC_ID,
                context.getString(R.string.channel_sync_name),
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = context.getString(R.string.channel_sync_desc)
            }
            manager.createNotificationChannel(syncChannel)
        }
    }

    fun showLimitWarningNotification(appName: String, currentMins: Int, limitMins: Int) {
        if (!hasNotificationPermission()) return

        val title = "Resilify AI: 80% Limit Warning"
        val message = "You have used $appName for $currentMins min ($limitMins min daily limit). Consider wrapping up your session soon."
        val notifId = (appName.hashCode() and 0x7FFFFFFF) + 1000

        sendNotification(title, message, notifId, CHANNEL_LIMITS_ID)
    }

    fun showLimitExceededNotification(appName: String, currentMins: Int, limitMins: Int) {
        if (!hasNotificationPermission()) return

        val title = "Resilify AI: Daily Limit Exceeded"
        val message = "You have exceeded your $appName limit of $limitMins min. Current usage is $currentMins min. Time for a healthy digital recharge break!"
        val notifId = (appName.hashCode() and 0x7FFFFFFF) + 2000

        sendNotification(title, message, notifId, CHANNEL_LIMITS_ID)
    }

    private fun sendNotification(title: String, message: String, notificationId: Int, channelId: String) {
        val intent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
        }
        val pendingIntent = PendingIntent.getActivity(
            context,
            notificationId,
            intent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )

        val notification = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(title)
            .setContentText(message)
            .setStyle(NotificationCompat.BigTextStyle().bigText(message))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)
            .build()

        NotificationManagerCompat.from(context).notify(notificationId, notification)
    }

    fun hasNotificationPermission(): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ActivityCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
        } else {
            true
        }
    }
}
