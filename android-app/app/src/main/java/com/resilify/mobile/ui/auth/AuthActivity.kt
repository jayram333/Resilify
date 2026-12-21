package com.resilify.mobile.ui.auth

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.google.android.material.tabs.TabLayout
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.databinding.ActivityAuthBinding
import com.resilify.mobile.sync.UsageSyncWorker
import com.resilify.mobile.ui.permission.PermissionActivity
import kotlinx.coroutines.launch

class AuthActivity : AppCompatActivity() {

    private lateinit var binding: ActivityAuthBinding
    private lateinit var authRepo: AuthRepository

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityAuthBinding.inflate(layoutInflater)
        setContentView(binding.root)

        authRepo = AuthRepository(this)
        binding.etServerUrl.setText(authRepo.getBaseUrl())

        setupTabs()
        setupListeners()
    }

    private fun setupTabs() {
        binding.tabLayout.addOnTabSelectedListener(object : TabLayout.OnTabSelectedListener {
            override fun onTabSelected(tab: TabLayout.Tab?) {
                if (tab?.position == 0) {
                    binding.layoutLogin.visibility = View.VISIBLE
                    binding.layoutPairing.visibility = View.GONE
                } else {
                    binding.layoutLogin.visibility = View.GONE
                    binding.layoutPairing.visibility = View.VISIBLE
                }
            }

            override fun onTabUnselected(tab: TabLayout.Tab?) {}
            override fun onTabReselected(tab: TabLayout.Tab?) {}
        })
    }

    private fun setupListeners() {
        binding.btnLogin.setOnClickListener {
            handleDirectLogin()
        }

        binding.btnPair.setOnClickListener {
            handlePairingCode()
        }
    }

    private fun applyServerUrl(): Boolean {
        val url = binding.etServerUrl.text?.toString()?.trim() ?: ""
        if (url.isBlank()) {
            binding.tilServerUrl.error = "Server URL is required"
            return false
        }
        binding.tilServerUrl.error = null
        authRepo.setBaseUrl(url)
        return true
    }

    private fun handleDirectLogin() {
        if (!applyServerUrl()) return

        val email = binding.etEmail.text?.toString()?.trim() ?: ""
        val password = binding.etPassword.text?.toString()?.trim() ?: ""

        if (email.isBlank() || password.isBlank()) {
            binding.tvError.text = "Please enter both email and password."
            binding.tvError.visibility = View.VISIBLE
            return
        }

        setLoading(true)
        lifecycleScope.launch {
            val result = authRepo.login(email, password)
            setLoading(false)

            if (result.isSuccess) {
                Toast.makeText(this@AuthActivity, "Authenticated successfully!", Toast.LENGTH_SHORT).show()
                UsageSyncWorker.schedulePeriodicSync(applicationContext)
                UsageSyncWorker.syncImmediately(applicationContext)
                proceedToNextScreen()
            } else {
                binding.tvError.text = result.exceptionOrNull()?.message ?: "Authentication failed."
                binding.tvError.visibility = View.VISIBLE
            }
        }
    }

    private fun handlePairingCode() {
        if (!applyServerUrl()) return

        val code = binding.etPairingCode.text?.toString()?.trim() ?: ""
        if (code.length != 6) {
            binding.tilPairingCode.error = "Enter a valid 6-digit code"
            return
        }
        binding.tilPairingCode.error = null

        setLoading(true)
        lifecycleScope.launch {
            val result = authRepo.pairWithCode(code)
            setLoading(false)

            if (result.isSuccess) {
                Toast.makeText(this@AuthActivity, "Device paired successfully!", Toast.LENGTH_SHORT).show()
                UsageSyncWorker.schedulePeriodicSync(applicationContext)
                UsageSyncWorker.syncImmediately(applicationContext)
                proceedToNextScreen()
            } else {
                binding.tvError.text = result.exceptionOrNull()?.message ?: "Pairing failed. Check code."
                binding.tvError.visibility = View.VISIBLE
            }
        }
    }

    private fun setLoading(loading: Boolean) {
        binding.progressBar.visibility = if (loading) View.VISIBLE else View.GONE
        binding.btnLogin.isEnabled = !loading
        binding.btnPair.isEnabled = !loading
        binding.tvError.visibility = View.GONE
    }

    private fun proceedToNextScreen() {
        startActivity(Intent(this, PermissionActivity::class.java))
        finish()
    }
}
