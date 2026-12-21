package com.resilify.ai.companion

import android.app.Application
import android.util.Log
import com.resilify.ai.companion.data.repository.AuthRepository
import com.resilify.ai.companion.sync.UsageSyncWorker
import com.resilify.ai.companion.tracking.NotificationHelper

class ResilifyApp : Application() {

    override fun onCreate() {
        super.onCreate()
        Log.i("ResilifyApp", "Initializing Resilify AI Companion Application...")

        // 1. Initialize Android Notification Channels
        val notificationHelper = NotificationHelper(this)
        notificationHelper.createNotificationChannels()

        // 2. Schedule WorkManager Periodic Sync if user is already logged in
        val authRepo = AuthRepository(this)
        if (authRepo.isLoggedIn()) {
            UsageSyncWorker.schedulePeriodicSync(this)
        }
    }
}
