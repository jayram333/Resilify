package com.resilify.ai.companion.ui

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import com.resilify.ai.companion.R
import com.resilify.ai.companion.data.repository.AuthRepository
import com.resilify.ai.companion.data.repository.UsageRepository
import com.resilify.ai.companion.databinding.ActivityMainBinding
import com.resilify.ai.companion.sync.UsageSyncWorker
import com.resilify.ai.companion.tracking.UsageStatsHelper
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding
    private lateinit var authRepo: AuthRepository
    private lateinit var usageRepo: UsageRepository
    private lateinit var usageStatsHelper: UsageStatsHelper

    private val notifPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { isGranted ->
        if (isGranted) {
            Toast.makeText(this, "Notification permission enabled.", Toast.LENGTH_SHORT).show()
        } else {
            Toast.makeText(this, "Limit notifications require notification permission.", Toast.LENGTH_LONG).show()
        }
        updatePermissionStatuses()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)

        authRepo = AuthRepository(this)
        usageRepo = UsageRepository(this)
        usageStatsHelper = UsageStatsHelper(this)

        if (!authRepo.isLoggedIn()) {
            redirectToLogin()
            return
        }

        setupUserData()
        setupListeners()
    }

    override fun onResume() {
        super.onResume()
        updatePermissionStatuses()
        loadLocalStats()
    }

    private fun setupUserData() {
        binding.tvUserName.text = authRepo.getUserName() ?: "Student"
        binding.tvUserEmail.text = authRepo.getUserEmail() ?: ""
        binding.tvDeviceId.text = "Device ID: " + authRepo.getOrCreateDeviceId()
    }

    private fun setupListeners() {
        binding.btnLogout.setOnClickListener {
            authRepo.clearSession()
            UsageSyncWorker.cancelPeriodicSync(this)
            redirectToLogin()
        }

        binding.btnGrantUsage.setOnClickListener {
            usageStatsHelper.openUsageAccessSettings()
        }

        binding.btnGrantNotif.setOnClickListener {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                notifPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else {
                Toast.makeText(this, "Notifications enabled by default on your Android version.", Toast.LENGTH_SHORT).show()
            }
        }

        binding.btnSyncNow.setOnClickListener {
            triggerManualSync()
        }

        binding.btnConfigureLimits.setOnClickListener {
            val intent = Intent(this, AppLimitsActivity::class.java)
            startActivity(intent)
        }
    }

    private fun updatePermissionStatuses() {
        // 1. Usage Access Permission
        val hasUsage = usageStatsHelper.hasUsageAccessPermission()
        if (hasUsage) {
            binding.btnGrantUsage.text = "Active"
            binding.btnGrantUsage.isEnabled = false
            binding.btnGrantUsage.setBackgroundColor(ContextCompat.getColor(this, R.color.success))
            binding.tvStatusTitle.text = "Background Tracking Active"
            binding.viewStatusDot.backgroundTintList = ContextCompat.getColorStateList(this, R.color.success)
        } else {
            binding.btnGrantUsage.text = "Grant"
            binding.btnGrantUsage.isEnabled = true
            binding.btnGrantUsage.setBackgroundColor(ContextCompat.getColor(this, R.color.warning))
            binding.tvStatusTitle.text = "Usage Permission Required"
            binding.viewStatusDot.backgroundTintList = ContextCompat.getColorStateList(this, R.color.danger)
        }

        // 2. Notification Permission
        val hasNotif = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED
        } else {
            true
        }

        if (hasNotif) {
            binding.btnGrantNotif.text = "Active"
            binding.btnGrantNotif.isEnabled = false
            binding.btnGrantNotif.setBackgroundColor(ContextCompat.getColor(this, R.color.success))
        } else {
            binding.btnGrantNotif.text = "Enable"
            binding.btnGrantNotif.isEnabled = true
            binding.btnGrantNotif.setBackgroundColor(ContextCompat.getColor(this, R.color.warning))
        }
    }

    private fun loadLocalStats() {
        if (!usageStatsHelper.hasUsageAccessPermission()) {
            binding.tvTotalScreenTime.text = "--"
            binding.tvAppsTrackedCount.text = "Grant Usage Access to calculate statistics"
            return
        }

        lifecycleScope.launch {
            try {
                val todayApps = usageStatsHelper.getTodayAppUsage()
                val totalMins = todayApps.sumOf { it.durationMinutes }
                val hours = totalMins / 60
                val mins = totalMins % 60
                binding.tvTotalScreenTime.text = "${hours}h ${String.format(Locale.US, "%02d", mins)}m"
                binding.tvAppsTrackedCount.text = "${todayApps.size} apps detected with screen activity today"

                val prefs = getSharedPreferences("resilify_sync_prefs", MODE_PRIVATE)
                val lastSync = prefs.getLong("last_sync_timestamp", 0)
                if (lastSync > 0) {
                    val sdf = SimpleDateFormat("h:mm a, MMM d", Locale.getDefault())
                    binding.tvLastSync.text = "Last Synced: " + sdf.format(Date(lastSync))
                } else {
                    binding.tvLastSync.text = "Last Synced: Never (Click Synchronize Now)"
                }
            } catch (e: Exception) {
                binding.tvTotalScreenTime.text = "0h 00m"
            }
        }
    }

    private fun triggerManualSync() {
        if (!usageStatsHelper.hasUsageAccessPermission()) {
            Toast.makeText(this, "Please grant Usage Access permission first.", Toast.LENGTH_LONG).show()
            usageStatsHelper.openUsageAccessSettings()
            return
        }

        binding.pbSync.visibility = View.VISIBLE
        binding.btnSyncNow.isEnabled = false

        lifecycleScope.launch {
            val res = usageRepo.syncCurrentUsage()
            binding.pbSync.visibility = View.GONE
            binding.btnSyncNow.isEnabled = true

            if (res.isSuccess) {
                Toast.makeText(this@MainActivity, "Synchronized ${res.getOrNull()?.syncedRecordsCount ?: 0} app records to Resilify Cloud!", Toast.LENGTH_SHORT).show()
                loadLocalStats()
            } else {
                Toast.makeText(this@MainActivity, "Sync failed: ${res.exceptionOrNull()?.message}", Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun redirectToLogin() {
        val intent = Intent(this, LoginActivity::class.java)
        intent.flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
        startActivity(intent)
        finish()
    }
}
