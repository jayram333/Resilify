package com.resilify.mobile.data.api

import com.resilify.mobile.data.model.*
import retrofit2.Response
import retrofit2.http.*

interface ApiService {

    @POST("auth/login")
    suspend fun login(@Body req: LoginRequest): Response<AuthResponse>

    @POST("usage/device-register")
    suspend fun registerDevice(@Body req: DeviceRegisterRequest): Response<DeviceResponse>

    @POST("usage/pair-device")
    suspend fun pairDevice(@Body req: PairingRequest): Response<AuthResponse>

    @POST("usage/mobile-sync")
    suspend fun syncUsage(@Body req: MobileSyncRequest): Response<MobileSyncResponse>

    @GET("usage/device-status")
    suspend fun getDeviceStatus(): Response<Map<String, Any>>

    @GET("usage/limits")
    suspend fun getAppLimits(): Response<List<AppLimitDto>>

    @POST("usage/mobile/alerts")
    suspend fun logAlertEvent(@Body req: UsageAlertEventRequest): Response<UsageAlertEventResponse>

    @POST("usage/device-disconnect")
    suspend fun disconnectDevice(@Query("deviceId") deviceId: String): Response<Map<String, String>>

    @DELETE("usage/mobile-data")
    suspend fun deleteMobileData(): Response<Map<String, String>>

    @POST("notifications/fcm/register")
    suspend fun registerFcmToken(@Body req: FcmTokenRegisterRequest): Response<FcmTokenResponse>

    @POST("notifications/fcm/unregister")
    suspend fun unregisterFcmToken(@Body req: FcmTokenUnregisterRequest): Response<Map<String, Any>>
}
