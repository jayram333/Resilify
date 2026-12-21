from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from backend.app.database.connection import db_manager
from backend.app.services.auth_service import auth_service
from backend.app.services.notification_service import (
    VALID_NOTIFICATION_TYPES,
    notification_service,
)

router = APIRouter(prefix="/notifications", tags=["Notifications & Push Messaging"])


class FcmTokenRegisterRequest(BaseModel):
    deviceId: str = Field(..., min_length=2, max_length=128)
    fcmToken: str = Field(..., min_length=10, max_length=4096)
    platform: str = Field("android", min_length=2, max_length=32)


class FcmTokenUnregisterRequest(BaseModel):
    deviceId: Optional[str] = Field(None, max_length=128)
    fcmToken: Optional[str] = Field(None, max_length=4096)


class TestNotificationRequest(BaseModel):
    title: str = Field("Resilify Wellness Check", min_length=2, max_length=160)
    body: str = Field(
        "Your RESILIFY notification pipeline is active across web and Android.",
        min_length=2,
        max_length=600,
    )
    type: str = Field("system")


class AdminSendNotificationRequest(BaseModel):
    userId: Optional[str] = Field(None, description="Target user ID; omit to notify all active verified users")
    title: str = Field(..., min_length=2, max_length=160)
    body: str = Field(..., min_length=2, max_length=600)
    type: str = Field("system")


@router.post("/fcm/register")
async def register_fcm_token(
    req: FcmTokenRegisterRequest,
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await notification_service.register_fcm_token(
        user_id=current_user["id"],
        device_id=req.deviceId.strip(),
        fcm_token=req.fcmToken.strip(),
        platform=req.platform.strip(),
    )


@router.post("/fcm/unregister")
@router.delete("/fcm/unregister")
async def unregister_fcm_token(
    req: Optional[FcmTokenUnregisterRequest] = None,
    deviceId: Optional[str] = Query(None),
    current_user: dict = Depends(auth_service.get_current_user),
):
    target_device = (req.deviceId if req else None) or deviceId
    target_token = req.fcmToken if req else None
    deactivated = await notification_service.unregister_fcm_token(
        user_id=current_user["id"],
        device_id=target_device,
        fcm_token=target_token,
    )
    return {"success": True, "deactivatedCount": deactivated}


@router.get("/diagnostics")
async def get_notification_diagnostics(current_user: dict = Depends(auth_service.get_current_user)):
    """Safe diagnostics distinguishing local Android alerts, website notifications, and remote FCM."""
    return await notification_service.get_diagnostics(user_id=current_user["id"])


@router.get("")
@router.get("/")
async def get_my_notifications(
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await notification_service.get_user_notifications(
        user_id=current_user["id"],
        limit=limit,
    )


@router.patch("/{notif_id}/read")
async def mark_notification_read(
    notif_id: str,
    current_user: dict = Depends(auth_service.get_current_user),
):
    updated = await notification_service.mark_read(current_user["id"], notif_id)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )
    return {"success": True, "id": notif_id}


@router.patch("/read-all")
async def mark_all_notifications_read(current_user: dict = Depends(auth_service.get_current_user)):
    modified = await notification_service.mark_all_read(current_user["id"])
    return {"success": True, "markedCount": modified}


@router.post("/test")
async def send_test_notification(
    req: TestNotificationRequest,
    current_user: dict = Depends(auth_service.get_current_user),
):
    clean_type = req.type if req.type in VALID_NOTIFICATION_TYPES else "system"
    return await notification_service.send_notification(
        user_id=current_user["id"],
        title=req.title,
        body=req.body,
        notif_type=clean_type,
        data={"source": "self_test"},
    )


@router.post("/admin/send")
async def admin_send_notification(
    req: AdminSendNotificationRequest,
    admin_user: dict = Depends(auth_service.get_current_admin),
):
    clean_type = req.type if req.type in VALID_NOTIFICATION_TYPES else "system"
    users_coll = db_manager.get_collection("users")

    if req.userId:
        target = await users_coll.find_one({"_id": req.userId})
        if not target:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found.")
        res = await notification_service.send_notification(
            user_id=req.userId,
            title=req.title,
            body=req.body,
            notif_type=clean_type,
            data={"sentByAdmin": admin_user["id"]},
        )
        return {"sentCount": 1, "results": [res]}

    cursor = users_coll.find({"role": {"$in": ["user", "student"]}, "accountStatus": {"$ne": "inactive"}})
    target_users = await cursor.to_list(length=500)
    sent = 0
    for usr in target_users:
        await notification_service.send_notification(
            user_id=str(usr["_id"]),
            title=req.title,
            body=req.body,
            notif_type=clean_type,
            data={"sentByAdmin": admin_user["id"], "broadcast": True},
        )
        sent += 1

    return {"sentCount": sent, "broadcast": True}
