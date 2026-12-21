import secrets
import uuid
from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from typing import List, Dict, Any, Optional, Tuple
from backend.app.database.connection import db_manager
from backend.app.services.notification_service import notification_service
from backend.app.schemas.usage import (
    UsageCreate,
    MobileSyncRequest,
    DeviceRegisterRequest,
    AppLimitCreate,
    AppLimitUpdate,
    UsageAlertEventCreate,
)

PAIRING_CODES: Dict[str, dict] = {}

DEFAULT_APP_LIMITS = [
    {"packageName": "com.instagram.android", "appName": "Instagram", "dailyLimitMinutes": 60},
    {"packageName": "com.google.android.youtube", "appName": "YouTube", "dailyLimitMinutes": 90},
    {"packageName": "com.whatsapp", "appName": "WhatsApp", "dailyLimitMinutes": 60},
    {"packageName": "com.facebook.katana", "appName": "Facebook", "dailyLimitMinutes": 45},
    {"packageName": "com.snapchat.android", "appName": "Snapchat", "dailyLimitMinutes": 45},
    {"packageName": "com.reddit.frontpage", "appName": "Reddit", "dailyLimitMinutes": 45},
]


def _record_seconds(rec: dict) -> int:
    sec = rec.get("usage_duration_seconds")
    if sec is None:
        sec = rec.get("durationSeconds")
    if sec is not None:
        return max(0, int(sec))
    return max(0, int(rec.get("durationMinutes", 0)) * 60)


def _format_rounded_minutes(total_seconds: int) -> int:
    return int(round(max(0, total_seconds) / 60.0))


def _get_valid_zoneinfo(tz_name: Optional[str]) -> Optional[ZoneInfo]:
    if not tz_name or not isinstance(tz_name, str):
        return None
    cleaned = tz_name.strip()
    if not cleaned:
        return None
    try:
        return ZoneInfo(cleaned)
    except (ZoneInfoNotFoundError, Exception):
        return None


def _normalize_date_str(date_str: Optional[str], fallback_date: str) -> str:
    if not date_str:
        return fallback_date
    cleaned = date_str.strip()[:10]
    try:
        return date.fromisoformat(cleaned).isoformat()
    except ValueError:
        return fallback_date


