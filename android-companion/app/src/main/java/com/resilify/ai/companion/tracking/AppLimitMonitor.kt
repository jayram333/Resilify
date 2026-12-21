package com.resilify.ai.companion.tracking

import android.content.Context
import android.content.SharedPreferences
import com.resilify.ai.companion.data.model.AppLimitDto
import com.resilify.ai.companion.data.repository.UsageRepository
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class AppLimitMonitor(private val context: Context) {

    private val usageStatsHelper = UsageStatsHelper(context)
    private val notificationHelper = NotificationHelper(context)
    private val usageRepository = UsageRepository(context)
    private val prefs: SharedPreferences =
        context.getSharedPreferences("resilify_limit_alert_prefs", Context.MODE_PRIVATE)

    suspend fun evaluateLimitsAndNotify(limits: List<AppLimitDto>) {
        if (limits.isEmpty()) return
        val todayUsage = usageStatsHelper.getTodayAppUsage()
        if (todayUsage.isEmpty()) return

        val todayDate = SimpleDateFormat("yyyy-MM-dd", Locale.US).format(Date())

        val limitsByPkg = limits.filter { it.enabled }.associateBy { it.packageName }
        val limitsByName = limits.filter { it.enabled }.associateBy { it.appName.lowercase(Locale.ROOT) }

        for (app in todayUsage) {
            val limitObj = limitsByPkg[app.packageName]
                ?: limitsByName[app.appName.lowercase(Locale.ROOT)]
                ?: continue

            val limitMins = limitObj.dailyLimitMinutes
            val currentMins = app.durationMinutes

            // Keys for daily deduplication
            val key80 = "alert_${app.packageName}_${todayDate}_80"
            val key100 = "alert_${app.packageName}_${todayDate}_100"

            // 1. Check 100% threshold
            if (currentMins >= limitMins) {
                val alreadySent100 = prefs.getBoolean(key100, false)
                if (!alreadySent100) {
                    notificationHelper.showLimitExceededNotification(app.appName, currentMins, limitMins)
                    prefs.edit().putBoolean(key100, true).apply()

                    // Log event to backend asynchronously
                    CoroutineScope(Dispatchers.IO).launch {
                        usageRepository.logAlertEvent(
                            packageName = app.packageName,
                            appName = app.appName,
                            alertType = "exceeded_100",
                            durationMins = currentMins,
                            limitMins = limitMins,
                            date = todayDate
                        )
                    }
                }
            }
            // 2. Check 80% warning threshold
            else if (currentMins >= (limitMins * 0.8).toInt()) {
                val alreadySent80 = prefs.getBoolean(key80, false)
                if (!alreadySent80) {
                    notificationHelper.showLimitWarningNotification(app.appName, currentMins, limitMins)
                    prefs.edit().putBoolean(key80, true).apply()

                    CoroutineScope(Dispatchers.IO).launch {
                        usageRepository.logAlertEvent(
                            packageName = app.packageName,
                            appName = app.appName,
                            alertType = "warning_80",
                            durationMins = currentMins,
                            limitMins = limitMins,
                            date = todayDate
                        )
                    }
                }
            }
        }
    }
}
