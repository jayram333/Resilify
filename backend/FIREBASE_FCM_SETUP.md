# Firebase Cloud Messaging (FCM) Setup Guide for RESILIFY

RESILIFY sends push notifications from the **FastAPI Backend -> Firebase Cloud Messaging -> Android APK -> Android Notification Bar**, while simultaneously storing every alert inside MongoDB so the **Website Notification Center** stays synchronized.

## 1. Create a Firebase Project
1. Open the [Firebase Console](https://console.firebase.google.com/) and create a new project (or select an existing project).
2. Enable **Cloud Messaging (FCM)** in Project Settings -> Cloud Messaging (FCM v1 API is enabled by default for new projects).

## 2. Register the Android Application (`com.resilify.mobile`)
1. In Firebase Console -> Project Overview -> **Add app** -> choose **Android**.
2. Enter Android package name:
   - `com.resilify.mobile`
3. Download **`google-services.json`**.
4. Place the file at:
   ```text
   android-app/app/google-services.json
   ```
   > **Note:** `android-app/app/build.gradle.kts` automatically detects `google-services.json` when present and applies the `com.google.gms.google-services` Gradle plugin. Do **not** commit `google-services.json` or any secret keys to a public repository.

## 3. Configure Firebase Admin SDK Credentials in `backend/.env`
1. In Firebase Console -> Project Settings -> **Service accounts**.
2. Click **Generate new private key** to download the JSON credentials file.
3. Save it in a secure location outside Git (for example `backend/firebase-service-account.json`, which is ignored by `.gitignore`), and set one of the following in `backend/.env`:
   ```env
   FIREBASE_CREDENTIALS_PATH=firebase-service-account.json
   FIREBASE_PROJECT_ID=your-firebase-project-id
   ```
   Alternatively, you can pass the single-line JSON string in `FIREBASE_SERVICE_ACCOUNT_JSON`.
4. Never commit service account private keys or API secrets to Git.

## 4. Backend & Android Endpoints
- **Register / Refresh Device Token:** `POST /api/notifications/fcm/register`
  ```json
  {
    "deviceId": "android-device-id",
    "fcmToken": "device-fcm-registration-token",
    "platform": "android"
  }
  ```
- **Unregister Token (Logout / Disconnect):** `POST /api/notifications/fcm/unregister`
- **Fetch Website Notification Center:** `GET /api/notifications`
- **Mark Read / Read All:** `PATCH /api/notifications/{id}/read`, `PATCH /api/notifications/read-all`
- **Send Test Notification (Authenticated User):** `POST /api/notifications/test`
- **Admin Broadcast / Direct Push:** `POST /api/notifications/admin/send`

## 5. Android Notification Channels & Permissions
- `POST_NOTIFICATIONS` runtime permission is requested on Android 13 (API 33+).
- Notification channels created in `NotificationHelper.kt` & `ResilifyFirebaseMessagingService.kt`:
  - `resilify_limit_alerts` – App daily limit & screen-time alerts (High priority)
  - `resilify_daily_reminders` – Daily digital wellbeing reminders
  - `resilify_device_pairing` – Device pairing & disconnection alerts
  - `resilify_security_alerts` – Password & account security notices
  - `resilify_system_notifications` – General RESILIFY system updates

## 6. Testing Push Notifications
1. Ensure `backend/.env` has valid `FIREBASE_CREDENTIALS_PATH` (or `FIREBASE_SERVICE_ACCOUNT_JSON`) and `android-app/app/google-services.json` is in place.
2. Rebuild and install the Android APK (`./gradlew assembleDebug`).
3. Sign in on the Android APK, grant `POST_NOTIFICATIONS` permission, and open the Dashboard (the APK automatically registers its FCM token with `POST /api/notifications/fcm/register`).
4. Trigger a test push via `POST /api/notifications/test`, an Admin broadcast, or exceed a configured app daily limit.
5. Verify the notification appears in the Android system shade/lock screen even when the RESILIFY website is closed, and verify tapping it opens RESILIFY directly.
6. Note: Delivery requires active internet connectivity and user-granted Android notification permission.
