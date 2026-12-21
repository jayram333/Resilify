package com.resilify.mobile.sync

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.util.Log
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.tracking.NotificationHelper

class BootReceiver : BroadcastReceiver() {

    override fun onReceive(context: Context, intent: Intent) {
        val action = intent.action ?: return
        if (action == Intent.ACTION_BOOT_COMPLETED || action == Intent.ACTION_MY_PACKAGE_REPLACED) {
            Log.i("ResilifyBootReceiver", "Device reboot/update detected; restoring WorkManager sync.")
            NotificationHelper(context).createNotificationChannels()
            val authRepo = AuthRepository(context)
            if (authRepo.isLoggedIn()) {
                UsageSyncWorker.schedulePeriodicSync(context)
                UsageSyncWorker.syncImmediately(context)
            }
        }
    }
}
