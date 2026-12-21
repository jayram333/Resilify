package com.resilify.mobile

import android.app.Application
import android.util.Log
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.sync.UsageSyncWorker
import com.resilify.mobile.tracking.NotificationHelper

class ResilifyMobileApp : Application() {

    override fun onCreate() {
        super.onCreate()
        Log.i("ResilifyMobileApp", "Initializing RESILIFY Mobile Application...")

        NotificationHelper(this).createNotificationChannels()

        val authRepo = AuthRepository(this)
        if (authRepo.isLoggedIn()) {
            UsageSyncWorker.schedulePeriodicSync(this)
            UsageSyncWorker.syncImmediately(this)
        }
    }
}
