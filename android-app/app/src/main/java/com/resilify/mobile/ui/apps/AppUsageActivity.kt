package com.resilify.mobile.ui.apps

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.recyclerview.widget.LinearLayoutManager
import androidx.recyclerview.widget.RecyclerView
import com.google.android.material.progressindicator.LinearProgressIndicator
import com.resilify.mobile.R
import com.resilify.mobile.data.model.AppUsageItem
import com.resilify.mobile.databinding.ActivityAppUsageBinding
import com.resilify.mobile.tracking.UsageStatsHelper

class AppUsageActivity : AppCompatActivity() {

    private lateinit var binding: ActivityAppUsageBinding
    private lateinit var usageHelper: UsageStatsHelper

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityAppUsageBinding.inflate(layoutInflater)
        setContentView(binding.root)

        usageHelper = UsageStatsHelper(this)

        setSupportActionBar(binding.toolbar)
        supportActionBar?.setDisplayHomeAsUpEnabled(true)
        binding.toolbar.setNavigationOnClickListener { finish() }

        loadUsageList()
    }

    private fun loadUsageList() {
        val apps = usageHelper.getTodayAppUsage()
        if (apps.isEmpty()) {
            binding.tvEmptyState.visibility = View.VISIBLE
            binding.rvApps.visibility = View.GONE
        } else {
            binding.tvEmptyState.visibility = View.GONE
            binding.rvApps.visibility = View.VISIBLE
            binding.rvApps.layoutManager = LinearLayoutManager(this)
            binding.rvApps.adapter = AppUsageAdapter(apps)
        }
    }
}

class AppUsageAdapter(private val items: List<AppUsageItem>) :
    RecyclerView.Adapter<AppUsageAdapter.ViewHolder>() {

    class ViewHolder(view: View) : RecyclerView.ViewHolder(view) {
        val tvChar: TextView = view.findViewById(R.id.tvAppIconChar)
        val tvName: TextView = view.findViewById(R.id.tvAppName)
        val tvPackage: TextView = view.findViewById(R.id.tvPackageName)
        val tvDuration: TextView = view.findViewById(R.id.tvDuration)
        val progress: LinearProgressIndicator = view.findViewById(R.id.progressUsage)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val view = LayoutInflater.from(parent.context).inflate(R.layout.item_app_usage, parent, false)
        return ViewHolder(view)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        val item = items[position]
        holder.tvChar.text = item.appName.take(1).uppercase()
        holder.tvName.text = item.appName
        holder.tvPackage.text = item.packageName
        val h = item.durationMinutes / 60
        val m = item.durationMinutes % 60
        holder.tvDuration.text = when {
            item.durationMinutes <= 0 && item.durationSeconds > 0 -> "${item.durationSeconds}s"
            h > 0 -> "${h}h ${m}m"
            else -> "${m}m"
        }
        holder.progress.progress = item.usagePercentage.toInt()
    }

    override fun getItemCount(): Int = items.size
}
