package com.resilify.mobile.ui.permission

import android.Manifest
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import com.resilify.mobile.R
import com.resilify.mobile.databinding.ActivityPermissionBinding
import com.resilify.mobile.notifications.FcmTokenManager
import com.resilify.mobile.sync.UsageSyncWorker
import com.resilify.mobile.tracking.NotificationHelper
import com.resilify.mobile.tracking.UsageStatsHelper
import com.resilify.mobile.ui.dashboard.DashboardActivity
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch

class PermissionActivity : AppCompatActivity() {

    private lateinit var binding: ActivityPermissionBinding
    private lateinit var usageHelper: UsageStatsHelper
    private lateinit var notificationHelper: NotificationHelper
    private var notificationDeniedOnce = false

    private val requestNotificationLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        if (isGranted) {
            Toast.makeText(this, "Screen-time limit notifications enabled.", Toast.LENGTH_SHORT).show()
        } else {
            notificationDeniedOnce = true
            Toast.makeText(
                this,
                "Notifications denied. You can enable them anytime in Android App Settings.",
                Toast.LENGTH_LONG
            ).show()
        }
        checkPermissionState()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityPermissionBinding.inflate(layoutInflater)
        setContentView(binding.root)

        usageHelper = UsageStatsHelper(this)
        notificationHelper = NotificationHelper(this)

        binding.btnGrant.setOnClickListener {
            usageHelper.openUsageAccessSettings()
        }

        binding.btnAllowNotifications.setOnClickListener {
            handleNotificationPermissionClick()
        }

        binding.btnContinue.setOnClickListener {
            UsageSyncWorker.schedulePeriodicSync(applicationContext)
            UsageSyncWorker.syncImmediately(applicationContext)
            lifecycleScope.launch {
                FcmTokenManager(applicationContext).syncCurrentToken()
            }
            startActivity(Intent(this, DashboardActivity::class.java))
            finish()
        }
    }

    override fun onResume() {
        super.onResume()
        checkPermissionState()
    }

    private fun handleNotificationPermissionClick() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            if (!notificationDeniedOnce && !notificationHelper.hasNotificationPermission()) {
                requestNotificationLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else {
                notificationHelper.openNotificationSettings()
            }
        } else {
            notificationHelper.openNotificationSettings()
        }
    }

    private fun checkPermissionState() {
        val hasUsagePermission = usageHelper.hasUsageAccessPermission()
        if (hasUsagePermission) {
            binding.ivPermissionIcon.setImageResource(R.drawable.ic_check)
            binding.ivPermissionIcon.setColorFilter(ContextCompat.getColor(this, R.color.success))
            binding.tvPermissionTitle.text = getString(R.string.permission_status_granted)
            binding.btnGrant.visibility = View.GONE
            binding.btnContinue.visibility = View.VISIBLE
        } else {
            binding.ivPermissionIcon.setImageResource(R.drawable.ic_warning)
            binding.ivPermissionIcon.setColorFilter(ContextCompat.getColor(this, R.color.warning))
            binding.tvPermissionTitle.text = getString(R.string.permission_title)
            binding.btnGrant.visibility = View.VISIBLE
            binding.btnContinue.visibility = View.GONE
        }

        val hasNotif = notificationHelper.hasNotificationPermission()
        if (hasNotif) {
            binding.tvNotifTitle.text = "Screen-Time Notifications: Enabled"
            binding.tvNotifStatusDesc.text = "You will receive native limit alerts in your notification shade and lock screen."
            binding.btnAllowNotifications.visibility = View.GONE
        } else {
            binding.tvNotifTitle.text = getString(R.string.notif_permission_title)
            if (notificationDeniedOnce) {
                binding.tvNotifStatusDesc.text =
                    "Notifications are currently disabled. To receive limit alerts, open Android Settings > Apps > RESILIFY Mobile > Notifications and turn on Allow notifications."
                binding.btnAllowNotifications.text = getString(R.string.btn_open_notif_settings)
            } else {
                binding.tvNotifStatusDesc.text = getString(R.string.notif_permission_desc)
                binding.btnAllowNotifications.text = getString(R.string.btn_allow_notifications)
            }
            binding.btnAllowNotifications.visibility = View.VISIBLE
        }
    }
}
