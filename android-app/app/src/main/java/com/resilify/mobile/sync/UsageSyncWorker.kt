package com.resilify.mobile.sync

import android.content.Context
import android.util.Log
import androidx.work.*
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.data.repository.UsageRepository
import com.resilify.mobile.tracking.AppLimitMonitor
import java.util.concurrent.TimeUnit

class UsageSyncWorker(
    appContext: Context,
    workerParams: WorkerParameters
) : CoroutineWorker(appContext, workerParams) {

    companion object {
        const val TAG = "ResilifySyncWorker"
        const val PERIODIC_WORK_NAME = "resilify_periodic_usage_sync"
        const val ONLINE_FLUSH_WORK_NAME = "resilify_online_flush_sync"
        const val IMMEDIATE_WORK_NAME = "resilify_immediate_sync"

        /**
         * Periodic WorkManager scheduling (minimum Android interval: 15 minutes).
         * Uses KEEP so repeated calls never reset or duplicate the periodic schedule.
         */
        fun schedulePeriodicSync(context: Context) {
            val periodicRequest = PeriodicWorkRequestBuilder<UsageSyncWorker>(15, TimeUnit.MINUTES)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 5, TimeUnit.MINUTES)
                .addTag(TAG)
                .build()

            WorkManager.getInstance(context).enqueueUniquePeriodicWork(
                PERIODIC_WORK_NAME,
                ExistingPeriodicWorkPolicy.KEEP,
                periodicRequest
            )
            Log.d(TAG, "Periodic usage & limit monitor ensured (15 min interval).")
        }

        fun scheduleOnlineFlush(context: Context) {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()

            val flushRequest = OneTimeWorkRequestBuilder<UsageSyncWorker>()
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 2, TimeUnit.MINUTES)
                .addTag(TAG)
                .build()

            WorkManager.getInstance(context).enqueueUniqueWork(
                ONLINE_FLUSH_WORK_NAME,
                ExistingWorkPolicy.KEEP,
                flushRequest
            )
        }

        fun syncImmediately(context: Context): Operation {
            val oneTimeRequest = OneTimeWorkRequestBuilder<UsageSyncWorker>()
                .addTag(TAG)
                .build()

            return WorkManager.getInstance(context).enqueueUniqueWork(
                IMMEDIATE_WORK_NAME,
                ExistingWorkPolicy.KEEP,
                oneTimeRequest
            )
        }

        fun cancelPeriodicSync(context: Context) {
            WorkManager.getInstance(context).cancelUniqueWork(PERIODIC_WORK_NAME)
            WorkManager.getInstance(context).cancelUniqueWork(ONLINE_FLUSH_WORK_NAME)
            WorkManager.getInstance(context).cancelUniqueWork(IMMEDIATE_WORK_NAME)
        }
    }

    override suspend fun doWork(): Result {
        val authRepo = AuthRepository(applicationContext)
        if (!authRepo.isLoggedIn()) {
            Log.d(TAG, "User not authenticated; skipping background monitor.")
            return Result.success()
        }

        val usageRepo = UsageRepository(applicationContext)
        val limitMonitor = AppLimitMonitor(applicationContext)

        return try {
            Log.d(TAG, "Running background usage sync, FCM token refresh, and screen-time limit evaluation...")

            com.resilify.mobile.notifications.FcmTokenManager(applicationContext).syncCurrentToken()

            // 1. Collect present calendar-day usage & attempt backend upload (cached in Room if offline)
            val syncResult = usageRepo.syncUsageData()
            val pendingUsageCount = usageRepo.getPendingOfflineCount()

            // 2. Evaluate configured limits using live or cached limits, fire native notifications, and queue/sync alerts
            val limitOutcome = limitMonitor.evaluateLimitsAndSyncAlerts()

            if (pendingUsageCount > 0 || limitOutcome.hasPendingSyncAlerts) {
                scheduleOnlineFlush(applicationContext)
            }

            if (syncResult.isFailure && runAttemptCount < 3) {
                Log.w(TAG, "Sync deferred (offline or server unreachable); scheduled online flush.")
            }
            Result.success()
        } catch (e: Exception) {
            Log.e(TAG, "Exception during UsageSyncWorker execution", e)
            if (runAttemptCount < 3) Result.retry() else Result.failure()
        }
    }
}
