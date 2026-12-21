package com.resilify.mobile.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "pending_alert_events")
data class PendingAlertEventEntity(
    @PrimaryKey(autoGenerate = true) val localId: Long = 0,
    val userId: String,
    val deviceId: String,
    val packageName: String,
    val appName: String,
    val alertType: String,
    val durationMinutes: Int,
    val dailyLimitMinutes: Int,
    val date: String,
    val alertTimestamp: String,
    val alertStatus: String = "triggered",
    val isSynced: Boolean = false,
    val createdAt: Long = System.currentTimeMillis()
)
