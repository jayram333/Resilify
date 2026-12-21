package com.resilify.mobile.ui.settings

import android.content.Intent
import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.data.repository.UsageRepository
import com.resilify.mobile.databinding.ActivitySettingsBinding
import com.resilify.mobile.sync.UsageSyncWorker
import com.resilify.mobile.tracking.NotificationHelper
import com.resilify.mobile.ui.auth.AuthActivity
import kotlinx.coroutines.launch

class SettingsActivity : AppCompatActivity() {

    private lateinit var binding: ActivitySettingsBinding
    private lateinit var authRepo: AuthRepository
    private lateinit var usageRepo: UsageRepository
    private lateinit var notificationHelper: NotificationHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivitySettingsBinding.inflate(layoutInflater)
        setContentView(binding.root)

        authRepo = AuthRepository(this)
        usageRepo = UsageRepository(this)
        notificationHelper = NotificationHelper(this)

        setSupportActionBar(binding.toolbar)
        supportActionBar?.setDisplayHomeAsUpEnabled(true)
        binding.toolbar.setNavigationOnClickListener { finish() }

        binding.tvDeviceConfigUrl.text = "Configured Server URL: " + authRepo.getBaseUrl()

        binding.btnNotificationSettings.setOnClickListener {
            notificationHelper.openNotificationSettings()
        }

        binding.btnDisconnect.setOnClickListener {
            confirmDisconnect()
        }

        binding.btnDeleteData.setOnClickListener {
            confirmDataDeletion()
        }
    }

    override fun onResume() {
        super.onResume()
        val enabled = notificationHelper.hasNotificationPermission()
        binding.tvNotifPermissionStatus.text = if (enabled) {
            "Limit Notifications: Enabled (Shade & Lock Screen)"
        } else {
            "Limit Notifications: Disabled — Enable in Android Settings"
        }
    }

    private fun confirmDisconnect() {
        AlertDialog.Builder(this)
            .setTitle("Disconnect Device")
            .setMessage("Are you sure you want to disconnect this device from your RESILIFY account? Background synchronization will be stopped.")
            .setPositiveButton("Disconnect") { _, _ ->
                UsageSyncWorker.cancelPeriodicSync(this)
                lifecycleScope.launch {
                    authRepo.disconnectDevice()
                    Toast.makeText(this@SettingsActivity, "Device disconnected.", Toast.LENGTH_SHORT).show()
                    val intent = Intent(this@SettingsActivity, AuthActivity::class.java).apply {
                        flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
                    }
                    startActivity(intent)
                    finish()
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun confirmDataDeletion() {
        AlertDialog.Builder(this)
            .setTitle("Delete Mobile Usage Data")
            .setMessage("This will permanently delete all mobile screen-time records collected from this device on both this phone and the RESILIFY cloud. This cannot be undone.")
            .setPositiveButton("Delete All") { _, _ ->
                lifecycleScope.launch {
                    val res = usageRepo.deleteAllUsageData()
                    if (res.isSuccess) {
                        Toast.makeText(this@SettingsActivity, "Mobile usage data purged successfully.", Toast.LENGTH_SHORT).show()
                    } else {
                        Toast.makeText(this@SettingsActivity, "Deletion failed: ${res.exceptionOrNull()?.message}", Toast.LENGTH_SHORT).show()
                    }
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }
}
