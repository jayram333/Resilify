package com.resilify.mobile.data.repository

import android.content.Context
import android.os.Build
import com.resilify.mobile.data.api.RetrofitClient
import com.resilify.mobile.data.local.AppDatabase
import com.resilify.mobile.data.local.entity.OfflineUsageRecordEntity
import com.resilify.mobile.data.model.*
import com.resilify.mobile.tracking.UsageStatsHelper
import java.text.SimpleDateFormat
import java.util.*

data class SyncTelemetrySnapshot(
    val lastCollectionTimeMs: Long,
    val lastSuccessfulUploadTimeMs: Long,
    val lastFailedSyncTimeMs: Long,
    val lastSyncError: String?,
    val timezone: String
)

class UsageRepository(private val context: Context) {

    private val authRepo = AuthRepository(context)
    private val usageHelper = UsageStatsHelper(context)
    private val database = AppDatabase.getInstance(context)
    private val dao = database.usageRecordDao()
    private val syncPrefs = context.getSharedPreferences("resilify_mobile_sync_prefs", Context.MODE_PRIVATE)

    companion object {
        private const val KEY_LAST_COLLECTION = "last_collection_time"
        private const val KEY_LAST_UPLOAD = "last_successful_sync"
        private const val KEY_LAST_FAILED = "last_failed_sync_time"
        private const val KEY_LAST_ERROR = "last_sync_error"
        private const val KEY_LAST_HIST_DATE = "last_historical_sync_date"
    }