class UsageService:
    async def resolve_user_local_date(
        self,
        user_id: str,
        tz_name: Optional[str] = None,
        devices: Optional[List[dict]] = None,
    ) -> Tuple[str, str]:
        """
        Resolve the present YYYY-MM-DD calendar date in the user's or Android device's local timezone.
        Never forces UTC or a hardcoded region if the device/browser timezone is known.
        """
        tz_obj = _get_valid_zoneinfo(tz_name)
        tz_label = tz_name.strip() if tz_obj and tz_name else None

        if tz_obj is None:
            dev_list = devices if devices is not None else await self.get_user_devices(user_id)
            for d in dev_list:
                candidate = _get_valid_zoneinfo(d.get("timezone"))
                if candidate is not None:
                    tz_obj = candidate
                    tz_label = d.get("timezone")
                    break

        if tz_obj is None:
            # Fallback to the latest synced usage record timezone for this user if available
            usage_coll = db_manager.get_collection("usage_records")
            latest = await usage_coll.find_one(
                {"userId": user_id, "source": "android"},
                sort=[("lastSyncedAt", -1)],
            )
            if latest and latest.get("timezone"):
                candidate = _get_valid_zoneinfo(latest["timezone"])
                if candidate is not None:
                    tz_obj = candidate
                    tz_label = latest["timezone"]

        if tz_obj is not None:
            local_now = datetime.now(timezone.utc).astimezone(tz_obj)
            return local_now.date().isoformat(), (tz_label or str(tz_obj))

        # Final fallback: host local timezone (preserving local calendar boundary)
        local_dt = datetime.now().astimezone()
        return local_dt.date().isoformat(), (local_dt.tzname() or "Local")

    async def create_usage(self, user_id: str, req: UsageCreate, tz_name: Optional[str] = None) -> dict:
        coll = db_manager.get_collection("usage_records")
        today_str, resolved_tz = await self.resolve_user_local_date(user_id, tz_name=tz_name)
        normalized_date = _normalize_date_str(req.date, today_str)
        now_utc = datetime.now(timezone.utc).isoformat()
        doc_id = str(uuid.uuid4())
        doc = {
            "_id": doc_id,
            "id": doc_id,
            "userId": user_id,
            "date": normalized_date,
            "platform": req.platform,
            "appName": req.platform,
            "durationMinutes": req.durationMinutes,
            "usage_duration_seconds": req.durationMinutes * 60,
            "sessions": req.sessions,
            "purpose": req.purpose or "General",
            "notes": req.notes or "",
            "source": req.source or "manual",
            "packageName": req.packageName,
            "deviceId": req.deviceId,
            "timezone": resolved_tz,
            "createdAt": now_utc,
            "updatedAt": now_utc,
        }
        await coll.insert_one(doc)
        try:
            is_warning = req.alertType == "warning_80"
            title = (
                f"{req.appName}: 80% Daily Limit Reached"
                if is_warning
                else f"Daily Limit Exceeded: {req.appName}"
            )
            body = (
                f"You have used {req.appName} for {req.durationMinutes} min out of your {resolved_limit} min daily limit."
            )
            await notification_service.send_notification(
                user_id=user_id,
                title=title,
                body=body,
                notif_type="app_limit_alert" if not is_warning else "screen_time_alert",
                data={
                    "packageName": req.packageName,
                    "appName": req.appName,
                    "durationMinutes": req.durationMinutes,
                    "dailyLimitMinutes": resolved_limit,
                    "alertType": req.alertType,
                    "date": normalized_date,
                },
                device_id=device_id if device_id != "unknown" else None,
                send_push=False,  # Android client raised local notification right before posting alert event
                dedup_key=f"{device_id}:{req.packageName}:{normalized_date}:{resolved_limit}:{req.alertType}",
            )
        except Exception:
            pass
        return doc

    async def get_user_usage(self, user_id: str) -> List[dict]:
        coll = db_manager.get_collection("usage_records")
        cursor = coll.find({"userId": user_id}, sort=[("date", -1)])
        docs = await cursor.to_list(length=None)
        for d in docs:
            d["id"] = d.get("id", str(d.get("_id")))
            if "source" not in d:
                d["source"] = "manual"
            if "appName" not in d:
                d["appName"] = d.get("platform") or "App"
        return docs

    async def delete_usage(self, user_id: str, record_id: str) -> bool:
        coll = db_manager.get_collection("usage_records")
        res = await coll.delete_one({"_id": record_id, "userId": user_id})
        if not res:
            res = await coll.delete_one({"id": record_id, "userId": user_id})
        return bool(res)

    # -------------------------------------------------------------
    # Android Mobile Sync & Deduplication
    # -------------------------------------------------------------
    async def sync_android_usage(self, user_id: str, req: MobileSyncRequest) -> dict:
        dev_coll = db_manager.get_collection("mobile_devices")
        now_utc = datetime.now(timezone.utc).isoformat()

        # Determine device timezone from request or records
        req_tz = req.timezone
        if not req_tz:
            for r in req.records:
                if r.timezone:
                    req_tz = r.timezone
                    break

        fallback_local_date, resolved_tz = await self.resolve_user_local_date(user_id, tz_name=req_tz)

        collection_ts = (
            (req.diagnostics or {}).get("collectionTimestamp")
            if isinstance(req.diagnostics, dict)
            else None
        ) or req.syncTimestamp or now_utc

        existing_dev = await dev_coll.find_one({"userId": user_id, "deviceId": req.deviceId})
        if existing_dev:
            dev_update = {
                "lastActive": now_utc,
                "lastUploadTime": now_utc,
                "lastCollectionTime": collection_ts,
                "lastSyncError": None,
                "status": "connected",
                "deviceModel": req.deviceModel or existing_dev.get("deviceModel", "Android Device"),
            }
            if req.diagnostics is not None:
                dev_update["diagnosticsSummary"] = req.diagnostics
            if req_tz and _get_valid_zoneinfo(req_tz):
                dev_update["timezone"] = req_tz
            await dev_coll.update_one({"userId": user_id, "deviceId": req.deviceId}, {"$set": dev_update})
        else:
            await dev_coll.insert_one({
                "_id": str(uuid.uuid4()),
                "userId": user_id,
                "deviceId": req.deviceId,
                "deviceModel": req.deviceModel or "Android Device",
                "osVersion": "Android",
                "appVersion": "1.0.0",
                "timezone": req_tz if _get_valid_zoneinfo(req_tz) else resolved_tz,
                "lastActive": now_utc,
                "lastUploadTime": now_utc,
                "lastCollectionTime": collection_ts,
                "lastFailedSyncTime": None,
                "lastSyncError": None,
                "diagnosticsSummary": req.diagnostics,
                "status": "connected",
                "createdAt": now_utc,
            })

        usage_coll = db_manager.get_collection("usage_records")
        synced_count = 0

        for r in req.records:
            duration_secs = (
                int(r.usageDurationSeconds)
                if r.usageDurationSeconds is not None and r.usageDurationSeconds >= 0
                else int(r.durationMinutes * 60)
            )
            duration_mins = (
                _format_rounded_minutes(duration_secs)
                if r.usageDurationSeconds is not None
                else int(r.durationMinutes)
            )
            tz = r.timezone or req_tz or resolved_tz
            rec_local_date, _ = await self.resolve_user_local_date(user_id, tz_name=tz)
            record_date = _normalize_date_str(r.date or req.localDate, rec_local_date or fallback_local_date)

            # Deterministic idempotent key query: userId + deviceId + packageName + date
            query = {
                "userId": user_id,
                "deviceId": req.deviceId,
                "date": record_date,
                "packageName": r.packageName,
            }
            existing = await usage_coll.find_one(query)
            if not existing:
                # Check legacy records synced before deviceId was indexed in key
                existing = await usage_coll.find_one({
                    "userId": user_id,
                    "date": record_date,
                    "packageName": r.packageName,
                    "source": "android",
                })

            if existing:
                await usage_coll.update_one(
                    {"_id": existing["_id"]},
                    {"$set": {
                        "platform": r.appName,
                        "appName": r.appName,
                        "durationMinutes": duration_mins,
                        "durationSeconds": duration_secs,
                        "usage_duration_seconds": duration_secs,
                        "sessions": max(r.sessions, existing.get("sessions", 1)),
                        "deviceId": req.deviceId,
                        "source": "android",
                        "data_source": "android",
                        "syncStatus": "synced",
                        "timezone": tz,
                        "syncTimestampUtc": req.syncTimestamp or now_utc,
                        "lastSyncedAt": now_utc,
                        "updatedAt": now_utc,
                    }}
                )
            else:
                doc_id = str(uuid.uuid4())
                await usage_coll.insert_one({
                    "_id": doc_id,
                    "id": doc_id,
                    "userId": user_id,
                    "date": record_date,
                    "platform": r.appName,
                    "appName": r.appName,
                    "packageName": r.packageName,
                    "durationMinutes": duration_mins,
                    "durationSeconds": duration_secs,
                    "usage_duration_seconds": duration_secs,
                    "sessions": r.sessions,
                    "purpose": "Mobile App Usage",
                    "notes": "Synchronized from Android UsageStatsManager",
                    "source": "android",
                    "data_source": "android",
                    "syncStatus": "synced",
                    "timezone": tz,
                    "deviceId": req.deviceId,
                    "syncTimestampUtc": req.syncTimestamp or now_utc,
                    "lastSyncedAt": now_utc,
                    "createdAt": now_utc,
                    "updatedAt": now_utc,
                })
            synced_count += 1

        # Check enabled per-app limits for today's synced records (both 80% warning and 100% exceeded)
        try:
            limits = await self.get_app_limits(user_id)
            enabled_limits = {
                lim["packageName"]: lim
                for lim in limits
                if lim.get("enabled", True) and int(lim.get("dailyLimitMinutes", 0)) > 0
            }
            alerts_coll = db_manager.get_collection("usage_alert_events")
            for r in req.records:
                lim = enabled_limits.get(r.packageName)
                if not lim:
                    continue
                tz = r.timezone or req_tz or resolved_tz
                rec_local_date, _ = await self.resolve_user_local_date(user_id, tz_name=tz)
                target_today = rec_local_date or fallback_local_date
                record_date = _normalize_date_str(r.date or req.localDate, target_today)
                if record_date != target_today:
                    continue

                limit_mins = int(lim["dailyLimitMinutes"])
                limit_secs = limit_mins * 60
                duration_secs = (
                    int(r.usageDurationSeconds)
                    if r.usageDurationSeconds is not None and r.usageDurationSeconds >= 0
                    else int(r.durationMinutes * 60)
                )
                duration_mins = _format_rounded_minutes(duration_secs)

                thresholds = []
                if duration_secs >= int(limit_secs * 0.8) and duration_secs < limit_secs:
                    thresholds.append(("warning_80", f"{r.appName}: 80% Daily Limit Reached", f"You have used {r.appName} for {duration_mins} min out of your {limit_mins} min daily limit.", "screen_time_alert"))
                if duration_secs >= limit_secs:
                    thresholds.append(("exceeded_100", f"Daily Limit Exceeded: {r.appName}", f"You have reached {duration_mins} min on {r.appName} (daily limit: {limit_mins} min). Consider taking a break.", "app_limit_alert"))

                for alert_type, notif_title, notif_body, notif_cat in thresholds:
                    existing_alert = await alerts_coll.find_one({
                        "userId": user_id,
                        "deviceId": req.deviceId,
                        "packageName": r.packageName,
                        "date": record_date,
                        "alertType": alert_type,
                        "dailyLimitMinutes": limit_mins,
                    })
                    if not existing_alert:
                        alert_id = str(uuid.uuid4())
                        await alerts_coll.insert_one({
                            "_id": alert_id,
                            "id": alert_id,
                            "userId": user_id,
                            "deviceId": req.deviceId,
                            "packageName": r.packageName,
                            "appName": r.appName,
                            "alertType": alert_type,
                            "durationMinutes": duration_mins,
                            "dailyLimitMinutes": limit_mins,
                            "date": record_date,
                            "alertTimestamp": now_utc,
                            "alertStatus": "triggered",
                            "createdAt": now_utc,
                        })
                        await notification_service.send_notification(
                            user_id=user_id,
                            title=notif_title,
                            body=notif_body,
                            notif_type=notif_cat,
                            data={
                                "packageName": r.packageName,
                                "appName": r.appName,
                                "durationMinutes": duration_mins,
                                "dailyLimitMinutes": limit_mins,
                                "alertType": alert_type,
                                "date": record_date,
                            },
                            device_id=req.deviceId,
                            send_push=True,
                            dedup_key=f"{req.deviceId}:{r.packageName}:{record_date}:{limit_mins}:{alert_type}",
                        )
        except Exception:
            pass

        return {
            "success": True,
            "syncedCount": synced_count,
            "message": f"Successfully synchronized {synced_count} application usage records.",
        }

    # -------------------------------------------------------------
    # Devices Management (Disconnection NEVER deletes historical usage)
    # -------------------------------------------------------------
    async def get_user_devices(self, user_id: str, include_disconnected: bool = False) -> List[dict]:
        dev_coll = db_manager.get_collection("mobile_devices")
        query: dict = {"userId": user_id}
        if not include_disconnected:
            query["status"] = {"$ne": "disconnected"}
        cursor = dev_coll.find(query, sort=[("lastActive", -1)])
        docs = await cursor.to_list(length=None)
        for d in docs:
            d["id"] = d.get("id", str(d.get("_id")))
        return docs

    async def register_device(self, user_id: str, req: DeviceRegisterRequest) -> dict:
        dev_coll = db_manager.get_collection("mobile_devices")
        now_utc = datetime.now(timezone.utc).isoformat()
        existing = await dev_coll.find_one({"userId": user_id, "deviceId": req.deviceId})
        valid_tz = req.timezone if _get_valid_zoneinfo(req.timezone) else None

        if existing:
            upd = {
                "deviceModel": req.deviceModel,
                "osVersion": req.osVersion,
                "appVersion": req.appVersion,
                "lastActive": now_utc,
                "status": "connected",
            }
            if valid_tz:
                upd["timezone"] = valid_tz
            await dev_coll.update_one({"_id": existing["_id"]}, {"$set": upd})
            existing.update(upd)
            existing["id"] = existing.get("id", str(existing.get("_id")))
            return existing
        else:
            doc_id = str(uuid.uuid4())
            new_dev = {
                "_id": doc_id,
                "id": doc_id,
                "userId": user_id,
                "deviceId": req.deviceId,
                "deviceModel": req.deviceModel,
                "osVersion": req.osVersion,
                "appVersion": req.appVersion,
                "timezone": valid_tz,
                "lastActive": now_utc,
                "status": "connected",
                "createdAt": now_utc,
            }
            await dev_coll.insert_one(new_dev)
            try:
                await notification_service.send_notification(
                    user_id=user_id,
                    title="Android Device Connected",
                    body=f"{req.deviceModel} is now paired with your RESILIFY account for automatic screen-time sync.",
                    notif_type="device_pairing",
                    data={"deviceId": req.deviceId, "deviceModel": req.deviceModel},
                    device_id=req.deviceId,
                )
            except Exception:
                pass
            return new_dev

    async def disconnect_device(self, user_id: str, device_id: str) -> bool:
        dev_coll = db_manager.get_collection("mobile_devices")
        now_utc = datetime.now(timezone.utc).isoformat()
        res = await dev_coll.update_one(
            {"userId": user_id, "deviceId": device_id},
            {"$set": {"status": "disconnected", "disconnectedAt": now_utc}},
        )
        # Deactivate FCM push tokens bound to this disconnected device without deleting usage history
        fcm_coll = db_manager.get_collection("fcm_tokens")
        await fcm_coll.update_many(
            {"userId": user_id, "deviceId": device_id},
            {"$set": {"active": False, "updatedAt": now_utc}},
        )
        if res:
            try:
                await notification_service.send_notification(
                    user_id=user_id,
                    title="Android Device Disconnected",
                    body="A paired Android device was disconnected. Your historical usage records remain preserved.",
                    notif_type="device_pairing",
                    data={"deviceId": device_id},
                    send_push=False,
                )
            except Exception:
                pass
        return bool(res)

    # -------------------------------------------------------------
    # Per-App Limits Management
    # -------------------------------------------------------------
    async def get_app_limits(self, user_id: str) -> List[dict]:
        coll = db_manager.get_collection("app_usage_limits")
        cursor = coll.find({"userId": user_id}, sort=[("appName", 1)])
        docs = await cursor.to_list(length=None)

        if not docs:
            now_utc = datetime.now(timezone.utc).isoformat()
            seeded = []
            for default_limit in DEFAULT_APP_LIMITS:
                doc_id = str(uuid.uuid4())
                limit_doc = {
                    "_id": doc_id,
                    "id": doc_id,
                    "userId": user_id,
                    "packageName": default_limit["packageName"],
                    "appName": default_limit["appName"],
                    "dailyLimitMinutes": default_limit["dailyLimitMinutes"],
                    "enabled": True,
                    "createdAt": now_utc,
                    "updatedAt": now_utc,
                }
                await coll.insert_one(limit_doc)
                seeded.append(limit_doc)
            return seeded

        for d in docs:
            d["id"] = d.get("id", str(d.get("_id")))
        return docs

    async def set_app_limit(self, user_id: str, req: AppLimitCreate) -> dict:
        coll = db_manager.get_collection("app_usage_limits")
        now_utc = datetime.now(timezone.utc).isoformat()
        existing = await coll.find_one({"userId": user_id, "packageName": req.packageName})

        if existing:
            await coll.update_one(
                {"_id": existing["_id"]},
                {"$set": {
                    "appName": req.appName,
                    "dailyLimitMinutes": req.dailyLimitMinutes,
                    "enabled": req.enabled,
                    "updatedAt": now_utc,
                }}
            )
            existing.update({
                "appName": req.appName,
                "dailyLimitMinutes": req.dailyLimitMinutes,
                "enabled": req.enabled,
                "updatedAt": now_utc,
            })
            existing["id"] = existing.get("id", str(existing.get("_id")))
            return existing
        else:
            doc_id = str(uuid.uuid4())
            new_limit = {
                "_id": doc_id,
                "id": doc_id,
                "userId": user_id,
                "packageName": req.packageName,
                "appName": req.appName,
                "dailyLimitMinutes": req.dailyLimitMinutes,
                "enabled": req.enabled,
                "createdAt": now_utc,
                "updatedAt": now_utc,
            }
            await coll.insert_one(new_limit)
            return new_limit

    async def update_app_limit(self, user_id: str, limit_id: str, req: AppLimitUpdate) -> Optional[dict]:
        coll = db_manager.get_collection("app_usage_limits")
        now_utc = datetime.now(timezone.utc).isoformat()
        doc = await coll.find_one({"userId": user_id, "_id": limit_id})
        if not doc:
            doc = await coll.find_one({"userId": user_id, "id": limit_id})
        if not doc:
            return None

        update_set: Dict[str, Any] = {"updatedAt": now_utc}
        if req.dailyLimitMinutes is not None:
            update_set["dailyLimitMinutes"] = req.dailyLimitMinutes
        if req.enabled is not None:
            update_set["enabled"] = req.enabled

        await coll.update_one({"_id": doc["_id"]}, {"$set": update_set})
        doc.update(update_set)
        doc["id"] = doc.get("id", str(doc.get("_id")))
        return doc

    async def delete_app_limit(self, user_id: str, limit_id: str) -> bool:
        coll = db_manager.get_collection("app_usage_limits")
        res = await coll.delete_one({"userId": user_id, "_id": limit_id})
        if not res:
            res = await coll.delete_one({"userId": user_id, "id": limit_id})
        return bool(res)

    # -------------------------------------------------------------
    # Usage Alert Events (Deduplicated)
    # -------------------------------------------------------------
    async def log_alert_event(self, user_id: str, req: UsageAlertEventCreate) -> dict:
        coll = db_manager.get_collection("usage_alert_events")
        resolved_limit = req.dailyLimitMinutes if req.dailyLimitMinutes is not None else (req.limitMinutes or 60)
        device_id = req.deviceId or "unknown"
        today_str, _ = await self.resolve_user_local_date(user_id)
        normalized_date = _normalize_date_str(req.date, today_str)

        # Deduplicate by authenticated user + device + package + local date + alertType + dailyLimitMinutes
        query = {
            "userId": user_id,
            "deviceId": device_id,
            "packageName": req.packageName,
            "date": normalized_date,
            "alertType": req.alertType,
            "dailyLimitMinutes": resolved_limit,
        }
        existing = await coll.find_one(query)
        if existing:
            existing["id"] = existing.get("id", str(existing.get("_id")))
            existing.setdefault("deviceId", device_id)
            existing.setdefault("alertTimestamp", existing.get("createdAt"))
            existing.setdefault("alertStatus", "triggered")
            return existing

        now_utc = datetime.now(timezone.utc).isoformat()
        alert_ts = req.alertTimestamp or now_utc
        doc_id = str(uuid.uuid4())
        doc = {
            "_id": doc_id,
            "id": doc_id,
            "userId": user_id,
            "deviceId": device_id,
            "packageName": req.packageName,
            "appName": req.appName,
            "alertType": req.alertType,
            "durationMinutes": req.durationMinutes,
            "dailyLimitMinutes": resolved_limit,
            "date": normalized_date,
            "alertTimestamp": alert_ts,
            "alertStatus": req.alertStatus or "triggered",
            "createdAt": now_utc,
        }
        await coll.insert_one(doc)
        try:
            is_warning = req.alertType == "warning_80"
            title = (
                f"{req.appName}: 80% Daily Limit Reached"
                if is_warning
                else f"Daily Limit Exceeded: {req.appName}"
            )
            body = (
                f"You have used {req.appName} for {req.durationMinutes} min out of your {resolved_limit} min daily limit."
            )
            await notification_service.send_notification(
                user_id=user_id,
                title=title,
                body=body,
                notif_type="app_limit_alert" if not is_warning else "screen_time_alert",
                data={
                    "packageName": req.packageName,
                    "appName": req.appName,
                    "durationMinutes": req.durationMinutes,
                    "dailyLimitMinutes": resolved_limit,
                    "alertType": req.alertType,
                    "date": normalized_date,
                },
                device_id=device_id if device_id != "unknown" else None,
                send_push=False,  # Android client raised local notification right before posting alert event
                dedup_key=f"{device_id}:{req.packageName}:{normalized_date}:{resolved_limit}:{req.alertType}",
            )
        except Exception:
            pass
        return doc

    async def get_user_alerts(self, user_id: str, limit: int = 100) -> List[dict]:
        coll = db_manager.get_collection("usage_alert_events")
        cursor = coll.find({"userId": user_id}, sort=[("createdAt", -1)], limit=limit)
        docs = await cursor.to_list(length=limit)
        for d in docs:
            d["id"] = d.get("id", str(d.get("_id")))
            d.setdefault("deviceId", "unknown")
            d.setdefault("alertTimestamp", d.get("createdAt", ""))
            d.setdefault("alertStatus", "triggered")
        return docs

    # -------------------------------------------------------------
    # Present Calendar-Day Tracking Status & History
    # -------------------------------------------------------------
    async def get_mobile_status(self, user_id: str, tz_name: Optional[str] = None) -> dict:
        devices = await self.get_user_devices(user_id)
        limits = await self.get_app_limits(user_id)
        today_str, resolved_tz = await self.resolve_user_local_date(user_id, tz_name=tz_name, devices=devices)

        coll = db_manager.get_collection("usage_records")
        cursor = coll.find({"userId": user_id, "date": today_str})
        raw_today = await cursor.to_list(length=None)

        # Deduplicate per package/platform using exact seconds so short sessions & seconds are preserved cleanly
        dedup_map: Dict[str, dict] = {}
        for r in raw_today:
            r["id"] = r.get("id", str(r.get("_id")))
            app_n = r.get("appName") or r.get("platform") or "App"
            r["appName"] = app_n
            r["platform"] = app_n
            secs = _record_seconds(r)
            r["usage_duration_seconds"] = secs
            r["durationSeconds"] = secs
            r["durationMinutes"] = _format_rounded_minutes(secs)
            key = (r.get("packageName") or app_n).lower()
            prev = dedup_map.get(key)
            if prev is None or secs > _record_seconds(prev):
                dedup_map[key] = r

        today_records = sorted(
            dedup_map.values(),
            key=lambda x: (_record_seconds(x), x.get("durationMinutes", 0)),
            reverse=True,
        )

        today_total_seconds = sum(_record_seconds(r) for r in today_records)
        today_total_minutes = _format_rounded_minutes(today_total_seconds)

        limits_map = {l["packageName"]: l["dailyLimitMinutes"] for l in limits if l.get("enabled", True)}
        limits_name_map = {l.get("appName", "").lower(): l["dailyLimitMinutes"] for l in limits if l.get("enabled", True)}

        exceeded_count = 0
        for r in today_records:
            pkg = r.get("packageName")
            name = (r.get("appName") or r.get("platform") or "").lower()
            limit = limits_map.get(pkg) or limits_name_map.get(name)
            if limit and _record_seconds(r) >= (int(limit) * 60):
                exceeded_count += 1

        primary_dev = devices[0] if devices else None
        last_sync = (primary_dev.get("lastUploadTime") or primary_dev.get("lastActive")) if primary_dev else None
        last_collection = primary_dev.get("lastCollectionTime") if primary_dev else None
        last_failed = primary_dev.get("lastFailedSyncTime") if primary_dev else None
        last_error = primary_dev.get("lastSyncError") if primary_dev else None
        diag_summary = primary_dev.get("diagnosticsSummary") if primary_dev else None

        all_user_records = await self.get_user_usage(user_id)
        tracked_pkgs = set(r.get("packageName") or r.get("platform") for r in all_user_records)

        return {
            "isConnected": len(devices) > 0,
            "connectedDevicesCount": len(devices),
            "devices": devices,
            "lastSyncTime": last_sync,
            "lastSyncTimestamp": last_sync,
            "lastCollectionTime": last_collection,
            "lastFailedSyncTime": last_failed,
            "lastSyncError": last_error,
            "pendingOfflineCount": 0,
            "diagnosticsSummary": diag_summary,
            "currentDate": today_str,
            "timezone": resolved_tz,
            "totalTrackedApps": len(tracked_pkgs),
            "trackedAppsTodayCount": len(today_records),
            "todayTotalMinutes": today_total_minutes,
            "todayTotalSeconds": today_total_seconds,
            "totalTodayMinutes": today_total_minutes,
            "exceededLimitsCount": exceeded_count,
            "recentRecords": today_records,
        }

    async def get_mobile_history(
        self,
        user_id: str,
        days: int = 30,
        range_type: str = "today",
        tz_name: Optional[str] = None,
        specific_date: Optional[str] = None,
    ) -> dict:
        today_str, resolved_tz = await self.resolve_user_local_date(user_id, tz_name=tz_name)
        today = date.fromisoformat(today_str)

        if specific_date:
            target = date.fromisoformat(_normalize_date_str(specific_date, today_str))
            start_date = target
            end_date = target
        elif range_type == "today":
            start_date = today
            end_date = today
        elif range_type == "yesterday":
            start_date = today - timedelta(days=1)
            end_date = today - timedelta(days=1)
        elif range_type == "week":
            start_date = today - timedelta(days=6)
            end_date = today
        else:
            start_date = today - timedelta(days=max((days or 30) - 1, 0))
            end_date = today

        start_str = start_date.isoformat()
        end_str = end_date.isoformat()

        all_user_records = await self.get_user_usage(user_id)
        records = [r for r in all_user_records if start_str <= r.get("date", "") <= end_str]
        limits = await self.get_app_limits(user_id)
        limits_map = {l["packageName"]: l for l in limits}
        limits_name_map = {l["appName"].lower(): l for l in limits}

        # Deduplicate per (date, package/app) keeping max durationSeconds
        dedup_daily_app: Dict[Tuple[str, str], dict] = {}
        for r in records:
            d_str = r.get("date", "")
            key_app = (r.get("packageName") or r.get("appName") or r.get("platform") or "App").lower()
            prev = dedup_daily_app.get((d_str, key_app))
            if prev is None or _record_seconds(r) > _record_seconds(prev):
                dedup_daily_app[(d_str, key_app)] = r

        enriched_records = []
        app_secs_map: Dict[str, int] = {}
        daily_secs_map: Dict[str, int] = {}

        for r in dedup_daily_app.values():
            r["id"] = r.get("id", str(r.get("_id")))
            pkg = r.get("packageName")
            app_name = r.get("appName") or r.get("platform") or "App"
            secs = _record_seconds(r)
            duration = _format_rounded_minutes(secs)
            d_str = r.get("date")

            limit_obj = limits_map.get(pkg) or limits_name_map.get(app_name.lower())
            limit_mins = limit_obj["dailyLimitMinutes"] if limit_obj else None
            is_exceeded = bool(limit_mins and secs >= (limit_mins * 60))
            remaining_mins = max(0, limit_mins - duration) if limit_mins else None

            enriched_records.append({
                **r,
                "appName": app_name,
                "durationSeconds": secs,
                "usage_duration_seconds": secs,
                "durationMinutes": duration,
                "dailyLimitMinutes": limit_mins,
                "remainingMinutes": remaining_mins,
                "isExceeded": is_exceeded,
                "limitEnabled": limit_obj.get("enabled", True) if limit_obj else False,
            })

            app_secs_map[app_name] = app_secs_map.get(app_name, 0) + secs
            daily_secs_map[d_str] = daily_secs_map.get(d_str, 0) + secs

        total_secs = sum(_record_seconds(r) for r in enriched_records)
        total_mins = _format_rounded_minutes(total_secs)

        app_breakdown = [
            {"appName": k, "durationSeconds": v, "durationMinutes": _format_rounded_minutes(v)}
            for k, v in sorted(app_secs_map.items(), key=lambda x: x[1], reverse=True)
        ]

        daily_breakdown = [
            {"date": k, "durationSeconds": v, "durationMinutes": _format_rounded_minutes(v)}
            for k, v in sorted(daily_secs_map.items(), key=lambda x: x[0])
        ]

        return {
            "range": range_type,
            "currentDate": today_str,
            "startDate": start_str,
            "endDate": end_str,
            "timezone": resolved_tz,
            "totalSeconds": total_secs,
            "totalMinutes": total_mins,
            "dailyBreakdown": daily_breakdown,
            "appBreakdown": app_breakdown,
            "records": enriched_records,
        }

    # -------------------------------------------------------------
    # Integrated Summary & Analytics
    # -------------------------------------------------------------
    async def get_usage_summary(self, user_id: str, tz_name: Optional[str] = None) -> dict:
        today_str, resolved_tz = await self.resolve_user_local_date(user_id, tz_name=tz_name)
        records = await self.get_user_usage(user_id)
        if not records:
            return {
                "currentDate": today_str,
                "timezone": resolved_tz,
                "todayMinutes": 0,
                "todayHours": 0.0,
                "totalHours": 0.0,
                "weeklyAverageHours": 0.0,
                "mostUsedPlatform": "None",
                "platformDistribution": [],
                "purposeDistribution": [],
            }

        daily_app_secs_map: Dict[str, Dict[str, int]] = {}
        purposes: Dict[str, int] = {}

        for r in records:
            d = r.get("date", today_str)
            p = r.get("appName") or r.get("platform") or "Other"
            secs = _record_seconds(r)
            if d not in daily_app_secs_map:
                daily_app_secs_map[d] = {}
            daily_app_secs_map[d][p] = max(daily_app_secs_map[d].get(p, 0), secs)

            pur = r.get("purpose", "General")
            purposes[pur] = purposes.get(pur, 0) + secs

        platforms_secs: Dict[str, int] = {}
        total_seconds = 0
        for d, app_dict in daily_app_secs_map.items():
            for p, secs in app_dict.items():
                platforms_secs[p] = platforms_secs.get(p, 0) + secs
                total_seconds += secs

        today_seconds = sum(daily_app_secs_map.get(today_str, {}).values())
        today_minutes = _format_rounded_minutes(today_seconds)
        total_minutes = _format_rounded_minutes(total_seconds)
        total_hours = round(total_seconds / 3600.0, 1)
        most_used = max(platforms_secs.items(), key=lambda x: x[1])[0] if platforms_secs else "None"
        unique_days = len(daily_app_secs_map)
        daily_avg = round(total_hours / max(unique_days, 1), 1)

        platform_dist = [
            {"name": k, "value": round((v / max(total_seconds, 1)) * 100, 1)}
            for k, v in sorted(platforms_secs.items(), key=lambda x: x[1], reverse=True)
        ]

        purpose_dist = [
            {"name": k, "value": round((v / max(total_seconds, 1)) * 100, 1)}
            for k, v in purposes.items()
        ]

        return {
            "currentDate": today_str,
            "timezone": resolved_tz,
            "todaySeconds": today_seconds,
            "todayMinutes": today_minutes,
            "todayHours": round(today_seconds / 3600.0, 2),
            "totalSeconds": total_seconds,
            "totalMinutes": total_minutes,
            "totalHours": total_hours,
            "weeklyAverageHours": daily_avg,
            "mostUsedPlatform": most_used,
            "platformDistribution": platform_dist,
            "purposeDistribution": purpose_dist,
        }

    async def generate_pairing_code(self, user_id: str) -> dict:
        code = str(secrets.randbelow(900000) + 100000)
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        PAIRING_CODES[code] = {
            "userId": user_id,
            "expiresAt": expires_at,
        }
        return {
            "pairingCode": code,
            "expiresInMinutes": 10,
            "expiresAt": expires_at.isoformat(),
        }

    async def pair_device_with_code(self, code: str, device_id: str, device_model: str) -> Optional[dict]:
        entry = PAIRING_CODES.get(code.strip())
        if not entry:
            return None
        if datetime.utcnow() > entry["expiresAt"]:
            del PAIRING_CODES[code.strip()]
            return None

        user_id = entry["userId"]
        users_coll = db_manager.get_collection("users")
        user = await users_coll.find_one({"_id": user_id})
        if not user:
            user = await users_coll.find_one({"id": user_id})
        if not user:
            return None

        await self.register_device(user_id, DeviceRegisterRequest(
            deviceId=device_id,
            deviceModel=device_model,
            osVersion="Android",
            appVersion="1.0.0",
        ))

        from backend.app.core.security import create_access_token
        from backend.app.services.auth_service import normalize_user_role, resolve_user_location
        real_user_id = str(user.get("_id") or user.get("id", user_id))
        resolved_role = normalize_user_role(user.get("role"))
        access_token = create_access_token(data={
            "sub": real_user_id,
            "email": user.get("email"),
            "role": resolved_role,
            "tv": int(user.get("tokenVersion", 1)),
        })

        user_clean = {
            "id": real_user_id,
            "name": user.get("name", "User"),
            "email": user["email"],
            "location": resolve_user_location(user),
            "role": resolved_role,
        }

        del PAIRING_CODES[code.strip()]

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user_clean,
        }

    async def delete_mobile_data(self, user_id: str) -> int:
        coll = db_manager.get_collection("usage_records")
        deleted = await coll.delete_many({"userId": user_id, "source": "android"})
        return deleted

    async def get_daily_summary(
        self,
        user_id: str,
        target_date: Optional[str] = None,
        tz_name: Optional[str] = None,
    ) -> dict:
        today_str, _ = await self.resolve_user_local_date(user_id, tz_name=tz_name)
        d_str = _normalize_date_str(target_date, today_str)
        coll = db_manager.get_collection("usage_records")
        cursor = coll.find({"userId": user_id, "date": d_str})
        records = await cursor.to_list(length=None)

        total_secs = sum(_record_seconds(r) for r in records)
        total_mins = _format_rounded_minutes(total_secs)

        apps = [
            {
                "packageName": r.get("packageName") or "unknown",
                "appName": r.get("appName") or r.get("platform") or "App",
                "durationMinutes": _format_rounded_minutes(_record_seconds(r)),
                "durationSeconds": _record_seconds(r),
                "sessions": r.get("sessions", 1),
            }
            for r in records
        ]

        return {
            "date": d_str,
            "totalMinutes": total_mins,
            "totalSeconds": total_secs,
            "appsCount": len(apps),
            "apps": apps,
        }

    async def get_historical_analytics(
        self,
        user_id: str,
        days: int = 7,
        tz_name: Optional[str] = None,
    ) -> dict:
        """
        Compute real MongoDB-backed analytics over the requested calendar day window
        (7 days or 30 days) with zero hardcoded mock numbers.
        """
        today_str, resolved_tz = await self.resolve_user_local_date(user_id, tz_name=tz_name)
        today = date.fromisoformat(today_str)
        start_date = today - timedelta(days=max(days - 1, 0))
        start_str = start_date.isoformat()

        all_usage = await self.get_user_usage(user_id)
        in_range = [r for r in all_usage if start_str <= r.get("date", "") <= today_str]

        # Deduplicate per (date, package/app) keeping max exact seconds
        dedup: Dict[Tuple[str, str], dict] = {}
        for r in in_range:
            d_str = r.get("date", "")
            key_app = (r.get("packageName") or r.get("appName") or r.get("platform") or "Other").lower()
            prev = dedup.get((d_str, key_app))
            if prev is None or _record_seconds(r) > _record_seconds(prev):
                dedup[(d_str, key_app)] = r

        day_buckets: Dict[str, dict] = {}
        for i in range(days):
            d_obj = start_date + timedelta(days=i)
            d_iso = d_obj.isoformat()
            label = d_obj.strftime("%a" if days <= 7 else "%b %d")
            day_buckets[d_iso] = {
                "date": d_iso,
                "day": label,
                "study": 0.0,
                "entertainment": 0.0,
                "social": 0.0,
                "totalSeconds": 0,
                "totalMinutes": 0,
            }

        app_secs_totals: Dict[str, int] = {}
        for r in dedup.values():
            d_iso = r.get("date", "")
            secs = _record_seconds(r)
            hrs = secs / 3600.0
            purpose = (r.get("purpose") or "").lower()
            app_label = r.get("appName") or r.get("platform") or "App"
            app_secs_totals[app_label] = app_secs_totals.get(app_label, 0) + secs

            if d_iso in day_buckets:
                day_buckets[d_iso]["totalSeconds"] += secs
                if "study" in purpose or "academic" in purpose or "work" in purpose or "chatgpt" in app_label.lower() or "linkedin" in app_label.lower():
                    day_buckets[d_iso]["study"] += hrs
                elif "social" in purpose or "whatsapp" in app_label.lower() or "instagram" in app_label.lower() or "snapchat" in app_label.lower():
                    day_buckets[d_iso]["social"] += hrs
                else:
                    day_buckets[d_iso]["entertainment"] += hrs

        daily_series = [
            {
                "date": v["date"],
                "day": v["day"],
                "study": round(v["study"], 2),
                "entertainment": round(v["entertainment"], 2),
                "social": round(v["social"], 2),
                "totalHours": round(v["totalSeconds"] / 3600.0, 2),
                "totalSeconds": v["totalSeconds"],
                "totalMinutes": _format_rounded_minutes(v["totalSeconds"]),
            }
            for v in day_buckets.values()
        ]

        # Real Sentiment Distribution
        sent_coll = db_manager.get_collection("sentiment_analyses")
        sent_docs = await sent_coll.find({"userId": user_id}).to_list(length=None)
        sent_filtered = [s for s in sent_docs if (s.get("createdAt") or "")[:10] >= start_str or not s.get("createdAt")]
        s_total = len(sent_filtered)
        pos_cnt = sum(1 for s in sent_filtered if s.get("sentiment") == "positive")
        neu_cnt = sum(1 for s in sent_filtered if s.get("sentiment") == "neutral")
        neg_cnt = sum(1 for s in sent_filtered if s.get("sentiment") == "negative")
        sentiment_data = [
            {"name": "Positive", "count": pos_cnt, "value": round((pos_cnt / s_total) * 100, 1) if s_total else 0, "color": "#10b981"},
            {"name": "Neutral", "count": neu_cnt, "value": round((neu_cnt / s_total) * 100, 1) if s_total else 0, "color": "#f59e0b"},
            {"name": "Negative", "count": neg_cnt, "value": round((neg_cnt / s_total) * 100, 1) if s_total else 0, "color": "#ef4444"},
        ]

        # Real Cyberbullying Category Distribution
        cb_coll = db_manager.get_collection("cyberbullying_analyses")
        cb_docs = await cb_coll.find({"userId": user_id}).to_list(length=None)
        cb_filtered = [c for c in cb_docs if (c.get("createdAt") or "")[:10] >= start_str or not c.get("createdAt")]
        categories = [
            ("Non-bullying", "Non-bullying"),
            ("Insulting language", "Insulting"),
            ("Harassment", "Harassment"),
            ("Threatening language", "Threatening"),
            ("Hate-related language", "Hate-related"),
        ]
        cb_stats = [
            {
                "category": short_label,
                "count": sum(1 for c in cb_filtered if c.get("category") == full_name),
            }
            for full_name, short_label in categories
        ]

        top_apps = [
            {
                "appName": name,
                "durationSeconds": secs,
                "durationMinutes": _format_rounded_minutes(secs),
                "hours": round(secs / 3600.0, 2),
            }
            for name, secs in sorted(app_secs_totals.items(), key=lambda x: x[1], reverse=True)[:10]
        ]

        total_range_secs = sum(d["totalSeconds"] for d in daily_series)
        return {
            "days": days,
            "startDate": start_str,
            "endDate": today_str,
            "timezone": resolved_tz,
            "totalSeconds": total_range_secs,
            "totalMinutes": _format_rounded_minutes(total_range_secs),
            "dailyData": daily_series,
            "sentimentData": sentiment_data,
            "sentimentTotal": s_total,
            "cyberbullyingStats": cb_stats,
            "cyberbullyingTotal": len(cb_filtered),
            "topApps": top_apps,
        }


usage_service = UsageService()
