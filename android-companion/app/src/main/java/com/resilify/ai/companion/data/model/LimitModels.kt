package com.resilify.ai.companion.data.model

import com.google.gson.annotations.SerializedName

data class AppLimitDto(
    @SerializedName("id") val id: String,
    @SerializedName("userId") val userId: String,
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("dailyLimitMinutes") val dailyLimitMinutes: Int,
    @SerializedName("enabled") val enabled: Boolean,
    @SerializedName("createdAt") val createdAt: String? = null,
    @SerializedName("updatedAt") val updatedAt: String? = null
)

data class AppLimitCreateRequest(
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("dailyLimitMinutes") val dailyLimitMinutes: Int,
    @SerializedName("enabled") val enabled: Boolean = true
)

data class UsageAlertEventRequest(
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("alertType") val alertType: String, // 'warning_80' or 'exceeded_100'
    @SerializedName("durationMinutes") val durationMinutes: Int,
    @SerializedName("dailyLimitMinutes") val dailyLimitMinutes: Int,
    @SerializedName("date") val date: String,
    @SerializedName("deviceId") val deviceId: String
)
