package com.resilify.mobile.data.model

import com.google.gson.annotations.SerializedName

data class AndroidUsageRecordDto(
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("durationMinutes") val durationMinutes: Int,
    @SerializedName("usageDurationSeconds") val usageDurationSeconds: Long,
    @SerializedName("date") val date: String,
    @SerializedName("sessions") val sessions: Int = 1,
    @SerializedName("lastUsedTimestamp") val lastUsedTimestamp: Long? = null,
    @SerializedName("timezone") val timezone: String? = null,
    @SerializedName("deviceId") val deviceId: String? = null
)

data class MobileSyncDiagnosticsDto(
    @SerializedName("eventsTotalSeconds") val eventsTotalSeconds: Long = 0,
    @SerializedName("usageStatsAggregateSeconds") val usageStatsAggregateSeconds: Long = 0,
    @SerializedName("includedAppSeconds") val includedAppSeconds: Long = 0,
    @SerializedName("excludedSystemSeconds") val excludedSystemSeconds: Long = 0,
    @SerializedName("shortSessionSeconds") val shortSessionSeconds: Long = 0,
    @SerializedName("excludedPackagesCount") val excludedPackagesCount: Int = 0,
    @SerializedName("collectionTimestamp") val collectionTimestamp: String? = null
)

data class MobileSyncRequest(
    @SerializedName("deviceId") val deviceId: String,
    @SerializedName("deviceModel") val deviceModel: String,
    @SerializedName("syncTimestamp") val syncTimestamp: String,
    @SerializedName("timezone") val timezone: String? = null,
    @SerializedName("localDate") val localDate: String? = null,
    @SerializedName("diagnostics") val diagnostics: MobileSyncDiagnosticsDto? = null,
    @SerializedName("records") val records: List<AndroidUsageRecordDto>
)

data class MobileSyncResponse(
    @SerializedName("success") val success: Boolean,
    @SerializedName("syncedCount") val syncedCount: Int,
    @SerializedName("message") val message: String
)

data class AppLimitDto(
    @SerializedName("id") val id: String,
    @SerializedName("userId") val userId: String,
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("dailyLimitMinutes") val dailyLimitMinutes: Int,
    @SerializedName("enabled") val enabled: Boolean = true,
    @SerializedName("updatedAt") val updatedAt: String? = null
)

data class UsageAlertEventRequest(
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("alertType") val alertType: String = "exceeded_100",
    @SerializedName("durationMinutes") val durationMinutes: Int,
    @SerializedName("dailyLimitMinutes") val dailyLimitMinutes: Int,
    @SerializedName("date") val date: String,
    @SerializedName("deviceId") val deviceId: String,
    @SerializedName("alertTimestamp") val alertTimestamp: String,
    @SerializedName("alertStatus") val alertStatus: String = "triggered"
)

data class UsageAlertEventResponse(
    @SerializedName("id") val id: String,
    @SerializedName("userId") val userId: String,
    @SerializedName("deviceId") val deviceId: String,
    @SerializedName("packageName") val packageName: String,
    @SerializedName("appName") val appName: String,
    @SerializedName("alertType") val alertType: String,
    @SerializedName("durationMinutes") val durationMinutes: Int,
    @SerializedName("dailyLimitMinutes") val dailyLimitMinutes: Int,
    @SerializedName("date") val date: String,
    @SerializedName("alertTimestamp") val alertTimestamp: String,
    @SerializedName("alertStatus") val alertStatus: String
)

data class AppUsageItem(
    val packageName: String,
    val appName: String,
    val durationSeconds: Long,
    val durationMinutes: Int,
    val sessions: Int,
    val lastUsedTimestamp: Long,
    val date: String = "",
    val timezone: String = "",
    val usagePercentage: Float = 0f
)

data class DailyUsageSummary(
    val date: String,
    val totalSeconds: Long,
    val totalMinutes: Int,
    val appsCount: Int,
    val topApps: List<AppUsageItem>
)

data class FcmTokenRegisterRequest(
    @SerializedName("deviceId") val deviceId: String,
    @SerializedName("fcmToken") val fcmToken: String,
    @SerializedName("platform") val platform: String = "android"
)

data class FcmTokenUnregisterRequest(
    @SerializedName("deviceId") val deviceId: String? = null,
    @SerializedName("fcmToken") val fcmToken: String? = null
)

data class FcmTokenResponse(
    @SerializedName("success") val success: Boolean,
    @SerializedName("deviceId") val deviceId: String? = null,
    @SerializedName("fcmConfigured") val fcmConfigured: Boolean = false
)

data class AppUsageComparisonItem(
    val packageName: String,
    val appName: String,
    val eventsSeconds: Long,
    val usageStatsSeconds: Long,
    val diffSeconds: Long
)

data class UsageDiagnosticsReport(
    val date: String,
    val timezone: String,
    val eventsTotalSeconds: Long,
    val usageStatsAggregateSeconds: Long,
    val includedAppSeconds: Long,
    val excludedSystemSeconds: Long,
    val shortSessionSeconds: Long,
    val excludedPackages: List<String>,
    val perAppComparison: List<AppUsageComparisonItem>,
    val collectionTimestamp: Long
)
