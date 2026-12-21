package com.resilify.mobile.ui.sync

import android.os.Bundle
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.data.repository.UsageRepository
import com.resilify.mobile.databinding.ActivitySyncStatusBinding
import com.resilify.mobile.tracking.UsageStatsHelper
import kotlinx.coroutines.launch
import java.text.SimpleDateFormat
import java.util.*

class SyncStatusActivity : AppCompatActivity() {

    private lateinit var binding: ActivitySyncStatusBinding
    private lateinit var authRepo: AuthRepository
    private lateinit var usageRepo: UsageRepository
    private lateinit var usageHelper: UsageStatsHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivitySyncStatusBinding.inflate(layoutInflater)
        setContentView(binding.root)

        authRepo = AuthRepository(this)
        usageRepo = UsageRepository(this)
        usageHelper = UsageStatsHelper(this)

        setSupportActionBar(binding.toolbar)
        supportActionBar?.setDisplayHomeAsUpEnabled(true)
        binding.toolbar.setNavigationOnClickListener { finish() }

        loadSyncInfo()

        binding.btnForceSync.setOnClickListener {
            forceSync()
        }
    }

    private fun fmtSec(sec: Long): String {
        val m = sec / 60
        val s = sec % 60
        val h = m / 60
        val remM = m % 60
        return if (h > 0) "${h}h ${remM}m ${s}s" else "${remM}m ${s}s"
    }

    private fun fmtTs(ts: Long): String {
        if (ts <= 0L) return "Never"
        return SimpleDateFormat("MMM d, h:mm:ss a", Locale.getDefault()).format(Date(ts))
    }

    private fun loadSyncInfo() {
        binding.tvDevicePairingId.text = "Device Pairing ID: " + authRepo.getOrCreateDeviceId()
        val telemetry = usageRepo.getSyncTelemetry()

        lifecycleScope.launch {
            val pendingCount = usageRepo.getPendingOfflineCount()
            binding.tvPendingCount.text = "Pending Offline Records in Room: $pendingCount"

            val errLine = telemetry.lastSyncError?.let { "\nLast Error: $it" } ?: ""
            binding.tvTelemetryDetails.text = buildString {
                append("Last Collection: ${fmtTs(telemetry.lastCollectionTimeMs)}\n")
                append("Last Successful Upload: ${fmtTs(telemetry.lastSuccessfulUploadTimeMs)}\n")
                append("Last Failed Sync: ${fmtTs(telemetry.lastFailedSyncTimeMs)}\n")
                append("Timezone: ${telemetry.timezone}")
                append(errLine)
            }

            val diag = usageHelper.getTodayDiagnostics()
            val diffText = diag.perAppComparison.take(8).joinToString("\n") {
                "  • ${it.appName}: Events ${fmtSec(it.eventsSeconds)} vs Stats ${fmtSec(it.usageStatsSeconds)} (diff ${it.diffSeconds}s)"
            }
            val excludedText = if (diag.excludedPackages.isEmpty()) {
                "None"
            } else {
                diag.excludedPackages.joinToString(", ")
            }
            binding.tvScreenTimeDiagnostics.text = buildString {
                append("Local Date: ${diag.date} (${diag.timezone})\n")
                append("Included App Usage (Events): ${fmtSec(diag.includedAppSeconds)}\n")
                append("UsageEvents Raw Total (incl. System): ${fmtSec(diag.eventsTotalSeconds)}\n")
                append("UsageStatsManager Daily Aggregate: ${fmtSec(diag.usageStatsAggregateSeconds)}\n")
                append("Excluded System/Launcher/RESILIFY: ${fmtSec(diag.excludedSystemSeconds)}\n")
                append("Short Sessions (<30s, included): ${fmtSec(diag.shortSessionSeconds)}\n")
                append("Excluded Packages: $excludedText\n")
                append("Top Per-App Comparison (Events vs UsageStats):\n")
                append(diffText.ifBlank { "  No apps recorded yet today." })
            }
        }
    }

    private fun forceSync() {
        binding.btnForceSync.isEnabled = false
        lifecycleScope.launch {
            val res = usageRepo.syncUsageData()
            binding.btnForceSync.isEnabled = true
            if (res.isSuccess) {
                Toast.makeText(this@SyncStatusActivity, "Synchronized ${res.getOrNull()?.syncedCount} records!", Toast.LENGTH_SHORT).show()
                loadSyncInfo()
            } else {
                Toast.makeText(this@SyncStatusActivity, "Sync failed: ${res.exceptionOrNull()?.message}", Toast.LENGTH_LONG).show()
                loadSyncInfo()
            }
        }
    }
}
