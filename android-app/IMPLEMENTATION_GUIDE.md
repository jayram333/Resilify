# RESILIFY Mobile – Android Screen-Time Companion Implementation Guide

## 1. Project Overview & Architecture

**RESILIFY Mobile** is the native Android companion application for the **Resilify AI – Student Digital Wellbeing and Social Media Resilience Assistant** (B.Tech Information Technology Final Year Project).

The companion application automatically tracks students' daily foreground application screen time, aggregates usage statistics without collecting private message content, provides proactive limit warnings (at 80% and 100% of student-defined daily limits), and securely synchronizes usage metrics with the Resilify FastAPI backend and React web dashboard.

### System Architecture Flow

```
┌────────────────────────────────────────────────────────┐
│               Android Mobile Device                     │
│                                                        │
│  ┌───────────────────────┐   ┌───────────────────────┐ │
│  │  UsageStatsManager    │   │  Room Offline Cache   │ │
│  │  (Foreground Usage)   │──▶│  (Pending Sync Queue) │ │
│  └───────────────────────┘   └───────────┬───────────┘ │
│                                          │             │
│                              ┌───────────▼───────────┐ │
│                              │  WorkManager Sync     │ │
│                              │  (Every 15 Minutes)   │ │
│                              └───────────┬───────────┘ │
└──────────────────────────────────────────┼─────────────┘
                                           │ HTTPS / REST (Retrofit 2)
                                           ▼
┌────────────────────────────────────────────────────────┐
│               FastAPI Backend Server                   │
│                                                        │
│  ┌───────────────────────────────────────────────────┐ │
│  │  POST /api/usage/mobile/sync                      │ │
│  │  - Idempotent upsert by (userId, deviceId, pkg)   │ │
│  │  - High-precision duration (seconds & minutes)    │ │
│  └───────────────────────────┬───────────────────────┘ │
└──────────────────────────────┼─────────────────────────┘
                               │
                               ▼
┌────────────────────────────────────────────────────────┐
│               React Web Dashboard                      │
│                                                        │
│  - Live sync indicator & connected device card         │
│  - App-wise screen time breakdown with progress bars   │
│  - 6-Digit passwordless device pairing modal           │
│  - Privacy controls (device disconnect & data purge)   │
└────────────────────────────────────────────────────────┘
```

---

## 2. Technical Stack & Specifications

| Component | Technology / Library |
| :--- | :--- |
| **Language** | Kotlin 1.9.22 |
| **Android SDK** | Minimum SDK: 26 (Android 8.0 Oreo), Target SDK: 34 (Android 14 UpsideDownCake) |
| **Architecture** | MVVM (Model-View-ViewModel) + Repository Pattern |
| **Local Database** | Room 2.6.1 SQLite ORM |
| **Background Scheduling** | Android Jetpack WorkManager 2.9.0 |
| **Networking** | Retrofit 2.9.0 + OkHttp 4.12.0 + Gson 2.10.1 |
| **UI Components** | Android Material Design Components, ViewBinding, RecyclerView |
| **System APIs** | `UsageStatsManager`, `AppOpsManager`, `NotificationManager` |

---

## 3. Directory & File Structure

```
android-app/
├── app/
│   ├── build.gradle.kts                # App-level dependencies & build config
│   ├── proguard-rules.pro              # Code obfuscation & preservation rules
│   └── src/main/
│       ├── AndroidManifest.xml         # Permissions & Activity declarations
│       ├── java/com/resilify/mobile/
│       │   ├── ResilifyMobileApp.kt    # Application class (starts WorkManager)
│       │   ├── data/
│       │   │   ├── api/
│       │   │   │   ├── ApiService.kt        # Retrofit REST endpoints
│       │   │   │   ├── AuthInterceptor.kt   # Injects Bearer JWT token
│       │   │   │   └── RetrofitClient.kt    # Singleton HTTP client
│       │   │   ├── local/
│       │   │   │   ├── AppDatabase.kt       # Room database definition
│       │   │   │   ├── dao/UsageRecordDao.kt
│       │   │   │   └── entity/OfflineUsageRecordEntity.kt
│       │   │   ├── model/
│       │   │   │   ├── AuthModels.kt        # Login, Pairing, Device models
│       │   │   │   └── UsageModels.kt       # Sync request, records, limits
│       │   │   └── repository/
│       │   │       ├── AuthRepository.kt    # Session & device ID preferences
│       │   │       └── UsageRepository.kt   # Local/remote usage dispatch
│       │   ├── sync/
│       │   │   └── UsageSyncWorker.kt       # 15-minute background CoroutineWorker
│       │   ├── tracking/
│       │   │   └── UsageStatsHelper.kt      # UsageStatsManager query engine
│       │   └── ui/
│       │       ├── welcome/WelcomeActivity.kt
│       │       ├── auth/AuthActivity.kt
│       │       ├── permission/PermissionActivity.kt
│       │       ├── dashboard/DashboardActivity.kt
│       │       ├── apps/AppUsageActivity.kt & AppUsageAdapter.kt
│       │       ├── sync/SyncStatusActivity.kt
│       │       └── settings/SettingsActivity.kt
│       └── res/
│           ├── layout/                 # XML activity & item layouts
│           ├── values/                 # colors.xml, strings.xml, themes.xml
│           └── xml/network_security_config.xml
├── gradle/libs.versions.toml           # Version Catalog
├── build.gradle.kts                    # Root build script
├── settings.gradle.kts                 # Project includes
└── gradle.properties                   # JVM & memory configuration
```

