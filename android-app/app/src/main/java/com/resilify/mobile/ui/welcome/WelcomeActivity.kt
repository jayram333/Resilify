package com.resilify.mobile.ui.welcome

import android.content.Intent
import android.os.Bundle
import androidx.appcompat.app.AppCompatActivity
import com.resilify.mobile.data.repository.AuthRepository
import com.resilify.mobile.databinding.ActivityWelcomeBinding
import com.resilify.mobile.tracking.UsageStatsHelper
import com.resilify.mobile.ui.auth.AuthActivity
import com.resilify.mobile.ui.dashboard.DashboardActivity
import com.resilify.mobile.ui.permission.PermissionActivity

class WelcomeActivity : AppCompatActivity() {

    private lateinit var binding: ActivityWelcomeBinding
    private lateinit var authRepo: AuthRepository
    private lateinit var usageHelper: UsageStatsHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityWelcomeBinding.inflate(layoutInflater)
        setContentView(binding.root)

        authRepo = AuthRepository(this)
        usageHelper = UsageStatsHelper(this)

        // Check if already authenticated
        if (authRepo.isLoggedIn()) {
            if (usageHelper.hasUsageAccessPermission()) {
                startActivity(Intent(this, DashboardActivity::class.java))
            } else {
                startActivity(Intent(this, PermissionActivity::class.java))
            }
            finish()
            return
        }

        binding.btnGetStarted.setOnClickListener {
            startActivity(Intent(this, AuthActivity::class.java))
            finish()
        }
    }
}
