package com.resilify.mobile.notifications

import android.content.Context
import android.util.Log
import com.google.firebase.messaging.FirebaseMessaging
import com.resilify.mobile.data.api.RetrofitClient
import com.resilify.mobile.data.model.FcmTokenRegisterRequest
import com.resilify.mobile.data.model.FcmTokenUnregisterRequest
import com.resilify.mobile.data.repository.AuthRepository
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.tasks.await
import kotlinx.coroutines.withContext

class FcmTokenManager(private val context: Context) {

    private val prefs = context.getSharedPreferences("resilify_fcm_prefs", Context.MODE_PRIVATE)

    companion object {
        private const val TAG = "ResilifyFcmManager"
        private const val KEY_FCM_TOKEN = "cached_fcm_token"
    }

    fun getCachedToken(): String? = prefs.getString(KEY_FCM_TOKEN, null)

    fun saveTokenLocally(token: String) {
        prefs.edit().putString(KEY_FCM_TOKEN, token).apply()
    }

    suspend fun syncTokenToBackend(token: String) {
        if (token.isBlank()) return
        saveTokenLocally(token)
        val authRepo = AuthRepository(context)
        if (!authRepo.isLoggedIn()) return

        withContext(Dispatchers.IO) {
            try {
                val api = RetrofitClient.getApiService(context)
                api.registerFcmToken(
                    FcmTokenRegisterRequest(
                        deviceId = authRepo.getOrCreateDeviceId(),
                        fcmToken = token,
                        platform = "android"
                    )
                )
            } catch (e: Exception) {
                Log.w(TAG, "Deferred FCM token registration: ${e.message}")
            }
        }
    }

    suspend fun syncCurrentToken() {
        val authRepo = AuthRepository(context)
        if (!authRepo.isLoggedIn()) return

        val token = try {
            FirebaseMessaging.getInstance().token.await()
        } catch (t: Throwable) {
            // Gracefully handle missing google-services.json during local dev builds
            Log.d(TAG, "FirebaseMessaging not initialized yet; skipping FCM token lookup.")
            getCachedToken()
        }

        if (!token.isNullOrBlank()) {
            syncTokenToBackend(token)
        }
    }

    suspend fun unregisterCurrentToken() {
        val authRepo = AuthRepository(context)
        val token = getCachedToken()
        if (authRepo.isLoggedIn()) {
            withContext(Dispatchers.IO) {
                try {
                    val api = RetrofitClient.getApiService(context)
                    api.unregisterFcmToken(
                        FcmTokenUnregisterRequest(
                            deviceId = authRepo.getOrCreateDeviceId(),
                            fcmToken = token
                        )
                    )
                } catch (ignored: Exception) {
                    // Best-effort unregister
                }
            }
        }
    }
}
