package com.resilify.ai.companion.data.api

import com.resilify.ai.companion.data.model.*
import retrofit2.Response
import retrofit2.http.*

interface ApiService {

    @POST("auth/login")
    suspend fun login(@Body request: LoginRequest): Response<AuthResponse>

    @POST("usage/mobile/sync")
    suspend fun syncUsage(@Body request: MobileSyncRequest): Response<MobileSyncResponse>

    @GET("usage/mobile/status")
    suspend fun getTrackingStatus(): Response<TrackingStatusDto>

    @POST("usage/mobile/devices/register")
    suspend fun registerDevice(@Body request: DeviceRegisterRequest): Response<DeviceDto>

    @GET("usage/limits")
    suspend fun getAppLimits(): Response<List<AppLimitDto>>

    @POST("usage/limits")
    suspend fun setAppLimit(@Body request: AppLimitCreateRequest): Response<AppLimitDto>

    @POST("usage/mobile/alerts")
    suspend fun logAlertEvent(@Body request: UsageAlertEventRequest): Response<Unit>
}
