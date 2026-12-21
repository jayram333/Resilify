package com.resilify.ai.companion.data.repository

import android.content.Context
import android.content.SharedPreferences
import com.resilify.ai.companion.data.api.RetrofitClient
import com.resilify.ai.companion.data.model.AuthResponse
import com.resilify.ai.companion.data.model.DeviceRegisterRequest
import com.resilify.ai.companion.data.model.LoginRequest
import java.util.UUID

class AuthRepository(private val context: Context) {

    private val prefs: SharedPreferences =
        context.getSharedPreferences("resilify_auth_prefs", Context.MODE_PRIVATE)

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
        val sanitized = if (url.endsWith("/")) url else "$url/"
        prefs.edit().putString(KEY_BASE_URL, sanitized).apply()
    }

    fun getOrCreateDeviceId(): String {
        var deviceId = prefs.getString(KEY_DEVICE_ID, null)
        if (deviceId.isNullOrBlank()) {
            deviceId = "android-" + UUID.randomUUID().toString().substring(0, 8)
            prefs.edit().putString(KEY_DEVICE_ID, deviceId).apply()
        }
        return deviceId
    }

    fun saveSession(auth: AuthResponse) {
        prefs.edit()
            .putString(KEY_TOKEN, auth.accessToken)
            .putString(KEY_USER_ID, auth.user.id)
            .putString(KEY_USER_NAME, auth.user.name)
            .putString(KEY_USER_EMAIL, auth.user.email)
            .apply()
    }

    fun getToken(): String? = prefs.getString(KEY_TOKEN, null)
    fun getUserId(): String? = prefs.getString(KEY_USER_ID, null)
    fun getUserName(): String? = prefs.getString(KEY_USER_NAME, null)
    fun getUserEmail(): String? = prefs.getString(KEY_USER_EMAIL, null)
    fun isLoggedIn(): Boolean = !getToken().isNullOrBlank()

    fun clearSession() {
        prefs.edit()
            .remove(KEY_TOKEN)
            .remove(KEY_USER_ID)
            .remove(KEY_USER_NAME)
            .remove(KEY_USER_EMAIL)
            .apply()
    }

    suspend fun login(email: String, pass: String): Result<AuthResponse> {
        return try {
            val api = RetrofitClient.getApiService(context)
            val response = api.login(LoginRequest(email, pass))
            if (response.isSuccessful && response.body() != null) {
                val auth = response.body()!!
                saveSession(auth)

                // Register this device with the backend
                try {
                    val deviceId = getOrCreateDeviceId()
                    val devReq = DeviceRegisterRequest(
                        deviceId = deviceId,
                        deviceModel = android.os.Build.MODEL ?: "Android Device",
                        osVersion = "Android " + android.os.Build.VERSION.RELEASE,
                        appVersion = "1.0.0"
                    )
                    api.registerDevice(devReq)
                } catch (ignored: Exception) {
                    // Non-fatal
                }

                Result.success(auth)
            } else {
                Result.failure(Exception(response.errorBody()?.string() ?: "Login failed (${response.code()})"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}
