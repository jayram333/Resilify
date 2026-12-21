from pydantic import BaseModel, Field
from typing import Optional, List

class UsageCreate(BaseModel):
    date: str
    platform: str
    durationMinutes: int = Field(..., ge=1, le=1440)
    sessions: int = Field(default=1, ge=1, le=500)
    purpose: Optional[str] = "General"
    notes: Optional[str] = ""
    source: Optional[str] = "manual"
    packageName: Optional[str] = None
    deviceId: Optional[str] = None

class UsageResponse(BaseModel):
    id: str
    userId: str
    date: str
    platform: str
    durationMinutes: int
    sessions: int
    purpose: str
    notes: Optional[str] = ""
    source: str = "manual"
    packageName: Optional[str] = None
    deviceId: Optional[str] = None
    lastSyncedAt: Optional[str] = None

class AndroidUsageRecord(BaseModel):
    packageName: str
    appName: str
    durationMinutes: int = Field(..., ge=0, le=1440)
    usageDurationSeconds: Optional[int] = None
    date: str
    sessions: int = Field(default=1, ge=0, le=1000)
    lastUsedTimestamp: Optional[int] = None
    timezone: Optional[str] = None
    deviceId: Optional[str] = None

class PairingCodeResponse(BaseModel):
    pairingCode: str
    expiresInMinutes: int
    expiresAt: str

class PairingRequest(BaseModel):
    pairingCode: str
    deviceId: str
    deviceModel: Optional[str] = "Android Device"

class AppUsageSummaryItem(BaseModel):
    packageName: str
    appName: str
    durationMinutes: int
    durationSeconds: int
    sessions: int

class DailyUsageSummaryResponse(BaseModel):
    date: str
    totalMinutes: int
    totalSeconds: int
    appsCount: int
    apps: List[AppUsageSummaryItem]

class MobileSyncRequest(BaseModel):
    deviceId: str
    deviceModel: Optional[str] = "Android Device"
    syncTimestamp: Optional[str] = None
    timezone: Optional[str] = None
    localDate: Optional[str] = None
    diagnostics: Optional[dict] = None
    records: List[AndroidUsageRecord]

class MobileSyncResponse(BaseModel):
    success: bool
    syncedCount: int
    message: str

class DeviceRegisterRequest(BaseModel):
    deviceId: str
    deviceModel: Optional[str] = "Android Device"
    osVersion: Optional[str] = "Android"
    appVersion: Optional[str] = "1.0.0"
    timezone: Optional[str] = None

class DeviceResponse(BaseModel):
    id: str
    deviceId: str
    deviceModel: str
    osVersion: str
    lastActive: str
    status: str
    timezone: Optional[str] = None
    lastCollectionTime: Optional[str] = None
    lastUploadTime: Optional[str] = None
    lastFailedSyncTime: Optional[str] = None
    lastSyncError: Optional[str] = None
    diagnosticsSummary: Optional[dict] = None

class AppLimitCreate(BaseModel):
    packageName: str
    appName: str
    dailyLimitMinutes: int = Field(..., ge=1, le=1440)
    enabled: bool = True

class AppLimitUpdate(BaseModel):
    dailyLimitMinutes: Optional[int] = Field(None, ge=1, le=1440)
    enabled: Optional[bool] = None

class AppLimitResponse(BaseModel):
    id: str
    userId: str
    packageName: str
    appName: str
    dailyLimitMinutes: int
    enabled: bool
    createdAt: str
    updatedAt: str

class UsageAlertEventCreate(BaseModel):
    packageName: str
    appName: str
    alertType: str = "exceeded_100" # 'warning_80' or 'exceeded_100'
    durationMinutes: int = Field(..., ge=0, le=1440)
    dailyLimitMinutes: Optional[int] = Field(None, ge=1, le=1440)
    limitMinutes: Optional[int] = Field(None, ge=1, le=1440)
    date: str
    deviceId: Optional[str] = "unknown"
    alertTimestamp: Optional[str] = None
    alertStatus: Optional[str] = "triggered"

class UsageAlertEventResponse(BaseModel):
    id: str
    userId: str
    deviceId: str = "unknown"
    packageName: str
    appName: str
    alertType: str
    durationMinutes: int
    dailyLimitMinutes: int
    date: str
    alertTimestamp: str
    alertStatus: str = "triggered"
    createdAt: str

class MobileTrackingStatusResponse(BaseModel):
    isConnected: bool = False
    connectedDevicesCount: int
    devices: List[DeviceResponse]
    lastSyncTime: Optional[str] = None
    lastSyncTimestamp: Optional[str] = None
    lastCollectionTime: Optional[str] = None
    lastFailedSyncTime: Optional[str] = None
    lastSyncError: Optional[str] = None
    pendingOfflineCount: int = 0
    diagnosticsSummary: Optional[dict] = None
    currentDate: Optional[str] = None
    timezone: Optional[str] = None
    totalTrackedApps: int
    trackedAppsTodayCount: int = 0
    todayTotalMinutes: int
    todayTotalSeconds: int = 0
    totalTodayMinutes: int = 0
    exceededLimitsCount: int
    recentRecords: List[dict] = []
