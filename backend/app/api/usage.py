from fastapi import APIRouter, Depends, HTTPException, Query, Header
from typing import List, Optional
from backend.app.schemas.usage import (
    UsageCreate,
    UsageResponse,
    MobileSyncRequest,
    MobileSyncResponse,
    DeviceRegisterRequest,
    DeviceResponse,
    AppLimitCreate,
    AppLimitUpdate,
    AppLimitResponse,
    UsageAlertEventCreate,
    UsageAlertEventResponse,
    MobileTrackingStatusResponse,
    PairingCodeResponse,
    PairingRequest,
    DailyUsageSummaryResponse,
)
from backend.app.services.auth_service import auth_service
from backend.app.services.usage_service import usage_service

router = APIRouter(prefix="/usage", tags=["Digital Usage Tracker & Android Sync"])


# -------------------------------------------------------------
# Standard / Manual Usage Endpoints (Existing Compatibility)
# -------------------------------------------------------------
@router.post("", response_model=UsageResponse)
async def create_usage(
    req: UsageCreate,
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await usage_service.create_usage(current_user["id"], req, tz_name=x_timezone)


@router.get("", response_model=List[UsageResponse])
async def get_usage(current_user: dict = Depends(auth_service.get_current_user)):
    return await usage_service.get_user_usage(current_user["id"])


@router.get("/summary")
async def get_usage_summary(
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await usage_service.get_usage_summary(current_user["id"], tz_name=timezone or x_timezone)


@router.delete("/mobile-data")
async def delete_mobile_data_endpoint(current_user: dict = Depends(auth_service.get_current_user)):
    """Delete all synced Android mobile usage data for privacy control."""
    deleted_count = await usage_service.delete_mobile_data(current_user["id"])
    return {"message": f"Successfully deleted {deleted_count} mobile records.", "deletedCount": deleted_count}


@router.delete("/{record_id}")
async def delete_usage(record_id: str, current_user: dict = Depends(auth_service.get_current_user)):
    success = await usage_service.delete_usage(current_user["id"], record_id)
    if not success:
        raise HTTPException(status_code=404, detail="Usage record not found.")
    return {"message": "Record deleted successfully."}


# -------------------------------------------------------------
# Android Mobile Synchronization & Devices
# -------------------------------------------------------------
@router.post("/mobile/sync", response_model=MobileSyncResponse)
async def sync_mobile_usage(req: MobileSyncRequest, current_user: dict = Depends(auth_service.get_current_user)):
    return await usage_service.sync_android_usage(current_user["id"], req)


@router.get("/mobile/status", response_model=MobileTrackingStatusResponse)
async def get_mobile_status(
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await usage_service.get_mobile_status(current_user["id"], tz_name=timezone or x_timezone)


@router.get("/mobile/devices", response_model=List[DeviceResponse])
async def get_user_devices(current_user: dict = Depends(auth_service.get_current_user)):
    return await usage_service.get_user_devices(current_user["id"])


@router.post("/mobile/devices/register", response_model=DeviceResponse)
async def register_device(req: DeviceRegisterRequest, current_user: dict = Depends(auth_service.get_current_user)):
    return await usage_service.register_device(current_user["id"], req)


@router.delete("/mobile/devices/{device_id}")
async def disconnect_device(device_id: str, current_user: dict = Depends(auth_service.get_current_user)):
    success = await usage_service.disconnect_device(current_user["id"], device_id)
    if not success:
        raise HTTPException(status_code=404, detail="Device not found.")
    return {"message": "Device disconnected successfully."}


# -------------------------------------------------------------
# Per-App Daily Limits
# -------------------------------------------------------------
@router.get("/limits", response_model=List[AppLimitResponse])
async def get_app_limits(current_user: dict = Depends(auth_service.get_current_user)):
    return await usage_service.get_app_limits(current_user["id"])


@router.post("/limits", response_model=AppLimitResponse)
async def create_or_update_app_limit(req: AppLimitCreate, current_user: dict = Depends(auth_service.get_current_user)):
    return await usage_service.set_app_limit(current_user["id"], req)


@router.put("/limits/{limit_id}", response_model=AppLimitResponse)
async def update_app_limit(limit_id: str, req: AppLimitUpdate, current_user: dict = Depends(auth_service.get_current_user)):
    result = await usage_service.update_app_limit(current_user["id"], limit_id, req)
    if not result:
        raise HTTPException(status_code=404, detail="App limit configuration not found.")
    return result


@router.delete("/limits/{limit_id}")
async def delete_app_limit(limit_id: str, current_user: dict = Depends(auth_service.get_current_user)):
    success = await usage_service.delete_app_limit(current_user["id"], limit_id)
    if not success:
        raise HTTPException(status_code=404, detail="App limit not found.")
    return {"message": "Limit removed successfully."}


# -------------------------------------------------------------
# Alert Events & History
# -------------------------------------------------------------
@router.post("/mobile/alerts", response_model=UsageAlertEventResponse)
async def log_alert_event(req: UsageAlertEventCreate, current_user: dict = Depends(auth_service.get_current_user)):
    return await usage_service.log_alert_event(current_user["id"], req)


@router.get("/mobile/alerts", response_model=List[UsageAlertEventResponse])
async def get_user_alerts(
    limit: int = Query(100, ge=1, le=500),
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Retrieve screen-time limit alert history strictly for the authenticated user."""
    return await usage_service.get_user_alerts(current_user["id"], limit=limit)


@router.get("/mobile/history")
async def get_mobile_history(
    range: Optional[str] = Query(None),
    days: Optional[int] = Query(30, ge=1, le=365),
    date: Optional[str] = Query(None),
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    range_val = range or "month"
    return await usage_service.get_mobile_history(
        current_user["id"],
        days or 30,
        range_val,
        tz_name=timezone or x_timezone,
        specific_date=date,
    )


# -------------------------------------------------------------
# Device Pairing, Aliases & Mobile Data Management
# -------------------------------------------------------------
@router.post("/pairing-code/generate", response_model=PairingCodeResponse)
async def generate_pairing_code(current_user: dict = Depends(auth_service.get_current_user)):
    """Generate a temporary 6-digit pairing code for Android app pairing."""
    return await usage_service.generate_pairing_code(current_user["id"])


@router.post("/pair-device")
async def pair_device(req: PairingRequest):
    """Pair an Android device using a 6-digit pairing code and return an access token."""
    auth_res = await usage_service.pair_device_with_code(req.pairingCode, req.deviceId, req.deviceModel)
    if not auth_res:
        raise HTTPException(status_code=400, detail="Invalid or expired pairing code.")
    return auth_res


@router.post("/device-register", response_model=DeviceResponse)
async def register_device_alias(req: DeviceRegisterRequest, current_user: dict = Depends(auth_service.get_current_user)):
    """Alias for device registration."""
    return await usage_service.register_device(current_user["id"], req)


@router.post("/mobile-sync", response_model=MobileSyncResponse)
async def sync_mobile_usage_alias(req: MobileSyncRequest, current_user: dict = Depends(auth_service.get_current_user)):
    """Alias for Android mobile screen time synchronization."""
    return await usage_service.sync_android_usage(current_user["id"], req)


@router.get("/device-status")
async def get_device_status_alias(
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Alias for mobile tracking status."""
    return await usage_service.get_mobile_status(current_user["id"], tz_name=timezone or x_timezone)


@router.get("/daily", response_model=DailyUsageSummaryResponse)
async def get_daily_usage(
    date: Optional[str] = Query(None),
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Get aggregated daily screen time and per-app usage summary."""
    return await usage_service.get_daily_summary(current_user["id"], date, tz_name=timezone or x_timezone)


@router.get("/app-breakdown")
async def get_app_breakdown(
    days: Optional[int] = Query(30, ge=1, le=365),
    range: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Get app-wise usage breakdown and limit compliance."""
    return await usage_service.get_mobile_history(
        current_user["id"],
        days or 30,
        range or "today",
        tz_name=timezone or x_timezone,
        specific_date=date,
    )


@router.get("/history")
async def get_usage_history_alias(
    days: Optional[int] = Query(30, ge=1, le=365),
    range: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Alias for mobile usage history."""
    return await usage_service.get_mobile_history(
        current_user["id"],
        days or 30,
        range or "month",
        tz_name=timezone or x_timezone,
        specific_date=date,
    )


@router.post("/device-disconnect")
async def disconnect_device_alias(
    deviceId: Optional[str] = Query(None),
    body: Optional[dict] = None,
    current_user: dict = Depends(auth_service.get_current_user),
):
    """Disconnect Android companion device."""
    target_id = deviceId or (body.get("deviceId") if body else None)
    if not target_id:
        devices = await usage_service.get_user_devices(current_user["id"])
        if devices:
            target_id = devices[0]["deviceId"]
        else:
            return {"message": "No devices connected.", "success": True}
    success = await usage_service.disconnect_device(current_user["id"], target_id)
    return {"message": "Device disconnected successfully.", "success": success}
