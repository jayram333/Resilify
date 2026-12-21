import json
import os
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx
from jose import jwt as jose_jwt

from backend.app.core.config import BACKEND_DIR, is_placeholder_value, settings
from backend.app.database.connection import db_manager

VALID_NOTIFICATION_TYPES = {
    "screen_time_alert",
    "daily_reminder",
    "app_limit_alert",
    "device_pairing",
    "account_security",
    "system",
}

NOTIFICATION_CHANNEL_MAP = {
    "screen_time_alert": "resilify_limit_alerts",
    "app_limit_alert": "resilify_limit_alerts",
    "daily_reminder": "resilify_daily_reminders",
    "device_pairing": "resilify_device_pairing",
    "account_security": "resilify_security_alerts",
    "system": "resilify_system_notifications",
}


class NotificationService:
    """
    Unified Notification Service powering both the RESILIFY Website Notification Center
    and native Android Push Notifications via Firebase Cloud Messaging (FCM).
    """

    def __init__(self) -> None:
        self._firebase_app = None
        self._firebase_init_attempted = False
        self._cached_sa_info: Optional[Dict[str, Any]] = None
        self._cached_access_token: Optional[str] = None
        self._cached_token_expiry: float = 0.0
        self._last_error_reason: Optional[str] = None
        self._last_dispatch_status: str = "idle"

    def _inspect_credentials_state(self) -> Dict[str, Any]:
        raw_json = (settings.FIREBASE_SERVICE_ACCOUNT_JSON or "").strip()
        cred_path = (settings.FIREBASE_CREDENTIALS_PATH or "").strip()
        sa_info = None
        source = "none"
        error_reason: Optional[str] = None

        if raw_json and not is_placeholder_value(raw_json):
            try:
                parsed = json.loads(raw_json)
                if isinstance(parsed, dict) and parsed.get("private_key") and parsed.get("client_email"):
                    sa_info = parsed
                    source = "env_json"
                else:
                    error_reason = "invalid_service_account"
            except json.JSONDecodeError:
                error_reason = "invalid_service_account"
        elif cred_path and not is_placeholder_value(cred_path):
            resolved = cred_path if os.path.isabs(cred_path) else str(BACKEND_DIR / cred_path)
            if os.path.isfile(resolved):
                try:
                    with open(resolved, "r", encoding="utf-8") as f:
                        parsed = json.load(f)
                    if isinstance(parsed, dict) and parsed.get("private_key") and parsed.get("client_email"):
                        sa_info = parsed
                        source = "file"
                    else:
                        error_reason = "invalid_service_account"
                except (OSError, json.JSONDecodeError):
                    error_reason = "invalid_service_account"
            else:
                error_reason = "firebase_credentials_missing"
        else:
            error_reason = "firebase_credentials_missing"

        project_id = ""
        if sa_info:
            project_id = (settings.FIREBASE_PROJECT_ID or sa_info.get("project_id") or "").strip()
            if not project_id:
                error_reason = "firebase_project_id_missing"
        elif (settings.FIREBASE_PROJECT_ID or "").strip() and not is_placeholder_value(settings.FIREBASE_PROJECT_ID):
            project_id = settings.FIREBASE_PROJECT_ID.strip()

        return {
            "saInfo": sa_info,
            "source": source,
            "projectIdConfigured": bool(project_id),
            "projectId": project_id or None,
            "errorReason": error_reason,
        }

    def _load_service_account_info(self) -> Optional[Dict[str, Any]]:
        if self._cached_sa_info is not None:
            return self._cached_sa_info
        state = self._inspect_credentials_state()
        if state["saInfo"]:
            self._cached_sa_info = state["saInfo"]
            return self._cached_sa_info
        if state["errorReason"]:
            self._last_error_reason = state["errorReason"]
        return None

    def is_fcm_configured(self) -> bool:
        return self._load_service_account_info() is not None

    def _get_firebase_admin_messaging(self):
        sa_info = self._load_service_account_info()
        if not sa_info:
            return None
        try:
            import firebase_admin
            from firebase_admin import credentials, messaging

            if not self._firebase_init_attempted:
                self._firebase_init_attempted = True
                if not firebase_admin._apps:
                    cred = credentials.Certificate(sa_info)
                    self._firebase_app = firebase_admin.initialize_app(cred)
                else:
                    self._firebase_app = firebase_admin.get_app()
            return messaging
        except ImportError:
            return None
        except Exception:
            return None

    async def _get_fcm_oauth_access_token(self, sa_info: Dict[str, Any]) -> Optional[str]:
        now = time.time()
        if self._cached_access_token and now < (self._cached_token_expiry - 60):
            return self._cached_access_token

        token_uri = sa_info.get("token_uri") or "https://oauth2.googleapis.com/token"
        claims = {
            "iss": sa_info["client_email"],
            "scope": "https://www.googleapis.com/auth/firebase.messaging",
            "aud": token_uri,
            "iat": int(now),
            "exp": int(now) + 3600,
        }
        assertion = jose_jwt.encode(claims, sa_info["private_key"], algorithm="RS256")
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                token_uri,
                data={
                    "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                    "assertion": assertion,
                },
            )
            if resp.status_code != 200:
                return None
            payload = resp.json()
            self._cached_access_token = payload.get("access_token")
            self._cached_token_expiry = now + float(payload.get("expires_in", 3600))
            return self._cached_access_token

    async def _send_single_fcm_push(
        self,
        fcm_token: str,
        title: str,
        body: str,
        notif_type: str,
        notif_id: str,
        extra_data: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Send a push message to one FCM token via firebase_admin (if installed)
        or direct FCM HTTP v1 API. Returns {ok: bool, invalidToken: bool, reason: str}.
        """
        channel_id = NOTIFICATION_CHANNEL_MAP.get(notif_type, "resilify_system_notifications")
        data_payload: Dict[str, str] = {
            "notificationId": notif_id,
            "type": notif_type,
            "title": title,
            "body": body,
            "channelId": channel_id,
            "deepLink": "resilify://usage" if notif_type in {"screen_time_alert", "app_limit_alert", "daily_reminder"} else "resilify://dashboard",
        }
        if extra_data:
            for k, v in extra_data.items():
                data_payload[str(k)] = str(v)

        # Path A: Official Firebase Admin SDK when installed
        messaging = self._get_firebase_admin_messaging()
        if messaging is not None:
            try:
                msg = messaging.Message(
                    notification=messaging.Notification(title=title, body=body),
                    data=data_payload,
                    android=messaging.AndroidConfig(
                        priority="high",
                        notification=messaging.AndroidNotification(
                            channel_id=channel_id,
                            click_action="RESILIFY_OPEN_NOTIFICATION",
                        ),
                    ),
                    token=fcm_token,
                )
                messaging.send(msg)
                return {"ok": True, "invalidToken": False, "reason": "sent_admin_sdk"}
            except Exception as exc:
                err_name = type(exc).__name__.upper()
                err_str = str(exc).upper()
                if "UNREGISTERED" in err_str or "NOT_FOUND" in err_str:
                    reason = "invalid_fcm_token"
                    is_invalid = True
                elif "SENDER_ID_MISMATCH" in err_str:
                    reason = "sender_id_mismatch"
                    is_invalid = True
                elif "INVALID_ARGUMENT" in err_str:
                    reason = "invalid_fcm_token"
                    is_invalid = True
                elif "PERMISSION_DENIED" in err_str or "UNAUTHENTICATED" in err_str:
                    reason = "permission_denied"
                    is_invalid = False
                else:
                    reason = f"fcm_dispatch_failed_{err_name}"
                    is_invalid = False
                self._last_error_reason = reason
                self._last_dispatch_status = "failed"
                return {"ok": False, "invalidToken": is_invalid, "reason": reason}

        # Path B: Direct FCM HTTP v1 REST API fallback using Service Account OAuth2
        cred_state = self._inspect_credentials_state()
        sa_info = cred_state["saInfo"]
        if not sa_info:
            self._last_error_reason = cred_state["errorReason"] or "firebase_credentials_missing"
            return {"ok": False, "invalidToken": False, "reason": self._last_error_reason}

        project_id = cred_state["projectId"] or ""
        if not project_id:
            self._last_error_reason = "firebase_project_id_missing"
            return {"ok": False, "invalidToken": False, "reason": "firebase_project_id_missing"}

        try:
            access_token = await self._get_fcm_oauth_access_token(sa_info)
            if not access_token:
                self._last_error_reason = "invalid_service_account"
                return {"ok": False, "invalidToken": False, "reason": "invalid_service_account"}

            url = f"https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"
            fcm_payload = {
                "message": {
                    "token": fcm_token,
                    "notification": {
                        "title": title,
                        "body": body,
                    },
                    "data": data_payload,
                    "android": {
                        "priority": "HIGH",
                        "notification": {
                            "channel_id": channel_id,
                            "click_action": "RESILIFY_OPEN_NOTIFICATION",
                        },
                    },
                }
            }
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Type": "application/json",
                    },
                    json=fcm_payload,
                )
            if 200 <= resp.status_code < 300:
                self._last_error_reason = None
                self._last_dispatch_status = "sent"
                return {"ok": True, "invalidToken": False, "reason": "sent_http_v1"}

            err_body = resp.text.upper()
            if "SENDER_ID_MISMATCH" in err_body:
                reason = "sender_id_mismatch"
                is_invalid = True
            elif any(m in err_body for m in ("UNREGISTERED", "NOT_FOUND", "REGISTRATION-TOKEN-NOT-REGISTERED", "INVALID_ARGUMENT")):
                reason = "invalid_fcm_token"
                is_invalid = resp.status_code in (400, 404)
            elif resp.status_code in (401, 403):
                reason = "permission_denied"
                is_invalid = False
            else:
                reason = f"http_{resp.status_code}"
                is_invalid = False
            self._last_error_reason = reason
            self._last_dispatch_status = "failed"
            return {"ok": False, "invalidToken": is_invalid, "reason": reason}
        except Exception:
            self._last_error_reason = "network_error"
            self._last_dispatch_status = "failed"
            return {"ok": False, "invalidToken": False, "reason": "network_error"}

    async def register_fcm_token(
        self,
        user_id: str,
        device_id: str,
        fcm_token: str,
        platform: str = "android",
    ) -> dict:
        now_iso = datetime.utcnow().isoformat()
        fcm_coll = db_manager.get_collection("fcm_tokens")

        # If this token was previously bound to a different user (account switching on same device),
        # deactivate old binding so notifications never leak across accounts.
        await fcm_coll.update_many(
            {"fcmToken": fcm_token, "userId": {"$ne": user_id}},
            {"$set": {"active": False, "invalidReason": "reassigned_to_another_user", "updatedAt": now_iso}},
        )

        # Upsert token bound to (userId, deviceId)
        await fcm_coll.update_one(
            {"userId": user_id, "deviceId": device_id},
            {
                "$set": {
                    "userId": user_id,
                    "deviceId": device_id,
                    "fcmToken": fcm_token,
                    "platform": platform or "android",
                    "active": True,
                    "invalidReason": None,
                    "updatedAt": now_iso,
                    "lastRegisteredAt": now_iso,
                },
                "$setOnInsert": {
                    "_id": str(uuid.uuid4()),
                    "createdAt": now_iso,
                },
            },
            upsert=True,
        )

        devices_coll = db_manager.get_collection("mobile_devices")
        await devices_coll.update_one(
            {"userId": user_id, "deviceId": device_id},
            {"$set": {"hasFcmToken": True, "fcmUpdatedAt": now_iso, "updatedAt": now_iso}},
        )

        return {
            "success": True,
            "deviceId": device_id,
            "platform": platform or "android",
            "fcmConfigured": self.is_fcm_configured(),
            "updatedAt": now_iso,
        }

    async def unregister_fcm_token(
        self,
        user_id: str,
        device_id: Optional[str] = None,
        fcm_token: Optional[str] = None,
    ) -> int:
        now_iso = datetime.utcnow().isoformat()
        fcm_coll = db_manager.get_collection("fcm_tokens")
        query: Dict[str, Any] = {"userId": user_id, "active": True}
        if device_id:
            query["deviceId"] = device_id
        if fcm_token:
            query["fcmToken"] = fcm_token

        cursor = fcm_coll.find(query)
        docs = await cursor.to_list(length=50)
        count = 0
        for doc in docs:
            await fcm_coll.update_one(
                {"_id": doc["_id"]},
                {"$set": {"active": False, "deactivatedAt": now_iso, "updatedAt": now_iso}},
            )
            count += 1

        if device_id:
            devices_coll = db_manager.get_collection("mobile_devices")
            await devices_coll.update_one(
                {"userId": user_id, "deviceId": device_id},
                {"$set": {"hasFcmToken": False, "updatedAt": now_iso}},
            )
        return count

    async def send_notification(
        self,
        user_id: str,
        title: str,
        body: str,
        notif_type: str = "system",
        data: Optional[Dict[str, Any]] = None,
        device_id: Optional[str] = None,
        send_push: bool = True,
        dedup_key: Optional[str] = None,
    ) -> dict:
        clean_type = notif_type if notif_type in VALID_NOTIFICATION_TYPES else "system"
        now_iso = datetime.utcnow().isoformat()
        notif_coll = db_manager.get_collection("notifications")

        if dedup_key:
            existing_notif = await notif_coll.find_one({"userId": user_id, "dedupKey": dedup_key})
            if existing_notif:
                return {
                    "id": str(existing_notif["_id"]),
                    "userId": user_id,
                    "deviceId": existing_notif.get("deviceId"),
                    "type": existing_notif.get("type", clean_type),
                    "title": existing_notif.get("title", title),
                    "body": existing_notif.get("body", body),
                    "data": existing_notif.get("data", {}),
                    "read": bool(existing_notif.get("read", False)),
                    "deliveryChannel": existing_notif.get("deliveryChannel", "website"),
                    "pushStatus": existing_notif.get("pushStatus", "deduplicated"),
                    "pushSentCount": int(existing_notif.get("pushSentCount", 0)),
                    "pushFailureCount": int(existing_notif.get("pushFailureCount", 0)),
                    "createdAt": existing_notif.get("createdAt"),
                }

        notif_id = str(uuid.uuid4())

        # Resolve active FCM tokens for the target user (and optionally specific device)
        fcm_coll = db_manager.get_collection("fcm_tokens")
        token_query: Dict[str, Any] = {"userId": user_id, "active": True}
        if device_id:
            token_query["deviceId"] = device_id

        cursor = fcm_coll.find(token_query)
        token_docs = await cursor.to_list(length=20)

        sent_count = 0
        failure_count = 0
        push_status = "website_only"

        if send_push:
            if not token_docs:
                push_status = "no_registered_devices"
            elif not self.is_fcm_configured():
                push_status = "fcm_not_configured"
            else:
                extra_str = {str(k): str(v) for k, v in (data or {}).items()}
                for td in token_docs:
                    token_val = td.get("fcmToken")
                    if not token_val:
                        continue
                    res = await self._send_single_fcm_push(
                        fcm_token=token_val,
                        title=title,
                        body=body,
                        notif_type=clean_type,
                        notif_id=notif_id,
                        extra_data=extra_str,
                    )
                    if res["ok"]:
                        sent_count += 1
                    else:
                        failure_count += 1
                        if res["invalidToken"]:
                            await fcm_coll.update_one(
                                {"_id": td["_id"]},
                                {
                                    "$set": {
                                        "active": False,
                                        "invalidReason": res["reason"],
                                        "updatedAt": now_iso,
                                    }
                                },
                            )
                if sent_count > 0 and failure_count == 0:
                    push_status = "sent"
                elif sent_count > 0:
                    push_status = "partial"
                else:
                    push_status = "failed"

        notif_doc = {
            "_id": notif_id,
            "userId": user_id,
            "deviceId": device_id,
            "type": clean_type,
            "title": title.strip()[:160],
            "body": body.strip()[:600],
            "data": data or {},
            "dedupKey": dedup_key,
            "read": False,
            "deliveryChannel": "website+fcm" if sent_count > 0 else "website",
            "pushStatus": push_status,
            "pushSentCount": sent_count,
            "pushFailureCount": failure_count,
            "createdAt": now_iso,
        }

        await notif_coll.insert_one(notif_doc)

        return {
            "id": notif_id,
            "userId": user_id,
            "deviceId": device_id,
            "type": clean_type,
            "title": notif_doc["title"],
            "body": notif_doc["body"],
            "data": notif_doc["data"],
            "read": False,
            "deliveryChannel": notif_doc["deliveryChannel"],
            "pushStatus": push_status,
            "pushSentCount": sent_count,
            "pushFailureCount": failure_count,
            "createdAt": now_iso,
        }

    async def get_user_notifications(self, user_id: str, limit: int = 50) -> dict:
        notif_coll = db_manager.get_collection("notifications")
        cursor = notif_coll.find({"userId": user_id}).sort("createdAt", -1).limit(limit)
        docs = await cursor.to_list(length=limit)

        notifications = [
            {
                "id": str(d["_id"]),
                "type": d.get("type", "system"),
                "title": d.get("title", "Notification"),
                "body": d.get("body", ""),
                "data": d.get("data", {}),
                "read": bool(d.get("read", False)),
                "deliveryChannel": d.get("deliveryChannel", "website"),
                "pushStatus": d.get("pushStatus", "website_only"),
                "createdAt": d.get("createdAt"),
            }
            for d in docs
        ]
        unread_count = await notif_coll.count_documents({"userId": user_id, "read": False})
        return {
            "notifications": notifications,
            "unreadCount": unread_count,
            "fcmConfigured": self.is_fcm_configured(),
        }

    async def mark_read(self, user_id: str, notif_id: str) -> bool:
        notif_coll = db_manager.get_collection("notifications")
        res = await notif_coll.update_one(
            {"_id": notif_id, "userId": user_id},
            {"$set": {"read": True, "readAt": datetime.utcnow().isoformat()}},
        )
        if isinstance(res, bool):
            return res
        return getattr(res, "matched_count", 0) > 0

    async def mark_all_read(self, user_id: str) -> int:
        notif_coll = db_manager.get_collection("notifications")
        now_iso = datetime.utcnow().isoformat()
        res = await notif_coll.update_many(
            {"userId": user_id, "read": False},
            {"$set": {"read": True, "readAt": now_iso}},
        )
        if isinstance(res, int):
            return res
        return int(getattr(res, "modified_count", 0))

    async def get_diagnostics(self, user_id: Optional[str] = None) -> dict:
        cred_state = self._inspect_credentials_state()
        try:
            import firebase_admin  # noqa: F401
            admin_sdk_available = True
        except ImportError:
            admin_sdk_available = False

        fcm_coll = db_manager.get_collection("fcm_tokens")
        notif_coll = db_manager.get_collection("notifications")
        token_query: Dict[str, Any] = {"active": True}
        if user_id:
            token_query["userId"] = user_id
        active_tokens_count = await fcm_coll.count_documents(token_query)

        notif_query: Dict[str, Any] = {"userId": user_id} if user_id else {}
        total_notifs = await notif_coll.count_documents(notif_query)

        return {
            "localAndroidNotifications": {
                "mechanism": "Android NotificationCompat + WorkManager (AppLimitMonitor)",
                "worksOffline": True,
                "independentOfFirebase": True,
            },
            "websiteNotifications": {
                "mechanism": "MongoDB notifications collection + live Navbar polling",
                "totalStoredNotifications": total_notifs,
            },
            "remoteFcmPush": {
                "configured": bool(cred_state["saInfo"] and cred_state["projectIdConfigured"]),
                "adminSdkAvailable": admin_sdk_available,
                "credentialsSource": cred_state["source"],
                "projectIdConfigured": cred_state["projectIdConfigured"],
                "activeDeviceTokensCount": active_tokens_count,
                "lastDispatchStatus": self._last_dispatch_status,
                "lastErrorReason": self._last_error_reason or cred_state["errorReason"],
                "androidGoogleServicesJsonNote": "Must be placed at android-app/app/google-services.json when enabling remote FCM.",
            },
        }


notification_service = NotificationService()
