package com.resilify.ai.companion.data.model

import com.google.gson.annotations.SerializedName

data class AndroidUsageRecordDto(
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("durationMinutes") val durationMinutes: Int,
    @SerializedName("usageDurationSeconds") val usageDurationSeconds: Long = 0L,
    @SerializedName("date") val date: String,
    @SerializedName("sessions") val sessions: Int = 1,
    @SerializedName("lastUsedTimestamp") val lastUsedTimestamp: Long? = null,
    @SerializedName("timezone") val timezone: String? = null,
    @SerializedName("deviceId") val deviceId: String? = null
)

data class MobileSyncRequest(
    @SerializedName("deviceId") val deviceId: String,
    @SerializedName("deviceModel") val deviceModel: String,
    @SerializedName("syncTimestamp") val syncTimestamp: String,
    @SerializedName("timezone") val timezone: String? = null,
    @SerializedName("localDate") val localDate: String? = null,
    @SerializedName("records") val records: List<AndroidUsageRecordDto>
)

data class MobileSyncResponse(
    @SerializedName("success") val success: Boolean,
    @SerializedName("syncedCount") val syncedCount: Int,
    @SerializedName("message") val message: String
)

data class DeviceRegisterRequest(
    @SerializedName("deviceId") val deviceId: String,
    @SerializedName("deviceModel") val deviceModel: String,
    @SerializedName("osVersion") val osVersion: String,
    @SerializedName("appVersion") val appVersion: String
)

data class DeviceDto(
    @SerializedName("id") val id: String,
    @SerializedName("deviceId") val deviceId: String,
    @SerializedName("deviceModel") val deviceModel: String,
    @SerializedName("osVersion") val osVersion: String,
    @SerializedName("lastActive") val lastActive: String,
    @SerializedName("status") val status: String
)

data class TrackingStatusDto(
    @SerializedName("connectedDevicesCount") val connectedDevicesCount: Int,
    @SerializedName("devices") val devices: List<DeviceDto>,
    @SerializedName("lastSyncTime") val lastSyncTime: String?,
    @SerializedName("totalTrackedApps") val totalTrackedApps: Int,
    @SerializedName("todayTotalMinutes") val todayTotalMinutes: Int,
    @SerializedName("exceededLimitsCount") val exceededLimitsCount: Int
)
