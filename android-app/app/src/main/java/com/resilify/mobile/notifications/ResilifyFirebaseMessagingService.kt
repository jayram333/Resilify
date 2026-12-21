package com.resilify.mobile.notifications

import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage
import com.resilify.mobile.tracking.NotificationHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class ResilifyFirebaseMessagingService : FirebaseMessagingService() {

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    override fun onNewToken(token: String) {
        super.onNewToken(token)
        val tokenManager = FcmTokenManager(applicationContext)
        tokenManager.saveTokenLocally(token)
        serviceScope.launch {
            tokenManager.syncTokenToBackend(token)
        }
    }

    override fun onMessageReceived(message: RemoteMessage) {
        super.onMessageReceived(message)

        val data = message.data
        val title = message.notification?.title
            ?: data["title"]
            ?: "RESILIFY Alert"
        val body = message.notification?.body
            ?: data["body"]
            ?: "Open RESILIFY to review your digital wellbeing update."
        val channelId = data["channelId"]
            ?: message.notification?.channelId
            ?: NotificationHelper.CHANNEL_SYSTEM_ID
        val deepLink = data["deepLink"]
        val notifKey = data["notificationId"] ?: "${title}_${System.currentTimeMillis()}"

        NotificationHelper(applicationContext).showPushNotification(
            title = title,
            body = body,
            channelId = channelId,
            deepLink = deepLink,
            notificationId = (notifKey.hashCode() and 0x7FFFFFFF)
        )
    }
}
