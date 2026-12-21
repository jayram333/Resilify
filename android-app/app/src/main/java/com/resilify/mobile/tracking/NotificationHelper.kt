package com.resilify.mobile.tracking

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.provider.Settings
import androidx.core.app.ActivityCompat
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.app.TaskStackBuilder
import androidx.core.content.ContextCompat
import com.resilify.mobile.R
import com.resilify.mobile.ui.apps.AppUsageActivity
import com.resilify.mobile.ui.dashboard.DashboardActivity

class NotificationHelper(private val context: Context) {

    companion object {
        const val CHANNEL_LIMITS_ID = "resilify_limit_alerts"
        const val CHANNEL_REMINDERS_ID = "resilify_daily_reminders"
        const val CHANNEL_PAIRING_ID = "resilify_device_pairing"
        const val CHANNEL_SECURITY_ID = "resilify_security_alerts"
        const val CHANNEL_SYSTEM_ID = "resilify_system_notifications"
        const val EXTRA_FROM_NOTIFICATION = "extra_from_notification"
        const val EXTRA_PACKAGE_NAME = "extra_package_name"
    }

    init {
        createNotificationChannels()
    }

    fun createNotificationChannels() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            val channels = listOf(
                NotificationChannel(
                    CHANNEL_LIMITS_ID,
                    context.getString(R.string.channel_limits_name),
                    NotificationManager.IMPORTANCE_HIGH
                ).apply {
                    description = context.getString(R.string.channel_limits_desc)
                    enableVibration(true)
                    lockscreenVisibility = NotificationCompat.VISIBILITY_PUBLIC
                },
                NotificationChannel(
                    CHANNEL_REMINDERS_ID,
                    "Daily Wellbeing Reminders",
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "Mindful break and daily digital balance reminders"
                    lockscreenVisibility = NotificationCompat.VISIBILITY_PUBLIC
                },
                NotificationChannel(
                    CHANNEL_PAIRING_ID,
                    "Device Pairing & Sync",
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "Android device connection and synchronization updates"
                },
                NotificationChannel(
                    CHANNEL_SECURITY_ID,
                    "Account Security Alerts",
                    NotificationManager.IMPORTANCE_HIGH
                ).apply {
                    description = "Password resets and security status notifications"
                    enableVibration(true)
                    lockscreenVisibility = NotificationCompat.VISIBILITY_PUBLIC
                },
                NotificationChannel(
                    CHANNEL_SYSTEM_ID,
                    "RESILIFY System Updates",
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "General digital wellbeing announcements from RESILIFY"
                }
            )
            manager.createNotificationChannels(channels)
        }
    }

    fun hasNotificationPermission(): Boolean {
        val runtimeGranted = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ActivityCompat.checkSelfPermission(
                context,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
        } else {
            true
        }
        return runtimeGranted && NotificationManagerCompat.from(context).areNotificationsEnabled()
    }

    fun openNotificationSettings() {
        val intent = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
                putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
            }
        } else {
            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
                data = android.net.Uri.fromParts("package", context.packageName, null)
            }
        }
        intent.flags = Intent.FLAG_ACTIVITY_NEW_TASK
        context.startActivity(intent)
    }

    fun showLimitWarningNotification(
        appName: String,
        packageName: String,
        actualMinutes: Int,
        dailyLimitMinutes: Int
    ): Boolean {
        val notificationId = ((packageName + "_warning_80_" + dailyLimitMinutes).hashCode() and 0x7FFFFFFF) + 2000
        return showThresholdNotificationInternal(
            notificationId = notificationId,
            title = "$appName: 80% Daily Limit Reached",
            body = "You have used $appName for $actualMinutes minutes out of your $dailyLimitMinutes minute daily limit.",
            packageName = packageName
        )
    }

    fun showLimitExceededNotification(
        appName: String,
        packageName: String,
        actualMinutes: Int,
        dailyLimitMinutes: Int
    ): Boolean {
        val notificationId = ((packageName + "_exceeded_100_" + dailyLimitMinutes).hashCode() and 0x7FFFFFFF) + 1000
        return showThresholdNotificationInternal(
            notificationId = notificationId,
            title = "$appName Daily Limit Exceeded",
            body = "You have exceeded your $appName daily limit of $dailyLimitMinutes minutes. Today's usage: $actualMinutes minutes.",
            packageName = packageName
        )
    }

    private fun showThresholdNotificationInternal(
        notificationId: Int,
        title: String,
        body: String,
        packageName: String
    ): Boolean {
        if (!hasNotificationPermission()) {
            return false
        }

        createNotificationChannels()

        val usageIntent = Intent(context, AppUsageActivity::class.java).apply {
            putExtra(EXTRA_FROM_NOTIFICATION, true)
            putExtra(EXTRA_PACKAGE_NAME, packageName)
        }

        val pendingIntent = TaskStackBuilder.create(context).run {
            addNextIntentWithParentStack(Intent(context, DashboardActivity::class.java))
            addNextIntent(usageIntent)
            getPendingIntent(
                notificationId,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
        }

        val notification = NotificationCompat.Builder(context, CHANNEL_LIMITS_ID)
            .setSmallIcon(R.drawable.ic_warning)
            .setColor(ContextCompat.getColor(context, R.color.primary))
            .setContentTitle(title)
            .setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setCategory(NotificationCompat.CATEGORY_REMINDER)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)
            .build()

        return try {
            NotificationManagerCompat.from(context).notify(notificationId, notification)
            true
        } catch (se: SecurityException) {
            false
        }
    }

    fun showPushNotification(
        title: String,
        body: String,
        channelId: String = CHANNEL_SYSTEM_ID,
        deepLink: String? = null,
        notificationId: Int = (System.currentTimeMillis() and 0x7FFFFFFF).toInt()
    ): Boolean {
        if (!hasNotificationPermission()) {
            return false
        }

        createNotificationChannels()

        val resolvedChannel = when (channelId) {
            CHANNEL_LIMITS_ID, CHANNEL_REMINDERS_ID, CHANNEL_PAIRING_ID, CHANNEL_SECURITY_ID, CHANNEL_SYSTEM_ID -> channelId
            else -> CHANNEL_SYSTEM_ID
        }

        val targetActivity = if (deepLink == "resilify://usage") {
            AppUsageActivity::class.java
        } else {
            DashboardActivity::class.java
        }

        val tapIntent = Intent(context, targetActivity).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
            putExtra(EXTRA_FROM_NOTIFICATION, true)
        }

        val pendingIntent = TaskStackBuilder.create(context).run {
            if (targetActivity != DashboardActivity::class.java) {
                addNextIntentWithParentStack(Intent(context, DashboardActivity::class.java))
            }
            addNextIntent(tapIntent)
            getPendingIntent(
                notificationId,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
        }

        val priority = if (resolvedChannel == CHANNEL_LIMITS_ID || resolvedChannel == CHANNEL_SECURITY_ID) {
            NotificationCompat.PRIORITY_HIGH
        } else {
            NotificationCompat.PRIORITY_DEFAULT
        }

        val notification = NotificationCompat.Builder(context, resolvedChannel)
            .setSmallIcon(R.drawable.ic_warning)
            .setColor(ContextCompat.getColor(context, R.color.primary))
            .setContentTitle(title)
            .setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body))
            .setPriority(priority)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setAutoCancel(true)
            .setContentIntent(pendingIntent)
            .build()

        return try {
            NotificationManagerCompat.from(context).notify(notificationId, notification)
            true
        } catch (se: SecurityException) {
            false
        }
    }
}
