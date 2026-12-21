package com.resilify.ai.companion.ui

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.resilify.ai.companion.data.repository.AuthRepository
import com.resilify.ai.companion.databinding.ActivityLoginBinding
import com.resilify.ai.companion.sync.UsageSyncWorker
import kotlinx.coroutines.launch

class LoginActivity : AppCompatActivity() {

    private lateinit var binding: ActivityLoginBinding
    private lateinit var authRepo: AuthRepository

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityLoginBinding.inflate(layoutInflater)
        setContentView(binding.root)

        authRepo = AuthRepository(this)

        // Check if already authenticated
        if (authRepo.isLoggedIn()) {
            startMainActivity()
            return
        }

        // Pre-fill configured base URL
        binding.etServerUrl.setText(authRepo.getBaseUrl())

        binding.btnLogin.setOnClickListener {
            attemptLogin()
        }
    }

    private fun attemptLogin() {
        val email = binding.etEmail.text?.toString()?.trim() ?: ""
        val password = binding.etPassword.text?.toString()?.trim() ?: ""
        val serverUrl = binding.etServerUrl.text?.toString()?.trim() ?: ""

        if (serverUrl.isBlank()) {
            binding.tilServerUrl.error = "API server URL is required"
            return
        }
        binding.tilServerUrl.error = null
        authRepo.setBaseUrl(serverUrl)

        if (email.isBlank()) {
            binding.tilEmail.error = "Email is required"
            return
        }
        binding.tilEmail.error = null

        if (password.isBlank()) {
            binding.tilPassword.error = "Password is required"
            return
        }
        binding.tilPassword.error = null

        binding.progressBar.visibility = View.VISIBLE
        binding.tvError.visibility = View.GONE
        binding.btnLogin.isEnabled = false

        lifecycleScope.launch {
            val result = authRepo.login(email, password)
            binding.progressBar.visibility = View.GONE
            binding.btnLogin.isEnabled = true

            if (result.isSuccess) {
                val user = result.getOrNull()?.user
                Toast.makeText(this@LoginActivity, "Welcome, ${user?.name ?: "Student"}!", Toast.LENGTH_SHORT).show()

                // Kick off background periodic tracking
                UsageSyncWorker.schedulePeriodicSync(applicationContext)

                startMainActivity()
            } else {
                val err = result.exceptionOrNull()?.message ?: "Authentication failed."
                binding.tvError.text = err
                binding.tvError.visibility = View.VISIBLE
            }
        }
    }

    private fun startMainActivity() {
        val intent = Intent(this, MainActivity::class.java)
        intent.flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
        startActivity(intent)
        finish()
    }
}
