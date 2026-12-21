# Resilify AI: Android Screen-Time Tracking & Per-App Limit Alerts Architecture

## System Overview

```mermaid
flowchart TD
    subgraph AndroidCompanion ["Android Native Companion App (android-companion/)"]
        USM["UsageStatsManager & UsageEvents"]
        LocalAgg["Daily App-wise Aggregator"]
        LimitMonitor["App Limit Monitor (80% & 100% threshold)"]
        NotifMgr["Android NotificationManager"]
        LocalStore["Encrypted SharedPreferences / Offline Store"]
        SyncWorker["WorkManager SyncWorker (Periodic 15-min + Network Constraint)"]
        Retrofit["Retrofit 2 REST Client"]
    end

    subgraph FastAPIBackend ["FastAPI Backend (backend/app/)"]
        AuthMiddleware["JWT Authentication Middleware"]
        MobileUsageAPI["/api/usage/mobile/* Endpoints"]
        AppLimitsAPI["/api/usage/limits/* Endpoints"]
        UsageService["UsageService (Extended)"]
        WellbeingService["WellbeingService (Integrated)"]
        AnalyticsService["Analytics & Reports (Integrated)"]
    end

    subgraph DataStorage ["Database Layer"]
        UsageRecords[("usage_records (source: manual | android)")]
        AppLimits[("app_usage_limits (per-user app limits)")]
        Devices[("mobile_devices (registered Android devices)")]
        AlertEvents[("usage_alert_events (deduplicated alert logs)")]
    end

    subgraph ReactFrontend ["React 18 SPA (frontend/)"]
        UsageTrackerPage["UsageTrackerPage (Automatic Sync Dashboard)"]
        DashboardPage["DashboardPage (Sync KPIs & Exceeded Limits)"]
        WellbeingScorePage["WellbeingScorePage (Accurate Screen Control)"]
    end

    USM --> LocalAgg
    LocalAgg --> LimitMonitor
    LimitMonitor -->|Threshold Exceeded| NotifMgr
    LimitMonitor --> LocalStore
    LocalStore --> SyncWorker
    SyncWorker --> Retrofit
    Retrofit -->|POST /api/usage/mobile/sync| MobileUsageAPI
    Retrofit -->|POST /api/usage/mobile/alerts| MobileUsageAPI
    Retrofit -->|GET /api/usage/limits| AppLimitsAPI

    MobileUsageAPI --> AuthMiddleware
    AppLimitsAPI --> AuthMiddleware
    AuthMiddleware --> UsageService
    UsageService --> UsageRecords
    UsageService --> AppLimits
    UsageService --> Devices
    UsageService --> AlertEvents

    UsageService --> WellbeingService
    UsageService --> AnalyticsService

    ReactFrontend -->|GET /api/usage/mobile/status| MobileUsageAPI
    ReactFrontend -->|GET /api/usage/mobile/history| MobileUsageAPI
    ReactFrontend -->|CRUD /api/usage/limits| AppLimitsAPI
```

## Key Technical Specifications

1. **Android Permission & Tracking**:
   - `android.permission.PACKAGE_USAGE_STATS` via `Settings.ACTION_USAGE_ACCESS_SETTINGS`.
   - `android.permission.POST_NOTIFICATIONS` for Android 13+ (API 33+).
   - Daily aggregation via `UsageStatsManager.queryUsageStats()` with `UsageEvents` fallback for foreground timestamps.
   - Package resolution via `PackageManager` with safe fallback to package name.

2. **Per-App Limits & Monitoring**:
   - Customizable daily limit in minutes per application package.
   - Dual-threshold alerting: 80% warning notification and 100% limit exceeded notification.
   - Daily alert deduplication (`appId + date + threshold`).

3. **Background Synchronization**:
   - Android `WorkManager` with `PeriodicWorkRequestBuilder` (minimum 15-min interval), network constraint (`NetworkType.CONNECTED`), and exponential backoff retry.
   - Idempotent backend synchronization key: `userId + deviceId + packageName + date`.

4. **Backend REST API**:
   - `POST /api/usage/mobile/sync`: Batch upsert daily app usage records.
   - `GET /api/usage/mobile/status`: Connection and tracking sync status.
   - `GET /api/usage/mobile/devices` & `POST /api/usage/mobile/devices/register` & `DELETE /api/usage/mobile/devices/{id}`.
   - `GET /api/usage/limits` & `POST /api/usage/limits` & `PUT /api/usage/limits/{id}` & `DELETE /api/usage/limits/{id}`.
   - `POST /api/usage/mobile/alerts`: Log threshold alert notifications.
   - `GET /api/usage/mobile/history`: Query automatic tracking history.

5. **React Dashboard**:
   - Seamless transition from manual-only to Android sync-first tracking dashboard with manual entry as fallback.
   - Today's per-app usage breakdown with remaining time, progress bars, limit badges, and limit modification modals.
