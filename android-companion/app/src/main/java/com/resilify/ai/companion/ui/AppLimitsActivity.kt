package com.resilify.ai.companion.ui

import android.os.Bundle
import android.view.View
import android.widget.EditText
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import com.resilify.ai.companion.data.model.AppLimitDto
import com.resilify.ai.companion.data.repository.UsageRepository
import com.resilify.ai.companion.databinding.ActivityAppLimitsBinding
import com.resilify.ai.companion.ui.adapters.AppLimitAdapter
import kotlinx.coroutines.launch

class AppLimitsActivity : AppCompatActivity() {

    private lateinit var binding: ActivityAppLimitsBinding
    private lateinit var usageRepo: UsageRepository
    private lateinit var adapter: AppLimitAdapter

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityAppLimitsBinding.inflate(layoutInflater)
        setContentView(binding.root)

        usageRepo = UsageRepository(this)

        setSupportActionBar(binding.toolbar)
        supportActionBar?.setDisplayHomeAsUpEnabled(true)
        binding.toolbar.setNavigationOnClickListener { finish() }

        setupRecyclerView()
        loadLimits()
    }

    private fun setupRecyclerView() {
        adapter = AppLimitAdapter(
            limits = mutableListOf(),
            onToggleEnabled = { limit, isEnabled ->
                toggleLimit(limit, isEnabled)
            },
            onEditLimit = { limit ->
                showEditLimitDialog(limit)
            }
        )

        binding.rvAppLimits.layoutManager = LinearLayoutManager(this)
        binding.rvAppLimits.adapter = adapter
    }

    private fun loadLimits() {
        binding.progressBar.visibility = View.VISIBLE
        lifecycleScope.launch {
            val result = usageRepo.getAppLimits()
            binding.progressBar.visibility = View.GONE
            if (result.isSuccess) {
                val limits = result.getOrNull() ?: emptyList()
                adapter.updateData(limits)
            } else {
                Toast.makeText(this@AppLimitsActivity, "Failed to load limits: ${result.exceptionOrNull()?.message}", Toast.LENGTH_SHORT).show()
            }
        }
    }

    private fun toggleLimit(limit: AppLimitDto, isEnabled: Boolean) {
        lifecycleScope.launch {
            // Update limit via setAppLimit
            val res = usageRepo.setAppLimit(limit.packageName, limit.appName, limit.dailyLimitMinutes)
            if (res.isFailure) {
                Toast.makeText(this@AppLimitsActivity, "Failed to update limit status", Toast.LENGTH_SHORT).show()
                loadLimits() // revert UI
            }
        }
    }

    private fun showEditLimitDialog(limit: AppLimitDto) {
        val input = EditText(this)
        input.inputType = android.text.InputType.TYPE_CLASS_NUMBER
        input.setText(limit.dailyLimitMinutes.toString())
        input.setSelection(input.text.length)

        AlertDialog.Builder(this)
            .setTitle("Set Daily Limit: ${limit.appName}")
            .setMessage("Enter maximum allowed screen time in minutes:")
            .setView(input)
            .setPositiveButton("Save") { _, _ ->
                val newLimitStr = input.text.toString().trim()
                val newLimitMins = newLimitStr.toIntOrNull()
                if (newLimitMins != null && newLimitMins > 0) {
                    saveNewLimit(limit, newLimitMins)
                } else {
                    Toast.makeText(this, "Please enter a valid positive number of minutes.", Toast.LENGTH_SHORT).show()
                }
            }
            .setNegativeButton("Cancel", null)
            .show()
    }

    private fun saveNewLimit(limit: AppLimitDto, minutes: Int) {
        binding.progressBar.visibility = View.VISIBLE
        lifecycleScope.launch {
            val res = usageRepo.setAppLimit(limit.packageName, limit.appName, minutes)
            binding.progressBar.visibility = View.GONE
            if (res.isSuccess) {
                Toast.makeText(this@AppLimitsActivity, "${limit.appName} limit updated to $minutes mins.", Toast.LENGTH_SHORT).show()
                loadLimits()
            } else {
                Toast.makeText(this@AppLimitsActivity, "Failed to save limit: ${res.exceptionOrNull()?.message}", Toast.LENGTH_LONG).show()
            }
        }
    }
}
