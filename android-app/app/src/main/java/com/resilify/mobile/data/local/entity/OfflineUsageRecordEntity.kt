package com.resilify.mobile.data.local.entity

import androidx.room.Entity
import androidx.room.PrimaryKey

@Entity(tableName = "offline_usage_records")
data class OfflineUsageRecordEntity(
    @PrimaryKey(autoGenerate = true) val localId: Long = 0,
    val packageName: String,
    val appName: String,
    val durationMinutes: Int,
    val durationSeconds: Long,
    val date: String,
    val sessions: Int,
    val lastUsedTimestamp: Long,
    val timezone: String,
    val deviceId: String,
    val isSynced: Boolean = false,
    val createdAt: Long = System.currentTimeMillis()
)