    suspend fun syncUsageData(includeHistoricalDays: Int = 30): Result<MobileSyncResponse> {
        val token = authRepo.getToken()
        if (token.isNullOrBlank()) {
            recordFailure("User not authenticated. Please sign in or pair device.")
            return Result.failure(Exception("User not authenticated. Please log in or pair device."))
        }

        if (!usageHelper.hasUsageAccessPermission()) {
            recordFailure("Usage Access permission not granted.")
            return Result.failure(Exception("Usage Access permission not granted."))
        }

        return try {
            val deviceId = authRepo.getOrCreateDeviceId()
            val deviceModel = Build.MODEL ?: "Android Device"
            val tz = TimeZone.getDefault().id
            val todayDate = usageHelper.getLocalDateString()

            val utcFormat = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US).apply {
                timeZone = TimeZone.getTimeZone("UTC")
            }
            val nowUtcIso = utcFormat.format(Date())

            // 1. Collect present calendar-day usage from local midnight + diagnostics
            val rawApps = usageHelper.getTodayAppUsage().toMutableList()
            val diag = usageHelper.getTodayDiagnostics()
            syncPrefs.edit().putLong(KEY_LAST_COLLECTION, System.currentTimeMillis()).apply()

            // 1b. Backfill up to 30 local calendar days once per calendar day per user when available on device
            val userId = authRepo.getUserId() ?: "default"
            val histKey = "${KEY_LAST_HIST_DATE}_$userId"
            val lastHistDate = syncPrefs.getString(histKey, null)
            val shouldSyncHistorical = includeHistoricalDays > 0 && lastHistDate != todayDate
            if (shouldSyncHistorical) {
                rawApps.addAll(usageHelper.getHistoricalAppUsage(includeHistoricalDays))
            }

            // 2. Replace pending unsynced cache per collected date before writing fresh snapshots
            val distinctDates = rawApps.map { it.date.ifBlank { todayDate } }.distinct().ifEmpty { listOf(todayDate) }
            for (d in distinctDates) {
                dao.clearPendingForDate(d, deviceId)
            }
            val entities = rawApps.map { app ->
                OfflineUsageRecordEntity(
                    packageName = app.packageName,
                    appName = app.appName,
                    durationMinutes = app.durationMinutes,
                    durationSeconds = app.durationSeconds,
                    date = app.date.ifBlank { todayDate },
                    sessions = app.sessions,
                    lastUsedTimestamp = app.lastUsedTimestamp,
                    timezone = app.timezone.ifBlank { tz },
                    deviceId = deviceId,
                    isSynced = false
                )
            }
            if (entities.isNotEmpty()) {
                dao.insertRecords(entities)
            }

            // 3. Prepare payload with pending offline records + present/historical snapshots
            val pendingEntities = dao.getPendingRecords()
            val dtoList = pendingEntities.map { entity ->
                AndroidUsageRecordDto(
                    packageName = entity.packageName,
                    appName = entity.appName,
                    durationMinutes = entity.durationMinutes,
                    usageDurationSeconds = entity.durationSeconds,
                    date = entity.date,
                    sessions = entity.sessions,
                    lastUsedTimestamp = entity.lastUsedTimestamp,
                    timezone = entity.timezone,
                    deviceId = entity.deviceId
                )
            }

            val diagDto = MobileSyncDiagnosticsDto(
                eventsTotalSeconds = diag.eventsTotalSeconds,
                usageStatsAggregateSeconds = diag.usageStatsAggregateSeconds,
                includedAppSeconds = diag.includedAppSeconds,
                excludedSystemSeconds = diag.excludedSystemSeconds,
                shortSessionSeconds = diag.shortSessionSeconds,
                excludedPackagesCount = diag.excludedPackages.size,
                collectionTimestamp = nowUtcIso
            )

            val syncReq = MobileSyncRequest(
                deviceId = deviceId,
                deviceModel = deviceModel,
                syncTimestamp = nowUtcIso,
                timezone = tz,
                localDate = todayDate,
                diagnostics = diagDto,
                records = dtoList
            )

            // 4. Send to FastAPI backend and mark synced ONLY after confirmed persistence
            val api = RetrofitClient.getApiService(context)
            val response = api.syncUsage(syncReq)
            val body = response.body()

            if (response.isSuccessful && body != null && body.success) {
                val syncedIds = pendingEntities.map { it.localId }
                if (syncedIds.isNotEmpty()) {
                    dao.markAsSynced(syncedIds)
                    dao.deleteSyncedRecords()
                }

                syncPrefs.edit()
                    .putLong(KEY_LAST_UPLOAD, System.currentTimeMillis())
                    .remove(KEY_LAST_ERROR)
                    .apply {
                        if (shouldSyncHistorical) {
                            putString(histKey, todayDate)
                        }
                    }
                    .apply()

                Result.success(body)
            } else {
                val err = response.errorBody()?.string() ?: "Sync HTTP error: ${response.code()}"
                recordFailure(err)
                Result.failure(Exception(err))
            }
        } catch (e: Exception) {
            recordFailure(e.message ?: "Network error while syncing")
            Result.failure(e)
        }
    }

    private fun recordFailure(message: String) {
        syncPrefs.edit()
            .putLong(KEY_LAST_FAILED, System.currentTimeMillis())
            .putString(KEY_LAST_ERROR, message.take(240))
            .apply()
    }

    suspend fun getPendingOfflineCount(): Int {
        return dao.getPendingCount()
    }

    suspend fun deleteAllUsageData(): Result<Boolean> {
        return try {
            dao.deleteAll()
            val api = RetrofitClient.getApiService(context)
            val res = api.deleteMobileData()
            Result.success(res.isSuccessful)
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    fun getLastSyncTimestamp(): Long {
        return syncPrefs.getLong(KEY_LAST_UPLOAD, 0L)
    }

    fun getSyncTelemetry(): SyncTelemetrySnapshot {
        return SyncTelemetrySnapshot(
            lastCollectionTimeMs = syncPrefs.getLong(KEY_LAST_COLLECTION, 0L),
            lastSuccessfulUploadTimeMs = syncPrefs.getLong(KEY_LAST_UPLOAD, 0L),
            lastFailedSyncTimeMs = syncPrefs.getLong(KEY_LAST_FAILED, 0L),
            lastSyncError = syncPrefs.getString(KEY_LAST_ERROR, null),
            timezone = TimeZone.getDefault().id
        )
    }
}
