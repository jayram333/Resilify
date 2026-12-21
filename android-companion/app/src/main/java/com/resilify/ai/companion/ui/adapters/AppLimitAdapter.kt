package com.resilify.ai.companion.ui.adapters

import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.TextView
import androidx.recyclerview.widget.RecyclerView
import com.google.android.material.button.MaterialButton
import com.google.android.material.switchmaterial.SwitchMaterial
import com.resilify.ai.companion.R
import com.resilify.ai.companion.data.model.AppLimitDto

class AppLimitAdapter(
    private var limits: MutableList<AppLimitDto>,
    private val onToggleEnabled: (AppLimitDto, Boolean) -> Unit,
    private val onEditLimit: (AppLimitDto) -> Unit
) : RecyclerView.Adapter<AppLimitAdapter.ViewHolder>() {

    class ViewHolder(view: View) : RecyclerView.ViewHolder(view) {
        val tvAppName: TextView = view.findViewById(R.id.tvAppName)
        val tvPackageName: TextView = view.findViewById(R.id.tvPackageName)
        val tvLimitValue: TextView = view.findViewById(R.id.tvLimitValue)
        val switchEnabled: SwitchMaterial = view.findViewById(R.id.switchEnabled)
        val btnEditLimit: MaterialButton = view.findViewById(R.id.btnEditLimit)
    }

    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): ViewHolder {
        val view = LayoutInflater.from(parent.context)
            .inflate(R.layout.item_app_limit, parent, false)
        return ViewHolder(view)
    }

    override fun onBindViewHolder(holder: ViewHolder, position: Int) {
        val item = limits[position]
        holder.tvAppName.text = item.appName
        holder.tvPackageName.text = item.packageName

        val hours = item.dailyLimitMinutes / 60
        val mins = item.dailyLimitMinutes % 60
        holder.tvLimitValue.text = if (hours > 0) "${item.dailyLimitMinutes}m (${hours}h ${mins}m)" else "${item.dailyLimitMinutes} minutes"

        holder.switchEnabled.setOnCheckedChangeListener(null)
        holder.switchEnabled.isChecked = item.enabled

        holder.switchEnabled.setOnCheckedChangeListener { _, isChecked ->
            onToggleEnabled(item, isChecked)
        }

        holder.btnEditLimit.setOnClickListener {
            onEditLimit(item)
        }
    }

    override fun getItemCount(): Int = limits.size

    fun updateData(newLimits: List<AppLimitDto>) {
        limits.clear()
        limits.addAll(newLimits)
        notifyDataSetChanged()
    }
}
