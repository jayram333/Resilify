package com.resilify.mobile.ui.dashboard

import android.content.Intent
import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.resilify.mobile.R
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.data.repository.UsageRepository
import com.resilify.mobile.databinding.ActivityDashboardBinding
import com.resilify.mobile.notifications.FcmTokenManager
import com.resilify.mobile.tracking.AppLimitMonitor
import com.resilify.mobile.tracking.UsageStatsHelper
import com.resilify.mobile.ui.apps.AppUsageActivity
import com.resilify.mobile.ui.permission.PermissionActivity
import com.resilify.mobile.ui.settings.SettingsActivity
import com.resilify.mobile.ui.sync.SyncStatusActivity
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.*

class DashboardActivity : AppCompatActivity() {

    private lateinit var binding: ActivityDashboardBinding
    private lateinit var authRepo: AuthRepository
    private lateinit var usageRepo: UsageRepository
    private lateinit var usageHelper: UsageStatsHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityDashboardBinding.inflate(layoutInflater)
        setContentView(binding.root)

        authRepo = AuthRepository(this)
        usageRepo = UsageRepository(this)
        usageHelper = UsageStatsHelper(this)

        if (!authRepo.isLoggedIn()) {
            finish()
            return
        }

        setupUI()
        setupListeners()
    }

    override fun onResume() {
        super.onResume()
        if (!usageHelper.hasUsageAccessPermission()) {
            startActivity(Intent(this, PermissionActivity::class.java))
            finish()
            return
        }
        loadDashboardData()
        autoSyncOnOpen()
    }

    private fun autoSyncOnOpen() {
        lifecycleScope.launch {
            try {
                com.resilify.mobile.sync.UsageSyncWorker.schedulePeriodicSync(applicationContext)
                FcmTokenManager(this@DashboardActivity).syncCurrentToken()
                val lastSync = usageRepo.getLastSyncTimestamp()
                if (System.currentTimeMillis() - lastSync >= 30_000L) {
                    val res = usageRepo.syncUsageData()
                    AppLimitMonitor(this@DashboardActivity).evaluateLimitsAndSyncAlerts()
                    if (res.isSuccess) {
                        loadDashboardData()
                    }
                } else {
                    AppLimitMonitor(this@DashboardActivity).evaluateLimitsAndSyncAlerts()
                }
            } catch (ignored: Exception) {
                // Silent background sync on open
            }
        }
    }

    private fun setupUI() {
        binding.tvUserName.text = authRepo.getUserName() ?: "Student"
        binding.tvUserEmail.text = authRepo.getUserEmail() ?: ""
    }

    private fun setupListeners() {
        binding.btnSyncNow.setOnClickListener {
            triggerSync()
        }

        binding.btnViewApps.setOnClickListener {
            startActivity(Intent(this, AppUsageActivity::class.java))
        }

        binding.btnViewSyncStatus.setOnClickListener {
            startActivity(Intent(this, SyncStatusActivity::class.java))
        }

        binding.ivSettings.setOnClickListener {
            startActivity(Intent(this, SettingsActivity::class.java))
        }
    }

    private fun loadDashboardData() {
        val summary = usageHelper.getTodaySummary()
        val hours = summary.totalMinutes / 60
        val mins = summary.totalMinutes % 60
        binding.tvTotalDuration.text = "${hours}h ${String.format(Locale.US, "%02d", mins)}m"
        binding.tvAppsCount.text = "${summary.appsCount} active applications detected today"

        // Render Top 3 Apps Preview
        binding.layoutTopAppsPreview.removeAllViews()
        val inflater = LayoutInflater.from(this)
        for (app in summary.topApps.take(3)) {
            val itemView = inflater.inflate(R.layout.item_app_usage, binding.layoutTopAppsPreview, false)
            itemView.findViewById<TextView>(R.id.tvAppIconChar).text = app.appName.take(1).uppercase()
            itemView.findViewById<TextView>(R.id.tvAppName).text = app.appName
            itemView.findViewById<TextView>(R.id.tvPackageName).text = app.packageName
            val appH = app.durationMinutes / 60
            val appM = app.durationMinutes % 60
            itemView.findViewById<TextView>(R.id.tvDuration).text = when {
                app.durationMinutes <= 0 && app.durationSeconds > 0 -> "${app.durationSeconds}s"
                appH > 0 -> "${appH}h ${appM}m"
                else -> "${appM}m"
            }
            itemView.findViewById<com.google.android.material.progressindicator.LinearProgressIndicator>(R.id.progressUsage).progress = app.usagePercentage.toInt()
            binding.layoutTopAppsPreview.addView(itemView)
        }

        // Last sync time
        val lastSync = usageRepo.getLastSyncTimestamp()
        if (lastSync > 0) {
            val sdf = SimpleDateFormat("h:mm a, MMM d", Locale.getDefault())
            binding.tvLastSyncTime.text = "Last Synced: " + sdf.format(Date(lastSync))
        } else {
            binding.tvLastSyncTime.text = "Last Synced: Never (Tap Sync Now)"
        }
    }

    private fun triggerSync() {
        binding.pbSync.visibility = View.VISIBLE
        binding.btnSyncNow.isEnabled = false

        lifecycleScope.launch {
            val result = usageRepo.syncUsageData()
            val limitOutcome = AppLimitMonitor(this@DashboardActivity).evaluateLimitsAndSyncAlerts()
            binding.pbSync.visibility = View.GONE
            binding.btnSyncNow.isEnabled = true

            if (result.isSuccess) {
                val alertNotice = if (limitOutcome.triggeredAlertsCount > 0) {
                    " (${limitOutcome.triggeredAlertsCount} limit alert triggered)"
                } else {
                    ""
                }
                Toast.makeText(
                    this@DashboardActivity,
                    "Synchronized ${result.getOrNull()?.syncedCount ?: 0} app records to RESILIFY Cloud$alertNotice!",
                    Toast.LENGTH_SHORT
                ).show()
                loadDashboardData()
            } else {
                Toast.makeText(this@DashboardActivity, "Sync deferred offline: ${result.exceptionOrNull()?.message}", Toast.LENGTH_LONG).show()
            }
        }
    }
}
