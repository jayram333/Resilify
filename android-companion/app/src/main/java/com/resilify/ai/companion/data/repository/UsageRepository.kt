package com.resilify.ai.companion.data.repository

import android.content.Context
import com.resilify.ai.companion.data.api.RetrofitClient
import com.resilify.ai.companion.data.model.*
import com.resilify.ai.companion.tracking.UsageStatsHelper
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class UsageRepository(private val context: Context) {

    private val authRepo = AuthRepository(context)
    private val usageHelper = UsageStatsHelper(context)

    suspend fun syncCurrentUsage(): Result<MobileSyncResponse> {
        val token = authRepo.getToken()
        if (token.isNullOrBlank()) {
            return Result.failure(Exception("User not authenticated. Please log in first."))
        }

        if (!usageHelper.hasUsageAccessPermission()) {
            return Result.failure(Exception("Usage Access permission not granted."))
        }

        return try {
            val deviceId = authRepo.getOrCreateDeviceId()
            val deviceModel = android.os.Build.MODEL ?: "Android Device"
            val tz = java.util.TimeZone.getDefault().id
            val utcFormat = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
                timeZone = java.util.TimeZone.getTimeZone("UTC")
            }
            val nowIso = utcFormat.format(Date())
            val localDate = SimpleDateFormat("yyyy-MM-dd", Locale.US).apply {
                timeZone = java.util.TimeZone.getDefault()
            }.format(Date())

            val rawAppList = usageHelper.getTodayAppUsage()
            val dtoList = rawAppList.map { app ->
                AndroidUsageRecordDto(
                    packageName = app.packageName,
                    appName = app.appName,
                    durationMinutes = app.durationMinutes,
                    usageDurationSeconds = app.durationSeconds,
                    date = app.date,
                    sessions = app.sessions,
                    lastUsedTimestamp = app.lastUsedTimestamp,
                    timezone = app.timezone,
                    deviceId = deviceId
                )
            }

            val syncReq = MobileSyncRequest(
                deviceId = deviceId,
                deviceModel = deviceModel,
                syncTimestamp = nowIso,
                timezone = tz,
                localDate = localDate,
                records = dtoList
            )

            val api = RetrofitClient.getApiService(context)
            val res = api.syncUsage(syncReq)

            if (res.isSuccessful && res.body() != null) {
                // Record last sync time locally
                val prefs = context.getSharedPreferences("resilify_sync_prefs", Context.MODE_PRIVATE)
                prefs.edit().putLong("last_sync_timestamp", System.currentTimeMillis()).apply()
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Sync failed: ${res.code()} ${res.message()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getAppLimits(): Result<List<AppLimitDto>> {
        return try {
            val api = RetrofitClient.getApiService(context)
            val res = api.getAppLimits()
            if (res.isSuccessful && res.body() != null) {
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Failed to load limits: ${res.code()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun setAppLimit(packageName: String, appName: String, limitMinutes: Int): Result<AppLimitDto> {
        return try {
            val api = RetrofitClient.getApiService(context)
            val req = AppLimitCreateRequest(packageName, appName, limitMinutes, true)
            val res = api.setAppLimit(req)
            if (res.isSuccessful && res.body() != null) {
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Failed to set limit: ${res.code()}"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun logAlertEvent(packageName: String, appName: String, alertType: String, durationMins: Int, limitMins: Int, date: String): Boolean {
        return try {
            val deviceId = authRepo.getOrCreateDeviceId()
            val api = RetrofitClient.getApiService(context)
            val req = UsageAlertEventRequest(
                packageName = packageName,
                appName = appName,
                alertType = alertType,
                durationMinutes = durationMins,
                dailyLimitMinutes = limitMins,
                date = date,
                deviceId = deviceId
            )
            val res = api.logAlertEvent(req)
            res.isSuccessful
        } catch (e: Exception) {
            false
        }
    }
}
