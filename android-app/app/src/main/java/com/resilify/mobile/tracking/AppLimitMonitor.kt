package com.resilify.mobile.tracking

import android.content.Context
import android.util.Log
import com.resilify.mobile.data.api.RetrofitClient
import com.resilify.mobile.data.local.AppDatabase
import com.resilify.mobile.data.local.entity.CachedAppLimitEntity
import com.resilify.mobile.data.local.entity.PendingAlertEventEntity
import com.resilify.mobile.data.model.UsageAlertEventRequest
import com.resilify.mobile.data.repository.AuthRepository
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone

data class LimitCheckOutcome(
    val triggeredAlertsCount: Int,
    val hasPendingSyncAlerts: Boolean
)

class AppLimitMonitor(private val context: Context) {

    companion object {
        private const val TAG = "ResilifyLimitMonitor"
        private const val PREFS_NAME = "resilify_limit_alert_dedup_prefs"
    }

    private val authRepo = AuthRepository(context)
    private val usageHelper = UsageStatsHelper(context)
    private val notificationHelper = NotificationHelper(context)
    private val db = AppDatabase.getInstance(context)
    private val limitDao = db.appLimitDao()
    private val alertDao = db.alertEventDao()
    private val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    suspend fun evaluateLimitsAndSyncAlerts(): LimitCheckOutcome {
        val userId = authRepo.getUserId()
        if (userId.isNullOrBlank() || !authRepo.isLoggedIn()) {
            return LimitCheckOutcome(0, false)
        }

        // 1. Refresh cached limits from backend when connected; fall back to local cache if offline
        val cachedLimits = refreshOrGetCachedLimits(userId)

        // 2. If Usage Access isn't granted yet, flush any previously pending alerts and return gracefully
        if (!usageHelper.hasUsageAccessPermission()) {
            val remaining = flushPendingAlerts(userId)
            return LimitCheckOutcome(0, remaining > 0)
        }

        val todayDate = usageHelper.getLocalDateString()
        cleanupStaleDeduplicationKeys(todayDate)

        var newlyTriggered = 0
        if (cachedLimits.isNotEmpty()) {
            val todayUsage = usageHelper.getTodayAppUsage()
            if (todayUsage.isNotEmpty()) {
                val deviceId = authRepo.getOrCreateDeviceId()
                val utcFormat = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
                    timeZone = TimeZone.getTimeZone("UTC")
                }
                val nowUtcIso = utcFormat.format(Date())

                val limitsByPkg = cachedLimits.filter { it.enabled }
                    .associateBy { it.packageName.lowercase(Locale.ROOT) }
                val limitsByName = cachedLimits.filter { it.enabled }
                    .associateBy { it.appName.lowercase(Locale.ROOT) }

                for (app in todayUsage) {
                    val limitObj = limitsByPkg[app.packageName.lowercase(Locale.ROOT)]
                        ?: limitsByName[app.appName.lowercase(Locale.ROOT)]
                        ?: continue

                    val limitMins = limitObj.dailyLimitMinutes
                    val actualMins = app.durationMinutes
                    val limitSecs = limitMins * 60L
                    val warningSecs = (limitSecs * 80L) / 100L
                    val actualSecs = app.durationSeconds

                    if (limitMins > 0) {
                        // Threshold A: 80% warning
                        if (actualSecs >= warningSecs && actualSecs < limitSecs) {
                            val triggered = handleThresholdTrigger(
                                userId = userId,
                                deviceId = deviceId,
                                packageName = app.packageName,
                                appName = app.appName,
                                actualMins = actualMins,
                                limitMins = limitMins,
                                todayDate = todayDate,
                                alertType = "warning_80",
                                nowUtcIso = nowUtcIso
                            )
                            if (triggered) newlyTriggered++
                        }

                        // Threshold B: 100% limit exceeded
                        if (actualSecs >= limitSecs) {
                            val triggered = handleThresholdTrigger(
                                userId = userId,
                                deviceId = deviceId,
                                packageName = app.packageName,
                                appName = app.appName,
                                actualMins = actualMins,
                                limitMins = limitMins,
                                todayDate = todayDate,
                                alertType = "exceeded_100",
                                nowUtcIso = nowUtcIso
                            )
                            if (triggered) newlyTriggered++
                        }
                    }
                }
            }
        }

