package com.resilify.ai.companion.tracking

import android.app.AppOpsManager
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Process
import android.provider.Settings
import java.text.SimpleDateFormat
import java.util.Calendar
import java.util.Date
import java.util.Locale
import java.util.TimeZone

data class AppUsageItem(
    val packageName: String,
    val appName: String,
    val durationMinutes: Int,
    val durationSeconds: Long,
    val date: String,
    val timezone: String,
    val sessions: Int = 1,
    val lastUsedTimestamp: Long = 0L
)

class UsageStatsHelper(private val context: Context) {

    private val usageStatsManager =
        context.getSystemService(Context.USAGE_STATS_SERVICE) as? UsageStatsManager

    private val packageManager: PackageManager = context.packageManager

    fun hasUsageAccessPermission(): Boolean {
        val appOps = context.getSystemService(Context.APP_OPS_SERVICE) as? AppOpsManager
            ?: return false
        val mode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            appOps.unsafeCheckOpNoThrow(
                AppOpsManager.OPSTR_GET_USAGE_STATS,
                Process.myUid(),
                context.packageName
            )
        } else {
            @Suppress("DEPRECATION")
            appOps.checkOpNoThrow(
                AppOpsManager.OPSTR_GET_USAGE_STATS,
                Process.myUid(),
                context.packageName
            )
        }
        return mode == AppOpsManager.MODE_ALLOWED
    }

    fun openUsageAccessSettings() {
        val intent = Intent(Settings.ACTION_USAGE_ACCESS_SETTINGS).apply {
            flags = Intent.FLAG_ACTIVITY_NEW_TASK
        }
        context.startActivity(intent)
    }

    /**
     * Collects foreground screen time strictly for the present local calendar day
     * (from local midnight 00:00:00.000 to current time) using UsageEvents.
     */
    fun getTodayAppUsage(): List<AppUsageItem> {
        if (!hasUsageAccessPermission() || usageStatsManager == null) {
            return emptyList()
        }

        val localTz = TimeZone.getDefault()
        val calendar = Calendar.getInstance(localTz).apply {
            set(Calendar.HOUR_OF_DAY, 0)
            set(Calendar.MINUTE, 0)
            set(Calendar.SECOND, 0)
            set(Calendar.MILLISECOND, 0)
        }
        val startTime = calendar.timeInMillis
        val endTime = System.currentTimeMillis()
        val todayDate = SimpleDateFormat("yyyy-MM-dd", Locale.US).apply {
            timeZone = localTz
        }.format(Date(startTime))
        val tzId = localTz.id

        val events = usageStatsManager.queryEvents(startTime, endTime) ?: return emptyList()
        val event = UsageEvents.Event()

        val durationMsMap = mutableMapOf<String, Long>()
        val sessionCountMap = mutableMapOf<String, Int>()
        val lastUsedMap = mutableMapOf<String, Long>()

        var activePkg: String? = null
        var activeStartMs = 0L
        var sawLifecycleEvent = false

        while (events.hasNextEvent()) {
            events.getNextEvent(event)
            val pkg = event.packageName ?: continue
            val ts = event.timeStamp.coerceIn(startTime, endTime)
            val type = event.eventType

            if (type == UsageEvents.Event.ACTIVITY_RESUMED || type == UsageEvents.Event.MOVE_TO_FOREGROUND) {
                val prevPkg = activePkg
                if (prevPkg != null && prevPkg != pkg) {
                    val elapsed = (ts - activeStartMs).coerceAtLeast(0L)
                    durationMsMap[prevPkg] = (durationMsMap[prevPkg] ?: 0L) + elapsed
                }
                if (activePkg != pkg) {
                    sessionCountMap[pkg] = (sessionCountMap[pkg] ?: 0) + 1
                    activePkg = pkg
                    activeStartMs = ts
                }
                lastUsedMap[pkg] = maxOf(lastUsedMap[pkg] ?: 0L, ts)
                sawLifecycleEvent = true
            } else if (
                type == UsageEvents.Event.ACTIVITY_PAUSED ||
                type == UsageEvents.Event.MOVE_TO_BACKGROUND ||
                type == 23
            ) {
                if (activePkg == pkg) {
                    val elapsed = (ts - activeStartMs).coerceAtLeast(0L)
                    durationMsMap[pkg] = (durationMsMap[pkg] ?: 0L) + elapsed
                    activePkg = null
                } else if (!sawLifecycleEvent) {
                    val elapsed = (ts - startTime).coerceAtLeast(0L)
                    durationMsMap[pkg] = (durationMsMap[pkg] ?: 0L) + elapsed
                    sessionCountMap[pkg] = maxOf(sessionCountMap[pkg] ?: 0, 1)
                }
                lastUsedMap[pkg] = maxOf(lastUsedMap[pkg] ?: 0L, ts)
                sawLifecycleEvent = true
            }
        }

        activePkg?.let { pkg ->
            val remaining = (endTime - activeStartMs).coerceAtLeast(0L)
            durationMsMap[pkg] = (durationMsMap[pkg] ?: 0L) + remaining
            lastUsedMap[pkg] = endTime
        }

        val items = mutableListOf<AppUsageItem>()
        for ((pkg, totalMs) in durationMsMap) {
            if (pkg == context.packageName || pkg == "com.android.systemui" || pkg.startsWith("com.android.launcher") || pkg == "com.miui.home") {
                continue
            }
            val seconds = totalMs / 1000L
            if (seconds < 30L) continue
            val minutes = (seconds / 60L).toInt()
            if (minutes <= 0) continue

            items.add(
                AppUsageItem(
                    packageName = pkg,
                    appName = resolveAppName(pkg),
                    durationMinutes = minutes,
                    durationSeconds = seconds,
                    date = todayDate,
                    timezone = tzId,
                    sessions = maxOf(sessionCountMap[pkg] ?: 1, 1),
                    lastUsedTimestamp = lastUsedMap[pkg] ?: endTime
                )
            )
        }

        return items.sortedByDescending { it.durationMinutes }
    }

    private fun resolveAppName(packageName: String): String {
        return try {
            val appInfo = packageManager.getApplicationInfo(packageName, 0)
            packageManager.getApplicationLabel(appInfo).toString()
        } catch (e: Exception) {
            when {
                packageName.contains("instagram") -> "Instagram"
                packageName.contains("youtube") -> "YouTube"
                packageName.contains("whatsapp") -> "WhatsApp"
                packageName.contains("reddit") -> "Reddit"
                packageName.contains("facebook") -> "Facebook"
                packageName.contains("snapchat") -> "Snapchat"
                packageName.contains("chrome") -> "Chrome"
                packageName.contains("twitter") || packageName.contains("x.android") -> "X (Twitter)"
                packageName.contains("linkedin") -> "LinkedIn"
                packageName.contains("spotify") -> "Spotify"
                packageName.contains("telegram") -> "Telegram"
                else -> packageName.substringAfterLast('.')
            }
        }
    }
}