---

## 4. Setup & Running in Android Studio

### Prerequisites
1. **Android Studio**: Install Android Studio Hedgehog (2023.1.1) or newer (e.g. Ladybug).
2. **JDK Version**: OpenJDK 17 (Java 17) configured as the Gradle JDK.
3. **Android SDK**: Install Android SDK Platform 34 and Google Play Intel x86_64 Atom System Image.

### Step 1: Open the Project
1. Launch Android Studio.
2. Select **Open** and navigate to:
   ```
   c:\Users\pulak\OneDrive\Desktop\final\android-app
   ```
3. Allow Android Studio to complete the initial Gradle Sync.

### Step 2: Configure Backend Server IP
By default, the Android app connects to `http://10.0.2.2:8000/api/` (the Android Emulator alias for `localhost:8000`).

- **If testing on Android Emulator**: Default is already `http://10.0.2.2:8000/api/`. No change needed.
- **If testing on a Physical Android Phone**:
  1. Ensure your PC and Android phone are on the same Wi-Fi network.
  2. Find your PC's local IP address (run `ipconfig` in PowerShell, e.g. `192.168.1.105`).
  3. In the mobile app's Welcome / Login screen or in `SettingsActivity`, enter:
     ```
     http://192.168.1.105:8000/api/
     ```

### Step 3: Build & Run
- Connect your device or start an emulator from **Device Manager**.
- Click **Run 'app'** (Green Play button) or press `Shift + F10`.
- Alternatively, build the APK from terminal:
  ```powershell
  cd android-app
  .\gradlew assembleDebug
  ```
  The generated APK is located at:
  ```
  android-app/app/build/outputs/apk/debug/app-debug.apk
  ```

---

## 5. Usage Access Permission Setup

Android restricts access to other apps' screen time for privacy. The app requests `android.permission.PACKAGE_USAGE_STATS`.

1. Upon first login or pairing, the app presents the **Usage Access Permission Screen**.
2. Tap **"Grant Usage Access"**.
3. The app redirects to Android's native **Settings > Apps with Usage Access**.
4. Locate **RESILIFY Mobile** in the list and toggle the switch to **Allow**.
5. Return to the app. The permission status is detected automatically, navigating to the **Dashboard Screen**.

> **Developer Quick Command (ADB):**
> If testing on an emulator or ADB-connected device, grant the permission immediately via command line:
> ```powershell
> adb shell appops set com.resilify.mobile android:get_usage_stats allow
> ```

---

## 6. Pairing & Authentication Modes

Students can authenticate into the companion app using two flexible methods:

### Method A: 6-Digit Passwordless Pairing (Recommended)
1. On the web dashboard (`http://localhost:3000/usage`), click **"Pair Android Device"**.
2. A modal displays a short-lived 6-digit pairing code (e.g., `582 109`) valid for 10 minutes.
3. On the RESILIFY Mobile login screen, select **"Pair with Web Dashboard"**.
4. Enter the 6-digit code.
5. The device registers with the backend, securely receives a JWT access token, and pairs instantly without typing passwords.

### Method B: Direct Student Login
1. On the mobile login screen, select **"Sign in with Email"**.
2. Enter student credentials:
   - Email: `student@university.edu`
   - Password: `Student@123`
3. Tap **Sign In**.

---

## 7. Automated Background Synchronization

1. **WorkManager Periodic Task**: `UsageSyncWorker` is enqueued as a unique periodic work policy (`KEEP`) running every 15 minutes.
2. **Foreground Usage Collection**:
   - Queries `UsageStatsManager.queryUsageStats` from midnight (start of day) to the current timestamp.
   - Filters out system launchers and system system internals.
   - Calculates total foreground active time in seconds and minutes.
3. **Offline Resilience**:
   - If network connectivity is unavailable, records are persisted in the local Room SQLite database (`offline_usage_records`).
   - As soon as the device reconnects to Wi-Fi or mobile data, the pending queue is synchronized.
4. **Idempotency**:
   - The backend upserts usage records using a composite key: `(userId, deviceId, packageName, date)`. Repeated synchronizations safely update durations rather than inserting duplicate records.

---

## 8. Per-App Daily Limit Alerts

The student configures daily limits (e.g. 60 min for Instagram, 90 min for YouTube) on either the web dashboard or mobile app.

- **80% Gentle Warning**: When the student reaches 80% of an app's daily threshold, the app generates a high-priority push notification:
  > *"Instagram daily limit warning: You have used 48 / 60 minutes today. Consider taking a short break."*
- **100% Exceeded Alert**: When the daily limit is reached, a distinct alert notification fires:
  > *"Instagram daily limit exceeded: 60 minutes reached! Resilify AI suggests switching to a study or offline activity."*
- **Deduplication**: Notifications are deduplicated per app per day so the student is never spammed.

---

## 9. Privacy & Data Protection Safeguards

- **No Content Inspection**: RESILIFY Mobile only reads package names and foreground timestamps. It **never** reads screen pixels, camera feeds, microphones, keystrokes, messages, or web browsing URLs.
- **Device Disconnection**: Students can tap "Disconnect Device" in the web dashboard or mobile settings to immediately revoke sync tokens.
- **Privacy Purge**: Students can tap "Privacy Purge" in the web dashboard to permanently delete all mobile-sourced records while preserving manual reflection logs.
