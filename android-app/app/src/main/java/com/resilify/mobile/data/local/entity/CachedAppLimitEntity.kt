package com.resilify.mobile.data.local.entity

import androidx.room.Entity

@Entity(
    tableName = "cached_app_limits",
    primaryKeys = ["userId", "packageName"]
)
data class CachedAppLimitEntity(
    val userId: String,
    val packageName: String,
    val id: String,
    val appName: String,
    val dailyLimitMinutes: Int,
    val enabled: Boolean,
    val updatedAt: Long = System.currentTimeMillis()
)