        // 3. Synchronize any pending offline or newly recorded alerts with FastAPI backend
        val remainingPending = flushPendingAlerts(userId)
        return LimitCheckOutcome(newlyTriggered, remainingPending > 0)
    }

    private suspend fun handleThresholdTrigger(
        userId: String,
        deviceId: String,
        packageName: String,
        appName: String,
        actualMins: Int,
        limitMins: Int,
        todayDate: String,
        alertType: String,
        nowUtcIso: String
    ): Boolean {
        val baseKey = "${userId}_${deviceId}_${packageName}_${todayDate}_${limitMins}_${alertType}"
        val notifKey = "notif_$baseKey"
        val logKey = "logged_$baseKey"
        var triggeredNow = false

        if (!prefs.getBoolean(notifKey, false)) {
            val posted = if (alertType == "warning_80") {
                notificationHelper.showLimitWarningNotification(
                    appName = appName,
                    packageName = packageName,
                    actualMinutes = actualMins,
                    dailyLimitMinutes = limitMins
                )
            } else {
                notificationHelper.showLimitExceededNotification(
                    appName = appName,
                    packageName = packageName,
                    actualMinutes = actualMins,
                    dailyLimitMinutes = limitMins
                )
            }
            if (posted) {
                prefs.edit().putBoolean(notifKey, true).apply()
                triggeredNow = true
            }
        }

        if (!prefs.getBoolean(logKey, false)) {
            val existingCount = alertDao.countMatchingAlert(
                userId = userId,
                deviceId = deviceId,
                packageName = packageName,
                date = todayDate,
                alertType = alertType,
                dailyLimitMinutes = limitMins
            )
            if (existingCount == 0) {
                alertDao.insertAlert(
                    PendingAlertEventEntity(
                        userId = userId,
                        deviceId = deviceId,
                        packageName = packageName,
                        appName = appName,
                        alertType = alertType,
                        durationMinutes = actualMins,
                        dailyLimitMinutes = limitMins,
                        date = todayDate,
                        alertTimestamp = nowUtcIso,
                        alertStatus = "triggered",
                        isSynced = false
                    )
                )
            }
            prefs.edit().putBoolean(logKey, true).apply()
        }
        return triggeredNow
    }

    private suspend fun refreshOrGetCachedLimits(userId: String): List<CachedAppLimitEntity> {
        return try {
            val api = RetrofitClient.getApiService(context)
            val res = api.getAppLimits()
            if (res.isSuccessful && res.body() != null) {
                val remoteLimits = res.body()!!
                val entities = remoteLimits.map { dto ->
                    CachedAppLimitEntity(
                        userId = userId,
                        packageName = dto.packageName,
                        id = dto.id,
                        appName = dto.appName,
                        dailyLimitMinutes = dto.dailyLimitMinutes,
                        enabled = dto.enabled
                    )
                }
                limitDao.clearLimitsForUser(userId)
                if (entities.isNotEmpty()) {
                    limitDao.insertLimits(entities)
                }
                entities.filter { it.enabled }
            } else {
                limitDao.getEnabledLimitsForUser(userId)
            }
        } catch (e: Exception) {
            Log.d(TAG, "Offline or backend unavailable; using locally cached app limits.")
            limitDao.getEnabledLimitsForUser(userId)
        }
    }

    private suspend fun flushPendingAlerts(userId: String): Int {
        val pending = alertDao.getPendingAlerts(userId)
        if (pending.isEmpty()) return 0

        val syncedIds = mutableListOf<Long>()
        val api = RetrofitClient.getApiService(context)

        for (item in pending) {
            try {
                val req = UsageAlertEventRequest(
                    packageName = item.packageName,
                    appName = item.appName,
                    alertType = item.alertType,
                    durationMinutes = item.durationMinutes,
                    dailyLimitMinutes = item.dailyLimitMinutes,
                    date = item.date,
                    deviceId = item.deviceId,
                    alertTimestamp = item.alertTimestamp,
                    alertStatus = item.alertStatus
                )
                val res = api.logAlertEvent(req)
                if (res.isSuccessful) {
                    syncedIds.add(item.localId)
                }
            } catch (e: Exception) {
                // Keep unsynced in Room for automatic retry when online
                Log.d(TAG, "Deferred alert sync while backend unreachable.")
                break
            }
        }

        if (syncedIds.isNotEmpty()) {
            alertDao.markAsSynced(syncedIds)
            alertDao.deleteSyncedAlerts()
        }

        return alertDao.getPendingAlerts(userId).size
    }

    private fun cleanupStaleDeduplicationKeys(todayDate: String) {
        val allKeys = prefs.all.keys
        val editor = prefs.edit()
        var modified = false
        for (key in allKeys) {
            if ((key.startsWith("notif_") || key.startsWith("logged_")) && !key.contains("_${todayDate}_")) {
                editor.remove(key)
                modified = true
            }
        }
        if (modified) {
            editor.apply()
        }
    }
}
