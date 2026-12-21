package com.resilify.ai.companion.sync

import android.content.Context
import android.util.Log
import androidx.work.*
import com.resilify.ai.companion.data.repository.AuthRepository
import com.resilify.ai.companion.data.repository.UsageRepository
import com.resilify.ai.companion.tracking.AppLimitMonitor
import java.util.concurrent.TimeUnit

class UsageSyncWorker(
    appContext: Context,
    workerParams: WorkerParameters
) : CoroutineWorker(appContext, workerParams) {

    companion object {
        const val TAG = "ResilifyUsageSync"
        const val PERIODIC_WORK_NAME = "resilify_periodic_usage_sync"

        /**
         * Schedules periodic background synchronization every 15 minutes (minimum WorkManager interval).
         * Runs only when device has active network connectivity.
         */
        fun schedulePeriodicSync(context: Context) {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()

            val periodicRequest = PeriodicWorkRequestBuilder<UsageSyncWorker>(15, TimeUnit.MINUTES)
                .setConstraints(constraints)
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 5, TimeUnit.MINUTES)
                .addTag(TAG)
                .build()

            WorkManager.getInstance(context).enqueueUniquePeriodicWork(
                PERIODIC_WORK_NAME,
                ExistingPeriodicWorkPolicy.UPDATE,
                periodicRequest
            )
            Log.d(TAG, "Periodic usage sync enqueued (15 min interval).")
        }

        /**
         * Triggers an immediate one-time sync request.
         */
        fun syncImmediately(context: Context): Operation {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()

            val oneTimeRequest = OneTimeWorkRequestBuilder<UsageSyncWorker>()
                .setConstraints(constraints)
                .addTag(TAG)
                .build()

            return WorkManager.getInstance(context).enqueue(oneTimeRequest)
        }

        fun cancelPeriodicSync(context: Context) {
            WorkManager.getInstance(context).cancelUniqueWork(PERIODIC_WORK_NAME)
        }
    }

    override suspend fun doWork(): Result {
        val authRepo = AuthRepository(applicationContext)
        if (!authRepo.isLoggedIn()) {
            Log.d(TAG, "User not logged in; skipping background sync.")
            return Result.success()
        }

        val usageRepo = UsageRepository(applicationContext)
        val monitor = AppLimitMonitor(applicationContext)

        return try {
            Log.d(TAG, "Starting automatic usage sync worker execution...")

            // 1. Sync current usage data to FastAPI backend
            val syncResult = usageRepo.syncCurrentUsage()
            if (syncResult.isFailure) {
                Log.w(TAG, "Usage sync failed: ${syncResult.exceptionOrNull()?.message}")
            } else {
                Log.d(TAG, "Usage sync completed successfully: ${syncResult.getOrNull()?.message}")
            }

            // 2. Fetch configured limits from server and evaluate notifications
            val limitsResult = usageRepo.getAppLimits()
            if (limitsResult.isSuccess) {
                val limits = limitsResult.getOrNull() ?: emptyList()
                monitor.evaluateLimitsAndNotify(limits)
                Log.d(TAG, "Evaluated ${limits.size} app limits.")
            }

            Result.success()
        } catch (e: Exception) {
            Log.e(TAG, "Error during UsageSyncWorker execution", e)
            if (runAttemptCount < 3) {
                Result.retry()
            } else {
                Result.failure()
            }
        }
    }
}
