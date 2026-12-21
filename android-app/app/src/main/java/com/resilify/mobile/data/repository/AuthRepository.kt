package com.resilify.mobile.data.repository

import android.content.Context
import android.content.SharedPreferences
import android.os.Build
import com.resilify.mobile.BuildConfig
import com.resilify.mobile.data.api.RetrofitClient
import com.resilify.mobile.data.local.AppDatabase
import com.resilify.mobile.data.model.*
import com.resilify.mobile.notifications.FcmTokenManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.TimeZone
import java.util.UUID

class AuthRepository(private val context: Context) {

    private val prefs: SharedPreferences =
        context.getSharedPreferences("resilify_mobile_auth_prefs", Context.MODE_PRIVATE)

    companion object {
        private const val KEY_TOKEN = "jwt_token"
        private const val KEY_USER_ID = "user_id"
        private const val KEY_USER_NAME = "user_name"
        private const val KEY_USER_EMAIL = "user_email"
        private const val KEY_DEVICE_ID = "device_id"
        private const val KEY_BASE_URL = "base_url"
        private const val DEFAULT_BASE_URL = "http://10.0.2.2:8000/api/"
    }

    fun getBaseUrl(): String {
        return prefs.getString(KEY_BASE_URL, DEFAULT_BASE_URL) ?: DEFAULT_BASE_URL
    }

    fun setBaseUrl(url: String) {
        val trimmed = url.trim()
        if (!BuildConfig.DEBUG) {
            val lower = trimmed.lowercase()
            if (lower.contains("localhost") || lower.contains("127.0.0.1")) {
                throw IllegalArgumentException("Production builds cannot use localhost or 127.0.0.1 API endpoints.")
            }
        }
        val sanitized = if (trimmed.endsWith("/")) trimmed else "$trimmed/"
        prefs.edit().putString(KEY_BASE_URL, sanitized).apply()
        RetrofitClient.resetClient()
    }

    fun getOrCreateDeviceId(): String {
        var deviceId = prefs.getString(KEY_DEVICE_ID, null)
        if (deviceId.isNullOrBlank()) {
            deviceId = "android-" + UUID.randomUUID().toString().substring(0, 8)
            prefs.edit().putString(KEY_DEVICE_ID, deviceId).apply()
        }
        return deviceId
    }

    suspend fun saveSession(auth: AuthResponse) {
        val previousUserId = getUserId()
        if (!previousUserId.isNullOrBlank() && previousUserId != auth.user.id) {
            clearUserScopedCache(previousUserId)
        }
        prefs.edit()
            .putString(KEY_TOKEN, auth.accessToken)
            .putString(KEY_USER_ID, auth.user.id)
            .putString(KEY_USER_NAME, auth.user.name)
            .putString(KEY_USER_EMAIL, auth.user.email)
            .apply()
        FcmTokenManager(context).syncCurrentToken()
    }

    fun getToken(): String? = prefs.getString(KEY_TOKEN, null)
    fun getUserId(): String? = prefs.getString(KEY_USER_ID, null)
    fun getUserName(): String? = prefs.getString(KEY_USER_NAME, null)
    fun getUserEmail(): String? = prefs.getString(KEY_USER_EMAIL, null)
    fun isLoggedIn(): Boolean = !getToken().isNullOrBlank()

    suspend fun clearSession() {
        FcmTokenManager(context).unregisterCurrentToken()
        val existingUserId = getUserId()
        if (!existingUserId.isNullOrBlank()) {
            clearUserScopedCache(existingUserId)
        }
        prefs.edit()
            .remove(KEY_TOKEN)
            .remove(KEY_USER_ID)
            .remove(KEY_USER_NAME)
            .remove(KEY_USER_EMAIL)
            .apply()
    }

    private suspend fun clearUserScopedCache(targetUserId: String) {
        withContext(Dispatchers.IO) {
            try {
                val db = AppDatabase.getInstance(context)
                db.appLimitDao().clearLimitsForUser(targetUserId)
                db.alertEventDao().clearAlertsForUser(targetUserId)
            } catch (ignored: Exception) {
                // Safe best-effort cleanup
            }
            val alertPrefs = context.getSharedPreferences("resilify_limit_alert_dedup_prefs", Context.MODE_PRIVATE)
            val editor = alertPrefs.edit()
            var changed = false
            for (key in alertPrefs.all.keys) {
                if (key.contains("_${targetUserId}_")) {
                    editor.remove(key)
                    changed = true
                }
            }
            if (changed) editor.apply()
        }
    }

    suspend fun login(email: String, pass: String): Result<AuthResponse> {
        return try {
            val api = RetrofitClient.getApiService(context)
            val response = api.login(LoginRequest(email, pass))
            if (response.isSuccessful && response.body() != null) {
                val auth = response.body()!!
                saveSession(auth)
                registerCurrentDevice()
                Result.success(auth)
            } else {
                Result.failure(Exception(response.errorBody()?.string() ?: "Login failed (${response.code()})"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun pairWithCode(code: String): Result<AuthResponse> {
        return try {
            val api = RetrofitClient.getApiService(context)
            val req = PairingRequest(
                pairingCode = code.trim(),
                deviceId = getOrCreateDeviceId(),
                deviceModel = Build.MODEL ?: "Android Device"
            )
            val response = api.pairDevice(req)
            if (response.isSuccessful && response.body() != null) {
                val auth = response.body()!!
                saveSession(auth)
                registerCurrentDevice()
                Result.success(auth)
            } else {
                Result.failure(Exception(response.errorBody()?.string() ?: "Device pairing failed (${response.code()})"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    private suspend fun registerCurrentDevice() {
        try {
            val api = RetrofitClient.getApiService(context)
            val req = DeviceRegisterRequest(
                deviceId = getOrCreateDeviceId(),
                deviceModel = Build.MODEL ?: "Android Device",
                osVersion = "Android " + Build.VERSION.RELEASE,
                appVersion = "1.0.0",
                timezone = TimeZone.getDefault().id
            )
            api.registerDevice(req)
        } catch (ignored: Exception) {
            // Non-blocking
        }
    }

    suspend fun disconnectDevice(): Result<Boolean> {
        return try {
            val api = RetrofitClient.getApiService(context)
            val deviceId = getOrCreateDeviceId()
            val response = api.disconnectDevice(deviceId)
            clearSession()
            Result.success(response.isSuccessful)
        } catch (e: Exception) {
            clearSession()
            Result.failure(e)
        }
    }
}
