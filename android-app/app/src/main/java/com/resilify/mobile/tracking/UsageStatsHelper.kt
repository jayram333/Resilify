package com.resilify.mobile.tracking

import android.app.AppOpsManager
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Process
import android.provider.Settings
import com.resilify.mobile.data.model.AppUsageComparisonItem
import com.resilify.mobile.data.model.AppUsageItem
import com.resilify.mobile.data.model.DailyUsageSummary
import com.resilify.mobile.data.model.UsageDiagnosticsReport
import java.text.SimpleDateFormat
import java.util.*
import kotlin.math.roundToInt

class UsageStatsHelper(private val context: Context) {

    private val packageManager: PackageManager = context.packageManager
    private val usageStatsManager =
        context.getSystemService(Context.USAGE_STATS_SERVICE) as? UsageStatsManager

    companion object {
        // Look back up to 6 hours before local midnight to capture apps open continuously across 00:00
        private const val MIDNIGHT_LOOKBACK_MS = 6L * 60L * 60L * 1000L
    }

    fun hasUsageAccessPermission(): Boolean {
        val appOps = context.getSystemService(Context.APP_OPS_SERVICE) as? AppOpsManager ?: return false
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

    fun getLocalDateString(): String {
        val localTz = TimeZone.getDefault()
        return SimpleDateFormat("yyyy-MM-dd", Locale.US).apply {
            timeZone = localTz
        }.format(Date())
    }

    /**
     * Collects foreground screen time strictly for the PRESENT local calendar day:
     * from today's device-local midnight (00:00:00.000) up to current timestamp.
     * Retains short sessions >= 1s and calculates totals in seconds internally.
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
        val todayLocalDate = SimpleDateFormat("yyyy-MM-dd", Locale.US).apply {
            timeZone = localTz
        }.format(Date(startTime))
        return getAppUsageForWindow(startTime, endTime, todayLocalDate, localTz.id)
    }

    /**
     * Collects past local calendar-day usage for up to [days] previous days.
     */
    fun getHistoricalAppUsage(days: Int = 30): List<AppUsageItem> {
        if (!hasUsageAccessPermission() || usageStatsManager == null || days <= 0) {
            return emptyList()
        }

        val localTz = TimeZone.getDefault()
        val dateFmt = SimpleDateFormat("yyyy-MM-dd", Locale.US).apply {
            timeZone = localTz
        }
        val tzId = localTz.id
        val allHistorical = mutableListOf<AppUsageItem>()

        for (offset in 1..days) {
            val dayStartCal = Calendar.getInstance(localTz).apply {
                add(Calendar.DAY_OF_YEAR, -offset)
                set(Calendar.HOUR_OF_DAY, 0)
                set(Calendar.MINUTE, 0)
                set(Calendar.SECOND, 0)
                set(Calendar.MILLISECOND, 0)
            }
            val startTime = dayStartCal.timeInMillis
            val dayEndCal = (dayStartCal.clone() as Calendar).apply {
                add(Calendar.DAY_OF_YEAR, 1)
            }
            val endTime = dayEndCal.timeInMillis - 1L
            val dayDateStr = dateFmt.format(Date(startTime))
            val dayItems = getAppUsageForWindow(startTime, endTime, dayDateStr, tzId)
            allHistorical.addAll(dayItems)
        }

        return allHistorical
    }

    private fun queryRawEvents(queryStartMs: Long, queryEndMs: Long): List<RawUsageEvent> {
        val mgr = usageStatsManager ?: return emptyList()
        val events = mgr.queryEvents(queryStartMs, queryEndMs) ?: return emptyList()
        val event = UsageEvents.Event()
        val raw = mutableListOf<RawUsageEvent>()
        while (events.hasNextEvent()) {
            events.getNextEvent(event)
            val pkg = event.packageName ?: ""
            raw.add(
                RawUsageEvent(
                    packageName = pkg,
                    eventType = event.eventType,
                    timestampMs = event.timeStamp
                )
            )
        }
        return raw
    }

    private fun getAppUsageForWindow(
        startTime: Long,
        endTime: Long,
        localDate: String,
        tzId: String
    ): List<AppUsageItem> {
        if (usageStatsManager == null || endTime <= startTime) {
            return emptyList()
        }

        val lookbackStart = (startTime - MIDNIGHT_LOOKBACK_MS).coerceAtLeast(0L)
        val rawEvents = queryRawEvents(lookbackStart, endTime)
        val aggregated = ForegroundSessionAggregator.aggregate(rawEvents, startTime, endTime)

        val resultList = mutableListOf<AppUsageItem>()
        var totalDaySeconds = 0L

        for (metrics in aggregated.apps) {
            if (isExcludedComponent(metrics.packageName)) continue

            val seconds = metrics.durationSeconds
            val minutes = (seconds / 60.0).roundToInt()
            val appName = resolveAppLabel(metrics.packageName)
            totalDaySeconds += seconds

            resultList.add(
                AppUsageItem(
                    packageName = metrics.packageName,
                    appName = appName,
                    durationSeconds = seconds,
                    durationMinutes = minutes,
                    sessions = metrics.sessions,
                    lastUsedTimestamp = metrics.lastUsedTimestamp,
                    date = localDate,
                    timezone = tzId
                )
            )
        }

        resultList.sortByDescending { it.durationSeconds }

        return if (totalDaySeconds > 0) {
            resultList.map {
                it.copy(usagePercentage = (it.durationSeconds.toFloat() / totalDaySeconds) * 100f)
            }
        } else {
            resultList
        }
    }

    fun getTodaySummary(): DailyUsageSummary {
        val todayStr = getLocalDateString()
        val apps = getTodayAppUsage()
        val totalSec = apps.sumOf { it.durationSeconds }
        val totalMin = (totalSec / 60.0).roundToInt()
        val topApps = apps.take(5)

        return DailyUsageSummary(
            date = todayStr,
            totalSeconds = totalSec,
            totalMinutes = totalMin,
            appsCount = apps.size,
            topApps = topApps
        )
    }

    /**
     * Generates a transparent diagnostic comparison between UsageEvents session reconstruction,
     * UsageStatsManager daily buckets, excluded system/launcher/RESILIFY totals, and <30s short sessions.
     */
    fun getTodayDiagnostics(): UsageDiagnosticsReport {
        val localTz = TimeZone.getDefault()
        val calendar = Calendar.getInstance(localTz).apply {
            set(Calendar.HOUR_OF_DAY, 0)
            set(Calendar.MINUTE, 0)
            set(Calendar.SECOND, 0)
            set(Calendar.MILLISECOND, 0)
        }
        val startTime = calendar.timeInMillis
        val endTime = System.currentTimeMillis()
        val todayDate = getLocalDateString()

        if (!hasUsageAccessPermission() || usageStatsManager == null) {
            return UsageDiagnosticsReport(
                date = todayDate,
                timezone = localTz.id,
                eventsTotalSeconds = 0L,
                usageStatsAggregateSeconds = 0L,
                includedAppSeconds = 0L,
                excludedSystemSeconds = 0L,
                shortSessionSeconds = 0L,
                excludedPackages = emptyList(),
                perAppComparison = emptyList(),
                collectionTimestamp = endTime
            )
        }

        val lookbackStart = (startTime - MIDNIGHT_LOOKBACK_MS).coerceAtLeast(0L)
        val rawEvents = queryRawEvents(lookbackStart, endTime)
        val agg = ForegroundSessionAggregator.aggregate(rawEvents, startTime, endTime)

        var eventsTotalAll = 0L
        var includedSeconds = 0L
        var excludedSeconds = 0L
        var shortSessionSecs = 0L
        val excludedPkgs = mutableSetOf<String>()
        val eventsByPkg = mutableMapOf<String, Long>()

        for (m in agg.apps) {
            eventsTotalAll += m.durationSeconds
            if (isExcludedComponent(m.packageName)) {
                excludedSeconds += m.durationSeconds
                excludedPkgs.add(m.packageName)
            } else {
                includedSeconds += m.durationSeconds
                eventsByPkg[m.packageName] = m.durationSeconds
                if (m.durationSeconds < 30L) {
                    shortSessionSecs += m.durationSeconds
                }
            }
        }

        // Compare against Android UsageStatsManager daily aggregate buckets
        val statsMap = usageStatsManager.queryAndAggregateUsageStats(startTime, endTime) ?: emptyMap()
        val statsByPkg = mutableMapOf<String, Long>()
        var usageStatsTotalIncluded = 0L

        for ((pkg, usageStats) in statsMap) {
            val sec = usageStats.totalTimeInForeground / 1000L
            if (sec < 1L) continue
            if (!isExcludedComponent(pkg)) {
                statsByPkg[pkg] = sec
                usageStatsTotalIncluded += sec
            }
        }

        val allPkgs = (eventsByPkg.keys + statsByPkg.keys).distinct()
        val comparison = allPkgs.map { pkg ->
            val evSec = eventsByPkg[pkg] ?: 0L
            val stSec = statsByPkg[pkg] ?: 0L
            AppUsageComparisonItem(
                packageName = pkg,
                appName = resolveAppLabel(pkg),
                eventsSeconds = evSec,
                usageStatsSeconds = stSec,
                diffSeconds = stSec - evSec
            )
        }.sortedByDescending { maxOf(it.eventsSeconds, it.usageStatsSeconds) }.take(15)

        return UsageDiagnosticsReport(
            date = todayDate,
            timezone = localTz.id,
            eventsTotalSeconds = eventsTotalAll,
            usageStatsAggregateSeconds = usageStatsTotalIncluded,
            includedAppSeconds = includedSeconds,
            excludedSystemSeconds = excludedSeconds,
            shortSessionSeconds = shortSessionSecs,
            excludedPackages = excludedPkgs.sorted(),
            perAppComparison = comparison,
            collectionTimestamp = endTime
        )
    }

    private fun resolveAppLabel(packageName: String): String {
        return try {
            val appInfo = packageManager.getApplicationInfo(packageName, 0)
            packageManager.getApplicationLabel(appInfo).toString()
        } catch (e: Exception) {
            packageName.substringAfterLast('.').replaceFirstChar { it.uppercase() }
        }
    }

    private fun isExcludedComponent(packageName: String): Boolean {
        if (packageName == context.packageName) return true
        if (packageName == "android" || packageName == "com.android.systemui") return true
        if (
            packageName.startsWith("com.android.launcher") ||
            packageName == "com.miui.home" ||
            packageName == "com.sec.android.app.launcher" ||
            packageName == "com.oppo.launcher" ||
            packageName == "com.coloros.launcher" ||
            packageName == "com.vivo.launcher" ||
            packageName == "com.oneplus.launcher" ||
            packageName == "com.google.android.apps.nexuslauncher" ||
            packageName == "com.huawei.android.launcher" ||
            packageName == "com.transsion.XOSLauncher" ||
            packageName == "com.google.android.inputmethod.latin"
        ) {
            return true
        }
        return false
    }
}
