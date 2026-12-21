import csv
import io
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from pydantic import BaseModel

from backend.app.database.connection import db_manager
from backend.app.services.auth_service import auth_service, normalize_user_role, resolve_user_location
from backend.app.services.recommendation_service import recommendation_service
from backend.app.services.usage_service import usage_service, _record_seconds, _format_rounded_minutes
from backend.app.services.wellbeing_service import wellbeing_service

router = APIRouter(prefix="/admin", tags=["Administrator Dashboard"])


class AccountStatusUpdate(BaseModel):
    accountStatus: str  # 'active' | 'inactive' | 'suspended'


async def _log_admin_action(
    admin_user: dict,
    action: str,
    target_type: str,
    target_id: str,
    details: Optional[Dict[str, Any]] = None,
) -> None:
    try:
        audit_coll = db_manager.get_collection("admin_audit_logs")
        doc_id = str(uuid.uuid4())
        await audit_coll.insert_one({
            "_id": doc_id,
            "id": doc_id,
            "adminId": admin_user.get("id"),
            "adminEmail": admin_user.get("email"),
            "action": action,
            "targetType": target_type,
            "targetId": target_id,
            "details": details or {},
            "createdAt": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        pass


def _escape_pdf_text(text: str) -> str:
    safe = text.encode("latin-1", "replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_simple_pdf(title: str, subtitle: str, lines: List[str]) -> bytes:
    """
    Generate a clean valid single/multi-page PDF 1.4 document with pure Python
    so PDF export works reliably without external native dependencies.
    """
    max_lines_per_page = 42
    pages_lines = [lines[i: i + max_lines_per_page] for i in range(0, max(1, len(lines)), max_lines_per_page)]
    if not pages_lines:
        pages_lines = [["No records matched the selected filter."]]

    objects: List[bytes] = []
    # Object 1: Catalog, Object 2: Pages, Object 3: Font (Helvetica)
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    page_obj_nums = []
    content_obj_nums = []
    next_id = 4
    for _ in pages_lines:
        page_obj_nums.append(next_id)
        content_obj_nums.append(next_id + 1)
        next_id += 2

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_nums)
    objects.append(f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_nums)} >>".encode("latin-1"))
    objects.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    for idx, page_chunk in enumerate(pages_lines):
        pid = page_obj_nums[idx]
        cid = content_obj_nums[idx]
        page_dict = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {cid} 0 R >>"
        ).encode("latin-1")
        objects.append(page_dict)

        stream_cmds = [
            "BT",
            "/F1 14 Tf",
            "40 755 Td",
            f"({_escape_pdf_text(title)}) Tj",
            "/F1 9 Tf",
            "0 -16 Td",
            f"({_escape_pdf_text(subtitle)} | Page {idx + 1}/{len(pages_lines)}) Tj",
            "0 -20 Td",
            "/F1 8.5 Tf",
        ]
        for line in page_chunk:
            stream_cmds.append(f"({_escape_pdf_text(line[:110])}) Tj")
            stream_cmds.append("0 -14 Td")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1")
        content_obj = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream"
        )
        objects.append(content_obj)

    pdf_buf = io.BytesIO()
    pdf_buf.write(b"%PDF-1.4\n")
    offsets: List[int] = [0]
    for obj_num, obj_body in enumerate(objects, start=1):
        offsets.append(pdf_buf.tell())
        pdf_buf.write(f"{obj_num} 0 obj\n".encode("latin-1"))
        pdf_buf.write(obj_body)
        pdf_buf.write(b"\nendobj\n")

    xref_pos = pdf_buf.tell()
    pdf_buf.write(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
    pdf_buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf_buf.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return pdf_buf.getvalue()


def _sanitize_user_summary(
    u: dict,
    devices_count: int = 0,
    connected_devices_count: int = 0,
    today_mins: int = 0,
    latest_activity: Optional[str] = None,
) -> dict:
    return {
        "id": str(u["_id"]),
        "name": u.get("name", "User"),
        "email": u.get("email", ""),
        "phoneNumber": u.get("phoneNumber"),
        "location": resolve_user_location(u),
        "role": normalize_user_role(u.get("role")),
        "emailVerified": bool(u.get("emailVerified", True)),
        "accountStatus": u.get("accountStatus", "active"),
        "dailyGoalHours": float(u.get("dailyGoalHours", 4.0)),
        "createdAt": u.get("createdAt"),
        "joined": (u.get("createdAt") or "")[:10],
        "lastLoginAt": u.get("lastLoginAt"),
        "latestActivity": latest_activity or u.get("lastLoginAt") or u.get("createdAt"),
        "pairedDevicesCount": devices_count,
        "connectedDevicesCount": connected_devices_count,
        "todayScreenTimeMinutes": today_mins,
    }


def _dedup_usage_records(records: List[dict]) -> Dict[tuple, tuple]:
    """Deduplicate usage by (userId, date, package/app) keeping the max reported duration in seconds."""
    dedup_secs: Dict[tuple, tuple] = {}
    for r in records:
        uid = r.get("userId", "")
        d_str = r.get("date", "")
        app_label = r.get("appName") or r.get("platform") or "Other"
        pkg_key = (r.get("packageName") or app_label).lower()
        secs = _record_seconds(r)
        key = (uid, d_str, pkg_key)
        if key not in dedup_secs or secs > dedup_secs[key][0]:
            dedup_secs[key] = (secs, app_label)
    return {
        k: (_format_rounded_minutes(secs), label)
        for k, (secs, label) in dedup_secs.items()
    }


@router.get("/dashboard")
async def get_admin_dashboard(
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    users_coll = db_manager.get_collection("users")
    pending_coll = db_manager.get_collection("pending_registrations")
    usage_coll = db_manager.get_collection("usage_records")
    devices_coll = db_manager.get_collection("mobile_devices")
    cb_coll = db_manager.get_collection("cyberbullying_analyses")
    sent_coll = db_manager.get_collection("sentiment_analyses")
    wb_coll = db_manager.get_collection("wellbeing_scores")
    notif_coll = db_manager.get_collection("notifications")

    all_users = await users_coll.find({}, sort=[("createdAt", -1)]).to_list(length=None)
    pending_regs = await pending_coll.find({"status": "pending_verification"}).to_list(length=None)
    all_devices = await devices_coll.find({}).to_list(length=None)
    all_usage = await usage_coll.find({}).to_list(length=None)
    all_sent = await sent_coll.find({}).to_list(length=None)
    all_cb = await cb_coll.find({}).to_list(length=None)
    all_wb = await wb_coll.find({}).to_list(length=None)
    all_notifs = await notif_coll.find({}).to_list(length=None)

    total_users = len(all_users)
    normal_users = [u for u in all_users if normalize_user_role(u.get("role")) == "user"]
    total_standard_users = len(normal_users)
    verified_users = sum(1 for u in all_users if u.get("emailVerified", True))
    unverified_registered = sum(1 for u in all_users if not u.get("emailVerified", True))
    unverified_pending_count = len(pending_regs)
    active_users = sum(1 for u in all_users if u.get("accountStatus", "active") == "active")
    inactive_users = total_users - active_users

    today_str, resolved_tz = await usage_service.resolve_user_local_date(
        current_user["id"],
        tz_name=x_timezone,
    )

    devices_by_user: Dict[str, List[dict]] = {}
    connected_devices = 0
    disconnected_devices = 0
    sync_failures = 0
    for d in all_devices:
        uid = d.get("userId")
        if uid:
            devices_by_user.setdefault(uid, []).append(d)
        if d.get("status") == "disconnected":
            disconnected_devices += 1
        else:
            connected_devices += 1
        sync_failures += int(d.get("syncFailureCount", 0)) + (1 if d.get("lastSyncError") else 0)

    push_failed = sum(int(n.get("pushFailureCount", 0)) for n in all_notifs)
    total_notifications = len(all_notifs)

    dedup = _dedup_usage_records(all_usage)
    today_mins_by_user: Dict[str, int] = {}
    total_mins_by_app: Dict[str, int] = {}
    today_total_minutes = 0
    latest_usage_by_user: Dict[str, str] = {}

    for r in all_usage:
        uid = r.get("userId")
        ts = r.get("updatedAt") or r.get("lastSyncedAt") or r.get("createdAt")
        if uid and ts:
            if uid not in latest_usage_by_user or ts > latest_usage_by_user[uid]:
                latest_usage_by_user[uid] = ts

    for (uid, d_str, _), (mins, app_label) in dedup.items():
        total_mins_by_app[app_label] = total_mins_by_app.get(app_label, 0) + mins
        if d_str == today_str:
            today_mins_by_user[uid] = today_mins_by_user.get(uid, 0) + mins
            today_total_minutes += mins

    active_user_ids = set(uid for uid, m in today_mins_by_user.items() if m > 0)
    for u in all_users:
        if (u.get("lastLoginAt") or "")[:10] == today_str:
            active_user_ids.add(str(u["_id"]))
    for s in all_sent:
        if (s.get("createdAt") or "")[:10] == today_str and s.get("userId"):
            active_user_ids.add(s["userId"])
    for c in all_cb:
        if (c.get("createdAt") or "")[:10] == today_str and c.get("userId"):
            active_user_ids.add(c["userId"])

    wb_scores: List[int] = []
    if all_wb:
        latest_wb_by_user: Dict[str, int] = {}
        for w in all_wb:
            uid = w.get("userId")
            if uid and w.get("overallScore") is not None:
                latest_wb_by_user[uid] = int(w["overallScore"])
        wb_scores = list(latest_wb_by_user.values())

    if not wb_scores and normal_users:
        for su in normal_users[:25]:
            wb = await wellbeing_service.compute_user_wellbeing(str(su["_id"]))
            wb_scores.append(wb["overallScore"])

    avg_wellbeing = round(sum(wb_scores) / len(wb_scores), 1) if wb_scores else 0.0

    app_usage_aggregate = [
        {"name": name, "hours": round(mins / 60, 1), "minutes": mins}
        for name, mins in sorted(total_mins_by_app.items(), key=lambda x: x[1], reverse=True)[:8]
    ]

    avg_screen_time_today_mins = (
        round(today_total_minutes / len(today_mins_by_user), 1)
        if today_mins_by_user
        else 0.0
    )

    user_directory = []
    for u in all_users[:50]:
        uid = str(u["_id"])
        u_devs = devices_by_user.get(uid, [])
        u_conn = sum(1 for d in u_devs if d.get("status") != "disconnected")
        latest_act = max(
            [x for x in (u.get("lastLoginAt"), latest_usage_by_user.get(uid), u.get("createdAt")) if x],
            default=None,
        )
        user_directory.append(
            _sanitize_user_summary(
                u,
                devices_count=len(u_devs),
                connected_devices_count=u_conn,
                today_mins=today_mins_by_user.get(uid, 0),
                latest_activity=latest_act,
            )
        )

    return {
        "databaseMode": db_manager.db_status,
        "currentDate": today_str,
        "timezone": resolved_tz,
        "totalUsers": total_users,
        "totalRegularUsers": total_standard_users,
        "totalStudents": total_standard_users,
        "verifiedUsers": verified_users,
        "unverifiedUsers": unverified_registered + unverified_pending_count,
        "unverifiedPendingCount": unverified_pending_count,
        "activeUsers": active_users,
        "inactiveUsers": inactive_users,
        "activeToday": len(active_user_ids),
        "connectedDevices": connected_devices,
        "disconnectedDevices": disconnected_devices,
        "connectedDevicesCount": connected_devices,
        "totalDevicesCount": len(all_devices),
        "totalUsageRecords": len(all_usage),
        "todayTotalScreenTimeMinutes": today_total_minutes,
        "avgScreenTimeMinutesToday": avg_screen_time_today_mins,
        "avgWellbeingScore": avg_wellbeing,
        "totalNotifications": total_notifications,
        "pushNotificationsFailed": push_failed,
        "syncFailures": sync_failures,
        "sentimentCount": len(all_sent),
        "cyberbullyingCount": len(all_cb),
        "totalScansServed": len(all_sent) + len(all_cb),
        "cyberbullyingF1Score": "94.8%",
        "sentimentAccuracy": "92.4%",
        "appUsageAggregate": app_usage_aggregate,
        "userAccounts": user_directory,
        "studentAccounts": user_directory,
    }


@router.get("/users")
async def list_admin_users(
    search: Optional[str] = Query(None),
    role: Optional[str] = Query("all"),
    verification_status: Optional[str] = Query("all"),
    account_status: Optional[str] = Query("all"),
    joined_from: Optional[str] = Query(None),
    joined_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    users_coll = db_manager.get_collection("users")
    pending_coll = db_manager.get_collection("pending_registrations")
    devices_coll = db_manager.get_collection("mobile_devices")
    usage_coll = db_manager.get_collection("usage_records")

    query: dict = {}
    if role and role != "all":
        if role in ("user", "student"):
            query["role"] = {"$in": ["user", "student"]}
        else:
            query["role"] = role
    if account_status and account_status != "all":
        if account_status == "inactive":
            query["accountStatus"] = {"$in": ["inactive", "suspended"]}
        else:
            query["accountStatus"] = account_status
    if verification_status == "verified":
        query["emailVerified"] = True
    elif verification_status == "unverified":
        query["emailVerified"] = False
    if search and search.strip():
        escaped = search.strip()
        query["$or"] = [
            {"name": {"$regex": escaped, "$options": "i"}},
            {"email": {"$regex": escaped, "$options": "i"}},
            {"phoneNumber": {"$regex": escaped, "$options": "i"}},
            {"location": {"$regex": escaped, "$options": "i"}},
        ]

    all_matching = await users_coll.find(query, sort=[("createdAt", -1)]).to_list(length=None)

    if joined_from or joined_to:
        filtered = []
        for u in all_matching:
            j_date = (u.get("createdAt") or "")[:10]
            if joined_from and j_date < joined_from:
                continue
            if joined_to and j_date > joined_to:
                continue
            filtered.append(u)
        all_matching = filtered

    total = len(all_matching)
    total_pages = max(1, (total + limit - 1) // limit)
    offset = (page - 1) * limit
    page_users = all_matching[offset: offset + limit]

    today_str, _ = await usage_service.resolve_user_local_date(current_user["id"], tz_name=x_timezone)
    all_devices = await devices_coll.find({}).to_list(length=None)
    today_usage = await usage_coll.find({"date": today_str}).to_list(length=None)
    all_usage = await usage_coll.find({}).to_list(length=None)

    dev_total_counts: Dict[str, int] = {}
    dev_conn_counts: Dict[str, int] = {}
    for d in all_devices:
        uid = d.get("userId")
        if uid:
            dev_total_counts[uid] = dev_total_counts.get(uid, 0) + 1
            if d.get("status") != "disconnected":
                dev_conn_counts[uid] = dev_conn_counts.get(uid, 0) + 1

    latest_usage_by_user: Dict[str, str] = {}
    for r in all_usage:
        uid = r.get("userId")
        ts = r.get("updatedAt") or r.get("lastSyncedAt") or r.get("createdAt")
        if uid and ts and (uid not in latest_usage_by_user or ts > latest_usage_by_user[uid]):
            latest_usage_by_user[uid] = ts

    today_dedup = _dedup_usage_records(today_usage)
    today_mins_by_user: Dict[str, int] = {}
    for (uid, _, _), (mins, _) in today_dedup.items():
        today_mins_by_user[uid] = today_mins_by_user.get(uid, 0) + mins

    pending_list = []
    if verification_status in ("all", "unverified"):
        pending_docs = await pending_coll.find({"status": "pending_verification"}, sort=[("createdAt", -1)]).to_list(length=None)
        for p in pending_docs:
            if search and search.strip():
                term = search.strip().lower()
                if (
                    term not in p.get("name", "").lower()
                    and term not in p.get("email", "").lower()
                    and term not in (p.get("phoneNumber") or "").lower()
                ):
                    continue
            pending_list.append({
                "id": str(p.get("_id", p.get("email"))),
                "name": p.get("name", "Pending User"),
                "email": p.get("email", ""),
                "phoneNumber": p.get("phoneNumber"),
                "location": resolve_user_location(p),
                "role": "user",
                "status": p.get("status", "pending_verification"),
                "createdAt": p.get("createdAt"),
                "expiresAt": p.get("expiresAt"),
            })

    formatted_users = []
    for u in page_users:
        uid = str(u["_id"])
        latest_act = max(
            [x for x in (u.get("lastLoginAt"), latest_usage_by_user.get(uid), u.get("createdAt")) if x],
            default=None,
        )
        formatted_users.append(
            _sanitize_user_summary(
                u,
                devices_count=dev_total_counts.get(uid, 0),
                connected_devices_count=dev_conn_counts.get(uid, 0),
                today_mins=today_mins_by_user.get(uid, 0),
                latest_activity=latest_act,
            )
        )

    return {
        "users": formatted_users,
        "pendingRegistrations": pending_list,
        "total": total,
        "page": page,
        "limit": limit,
        "totalPages": total_pages,
    }


@router.get("/users/{user_id}")
async def get_admin_user_details(
    user_id: str,
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    users_coll = db_manager.get_collection("users")
    user = await users_coll.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")
    if auth_service._is_protected_admin_doc(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator account status cannot be modified via API.",
        )

    devices = await usage_service.get_user_devices(user_id, include_disconnected=True)
    connected_count = sum(1 for d in devices if d.get("status") != "disconnected")
    mobile_status = await usage_service.get_mobile_status(user_id, tz_name=x_timezone)
    wellbeing = await wellbeing_service.compute_user_wellbeing(user_id)
    recommendations = await recommendation_service.generate_recommendations(user_id)

    sent_coll = db_manager.get_collection("sentiment_analyses")
    cb_coll = db_manager.get_collection("cyberbullying_analyses")
    limits_coll = db_manager.get_collection("app_usage_limits")
    alerts_coll = db_manager.get_collection("usage_alert_events")

    sent_count = await sent_coll.count_documents({"userId": user_id})
    cb_count = await cb_coll.count_documents({"userId": user_id})
    limits_count = await limits_coll.count_documents({"userId": user_id})
    alerts_count = await alerts_coll.count_documents({"userId": user_id})

    return {
        "profile": _sanitize_user_summary(
            user,
            devices_count=len(devices),
            connected_devices_count=connected_count,
            today_mins=mobile_status.get("todayTotalMinutes", 0),
        ),
        "verification": {
            "emailVerified": bool(user.get("emailVerified", True)),
            "emailVerifiedAt": user.get("emailVerifiedAt"),
            "accountStatus": user.get("accountStatus", "active"),
            "createdAt": user.get("createdAt"),
            "lastLoginAt": user.get("lastLoginAt"),
        },
        "devices": devices,
        "lastSyncTimestamp": mobile_status.get("lastSyncTimestamp"),
        "currentDate": mobile_status.get("currentDate"),
        "timezone": mobile_status.get("timezone"),
        "todayTotalMinutes": mobile_status.get("todayTotalMinutes", 0),
        "trackedAppsTodayCount": mobile_status.get("trackedAppsTodayCount", 0),
        "wellbeing": wellbeing,
        "recommendations": recommendations,
        "counts": {
            "sentimentAnalyses": sent_count,
            "cyberbullyingAnalyses": cb_count,
            "appLimits": limits_count,
            "usageAlerts": alerts_count,
        },
    }


@router.get("/users/{user_id}/usage")
async def get_admin_user_usage(
    user_id: str,
    days: int = Query(30, ge=1, le=365),
    range_type: str = Query("30d", alias="range"),  # today | yesterday | 7d | 30d | custom
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    users_coll = db_manager.get_collection("users")
    user = await users_coll.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")
    if auth_service._is_protected_admin_doc(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator account status cannot be modified via API.",
        )

    mobile_status = await usage_service.get_mobile_status(user_id, tz_name=x_timezone)
    today_str = mobile_status.get("currentDate") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    today_dt = datetime.strptime(today_str, "%Y-%m-%d").date()

    # Resolve target calendar date window
    resolved_range = (range_type or "30d").lower()
    if resolved_range == "today":
        win_start, win_end = today_str, today_str
    elif resolved_range == "yesterday":
        y_str = (today_dt - timedelta(days=1)).isoformat()
        win_start, win_end = y_str, y_str
    elif resolved_range in ("7d", "week"):
        win_start, win_end = (today_dt - timedelta(days=6)).isoformat(), today_str
    elif resolved_range == "custom" and start_date and end_date:
        win_start, win_end = min(start_date, end_date), max(start_date, end_date)
    else:
        win_days = days if days != 30 else 30
        win_start, win_end = (today_dt - timedelta(days=win_days - 1)).isoformat(), today_str

    all_records = await usage_service.get_user_usage(user_id)
    in_range_records = [
        r for r in all_records
        if win_start <= (r.get("date") or "") <= win_end
    ]
    manual_records = [r for r in in_range_records if r.get("source", "manual") == "manual"]

    dedup = _dedup_usage_records(in_range_records)
    daily_totals: Dict[str, int] = {}
    app_totals: Dict[str, Dict[str, Any]] = {}
    range_total_minutes = 0

    for (uid, d_str, pkg_key), (mins, app_label) in dedup.items():
        daily_totals[d_str] = daily_totals.get(d_str, 0) + mins
        range_total_minutes += mins
        if app_label not in app_totals:
            app_totals[app_label] = {"appName": app_label, "packageName": pkg_key, "totalMinutes": 0}
        app_totals[app_label]["totalMinutes"] += mins

    # Populate full daily timeline between win_start and win_end
    start_dt = datetime.strptime(win_start, "%Y-%m-%d").date()
    end_dt = datetime.strptime(win_end, "%Y-%m-%d").date()
    span_days = max(1, min(365, (end_dt - start_dt).days + 1))
    daily_history = []
    for offset in range(span_days):
        d_iso = (start_dt + timedelta(days=offset)).isoformat()
        mins = daily_totals.get(d_iso, 0)
        daily_history.append({
            "date": d_iso,
            "totalMinutes": mins,
            "totalHours": round(mins / 60, 2),
        })

    app_breakdown = sorted(app_totals.values(), key=lambda x: x["totalMinutes"], reverse=True)
    for app in app_breakdown:
        app["totalHours"] = round(app["totalMinutes"] / 60, 2)

    limits = await usage_service.get_app_limits(user_id)
    alerts_coll = db_manager.get_collection("usage_alert_events")
    alerts = await alerts_coll.find({"userId": user_id}, sort=[("createdAt", -1)], limit=50).to_list(length=50)
    for a in alerts:
        a["id"] = a.get("id", str(a.get("_id")))

    yesterday_str = (today_dt - timedelta(days=1)).isoformat()
    all_dedup = _dedup_usage_records(all_records)
    yesterday_total = sum(mins for (_, d_str, _), (mins, _) in all_dedup.items() if d_str == yesterday_str)
    last_7_start = (today_dt - timedelta(days=6)).isoformat()
    last_7_total = sum(mins for (_, d_str, _), (mins, _) in all_dedup.items() if last_7_start <= d_str <= today_str)
    last_30_start = (today_dt - timedelta(days=29)).isoformat()
    last_30_total = sum(mins for (_, d_str, _), (mins, _) in all_dedup.items() if last_30_start <= d_str <= today_str)

    return {
        "currentDate": today_str,
        "timezone": mobile_status.get("timezone"),
        "range": resolved_range,
        "rangeStartDate": win_start,
        "rangeEndDate": win_end,
        "rangeTotalMinutes": range_total_minutes,
        "todayTotalMinutes": mobile_status.get("todayTotalMinutes", 0),
        "yesterdayTotalMinutes": yesterday_total,
        "last7DaysTotalMinutes": last_7_total,
        "last30DaysTotalMinutes": last_30_total,
        "todayApps": mobile_status.get("recentRecords", []),
        "dailyHistory": daily_history,
        "appBreakdown": app_breakdown,
        "historicalRecords": in_range_records[:200],
        "manualRecords": manual_records,
        "totalSessions": sum(int(r.get("sessions", 1)) for r in in_range_records),
        "appLimits": limits,
        "usageAlerts": alerts,
    }


@router.get("/users/{user_id}/devices")
async def get_admin_user_devices(
    user_id: str,
    current_user: dict = Depends(auth_service.get_current_admin),
):
    users_coll = db_manager.get_collection("users")
    if not await users_coll.find_one({"_id": user_id}):
        raise HTTPException(status_code=404, detail="User account not found.")

    devices = await usage_service.get_user_devices(user_id, include_disconnected=True)
    connected = sum(1 for d in devices if d.get("status") != "disconnected")
    return {"userId": user_id, "devices": devices, "connectedCount": connected, "totalCount": len(devices)}


@router.get("/users/{user_id}/analytics")
async def get_admin_user_analytics(
    user_id: str,
    current_user: dict = Depends(auth_service.get_current_admin),
):
    users_coll = db_manager.get_collection("users")
    if not await users_coll.find_one({"_id": user_id}):
        raise HTTPException(status_code=404, detail="User account not found.")

    wellbeing = await wellbeing_service.compute_user_wellbeing(user_id)
    recommendations = await recommendation_service.generate_recommendations(user_id)

    sent_coll = db_manager.get_collection("sentiment_analyses")
    cb_coll = db_manager.get_collection("cyberbullying_analyses")
    sent_docs = await sent_coll.find({"userId": user_id}, sort=[("createdAt", -1)]).to_list(length=None)
    cb_docs = await cb_coll.find({"userId": user_id}, sort=[("createdAt", -1)]).to_list(length=None)

    sentiment_stats = {
        "total": len(sent_docs),
        "positive": sum(1 for d in sent_docs if d.get("sentiment") == "positive"),
        "neutral": sum(1 for d in sent_docs if d.get("sentiment") == "neutral"),
        "negative": sum(1 for d in sent_docs if d.get("sentiment") == "negative"),
        "avgConfidence": round(
            sum(float(d.get("confidence", 0)) for d in sent_docs) / len(sent_docs), 3
        ) if sent_docs else 0.0,
    }

    by_category: Dict[str, int] = {}
    by_risk: Dict[str, int] = {}
    flagged = 0
    for d in cb_docs:
        cat = d.get("category", "Non-bullying")
        risk = d.get("riskLevel", "Safe")
        by_category[cat] = by_category.get(cat, 0) + 1
        by_risk[risk] = by_risk.get(risk, 0) + 1
        if cat != "Non-bullying":
            flagged += 1

    cyberbullying_stats = {
        "totalChecked": len(cb_docs),
        "flagged": flagged,
        "byCategory": by_category,
        "byRiskLevel": by_risk,
    }

    return {
        "userId": user_id,
        "wellbeing": wellbeing,
        "sentimentStats": sentiment_stats,
        "cyberbullyingStats": cyberbullying_stats,
        "recommendations": recommendations,
    }


@router.patch("/users/{user_id}/status")
async def update_user_account_status(
    user_id: str,
    req: AccountStatusUpdate,
    current_user: dict = Depends(auth_service.get_current_admin),
):
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own account.")
    if req.accountStatus not in ("active", "inactive", "suspended"):
        raise HTTPException(status_code=400, detail="accountStatus must be 'active', 'inactive', or 'suspended'.")

    users_coll = db_manager.get_collection("users")
    user = await users_coll.find_one({"_id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")
    if auth_service._is_protected_admin_doc(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator account status cannot be modified via API.",
        )

    previous_status = user.get("accountStatus", "active")
    await users_coll.update_one(
        {"_id": user_id},
        {"$set": {"accountStatus": req.accountStatus, "updatedAt": datetime.now(timezone.utc).isoformat()}},
    )
    await _log_admin_action(
        admin_user=current_user,
        action="UPDATE_ACCOUNT_STATUS",
        target_type="user",
        target_id=user_id,
        details={"previousStatus": previous_status, "newStatus": req.accountStatus},
    )
    return {"id": user_id, "accountStatus": req.accountStatus, "message": "Account status updated."}


async def _build_daily_reports_data(
    target_date: str,
    user_id_filter: Optional[str] = None,
    search: Optional[str] = None,
) -> List[dict]:
    users_coll = db_manager.get_collection("users")
    usage_coll = db_manager.get_collection("usage_records")
    devices_coll = db_manager.get_collection("mobile_devices")

    user_query: dict = {}
    if user_id_filter:
        user_query["_id"] = user_id_filter
    all_users = await users_coll.find(user_query, sort=[("name", 1)]).to_list(length=None)
    day_records = await usage_coll.find({"date": target_date}).to_list(length=None)
    all_devices = await devices_coll.find({}).to_list(length=None)

    devices_by_user: Dict[str, List[dict]] = {}
    for d in all_devices:
        uid = d.get("userId")
        if uid:
            devices_by_user.setdefault(uid, []).append(d)

    dedup = _dedup_usage_records(day_records)
    apps_by_user: Dict[str, List[dict]] = {}
    total_mins_by_user: Dict[str, int] = {}
    for (uid, _, _), (mins, app_label) in dedup.items():
        apps_by_user.setdefault(uid, []).append({"appName": app_label, "minutes": mins})
        total_mins_by_user[uid] = total_mins_by_user.get(uid, 0) + mins

    rows: List[dict] = []
    search_term = (search or "").strip().lower()
    for u in all_users:
        uid = str(u["_id"])
        name = u.get("name", "User")
        email = u.get("email", "")
        if search_term and search_term not in name.lower() and search_term not in email.lower() and search_term not in uid.lower():
            continue

        user_apps = sorted(apps_by_user.get(uid, []), key=lambda x: x["minutes"], reverse=True)
        total_mins = total_mins_by_user.get(uid, 0)
        u_devs = devices_by_user.get(uid, [])
        connected_devs = [d for d in u_devs if d.get("status") != "disconnected"]

        if connected_devs:
            last_sync = max((d.get("lastActive") or "" for d in connected_devs), default="")
            sync_status = "Synced" if user_apps else "Connected (Awaiting Sync)"
        elif u_devs:
            last_sync = max((d.get("lastActive") or "" for d in u_devs), default="")
            sync_status = "Disconnected"
        else:
            last_sync = None
            sync_status = "No Mobile Device"

        rows.append({
            "userId": uid,
            "userName": name,
            "email": email,
            "phoneNumber": u.get("phoneNumber"),
            "location": resolve_user_location(u),
            "role": normalize_user_role(u.get("role")),
            "date": target_date,
            "totalMinutes": total_mins,
            "totalHours": round(total_mins / 60, 2),
            "trackedAppsCount": len(user_apps),
            "appBreakdown": user_apps,
            "deviceSyncStatus": sync_status,
            "lastSyncAt": last_sync,
            "reportStatus": "Generated" if total_mins > 0 else "No Usage Logged",
        })
    return rows


@router.get("/reports/daily")
async def get_all_user_daily_reports(
    report_date: Optional[str] = Query(None, alias="date"),
    user_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    today_str, resolved_tz = await usage_service.resolve_user_local_date(current_user["id"], tz_name=x_timezone)
    target_date = report_date or today_str
    rows = await _build_daily_reports_data(target_date, user_id_filter=user_id, search=search)
    return {
        "date": target_date,
        "timezone": resolved_tz,
        "totalUsers": len(rows),
        "totalScreenTimeMinutes": sum(r["totalMinutes"] for r in rows),
        "reports": rows,
    }


@router.get("/reports/daily/export")
async def export_all_user_daily_reports(
    format: str = Query("csv"),
    report_date: Optional[str] = Query(None, alias="date"),
    user_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    today_str, _ = await usage_service.resolve_user_local_date(current_user["id"], tz_name=x_timezone)
    target_date = report_date or today_str
    rows = await _build_daily_reports_data(target_date, user_id_filter=user_id, search=search)
    fmt = format.lower().strip()

    await _log_admin_action(
        admin_user=current_user,
        action=f"EXPORT_DAILY_REPORT_{fmt.upper()}",
        target_type="daily_report",
        target_id=target_date,
        details={"rowCount": len(rows), "userFilter": user_id},
    )

    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "User ID", "User Name", "Email", "Date", "Total Screen Time (min)",
            "Total Hours", "Tracked Apps Count", "Top Applications", "Device Sync Status", "Report Status"
        ])
        for r in rows:
            apps_summary = "; ".join(f"{a['appName']} ({a['minutes']}m)" for a in r["appBreakdown"][:6]) or "None"
            writer.writerow([
                r["userId"],
                r["userName"],
                r["email"],
                r["date"],
                r["totalMinutes"],
                r["totalHours"],
                r["trackedAppsCount"],
                apps_summary,
                r["deviceSyncStatus"],
                r["reportStatus"],
            ])
        return Response(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="resilify-daily-report-{target_date}.csv"'},
        )

    if fmt == "pdf":
        lines = [
            f"Date: {target_date} | Users Covered: {len(rows)} | Total Minutes: {sum(r['totalMinutes'] for r in rows)}",
            "-" * 92,
        ]
        for r in rows:
            top_apps = ", ".join(f"{a['appName']}:{a['minutes']}m" for a in r["appBreakdown"][:4]) or "None"
            lines.append(
                f"{r['userName']} ({r['email']}) | {r['totalMinutes']}m | Apps:{r['trackedAppsCount']} | {r['deviceSyncStatus']} | [{top_apps}]"
            )
        pdf_bytes = _build_simple_pdf(
            title="RESILIFY - Daily Screen-Time Summary Report",
            subtitle=f"Report Date: {target_date}",
            lines=lines,
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="resilify-daily-report-{target_date}.pdf"'},
        )

    raise HTTPException(status_code=400, detail="Supported export formats are 'csv' and 'pdf'.")


@router.get("/analytics")
async def get_admin_platform_analytics(
    days: int = Query(14, ge=7, le=90),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    today_str, resolved_tz = await usage_service.resolve_user_local_date(current_user["id"], tz_name=x_timezone)
    today_dt = datetime.strptime(today_str, "%Y-%m-%d").date()

    users_coll = db_manager.get_collection("users")
    usage_coll = db_manager.get_collection("usage_records")
    devices_coll = db_manager.get_collection("mobile_devices")
    notif_coll = db_manager.get_collection("notifications")

    all_users = await users_coll.find({}).to_list(length=None)
    all_usage = await usage_coll.find({}).to_list(length=None)
    all_devices = await devices_coll.find({}).to_list(length=None)
    all_notifs = await notif_coll.find({}).to_list(length=None)

    dedup = _dedup_usage_records(all_usage)
    dau_by_date: Dict[str, set] = {}
    mins_by_date: Dict[str, int] = {}
    app_users: Dict[str, set] = {}
    app_mins: Dict[str, int] = {}

    for (uid, d_str, _), (mins, app_label) in dedup.items():
        if mins > 0:
            dau_by_date.setdefault(d_str, set()).add(uid)
        mins_by_date[d_str] = mins_by_date.get(d_str, 0) + mins
        app_mins[app_label] = app_mins.get(app_label, 0) + mins
        app_users.setdefault(app_label, set()).add(uid)

    reg_by_date: Dict[str, int] = {}
    for u in all_users:
        c_date = (u.get("createdAt") or "")[:10]
        if c_date:
            reg_by_date[c_date] = reg_by_date.get(c_date, 0) + 1

    timeline = []
    for offset in range(days - 1, -1, -1):
        d_iso = (today_dt - timedelta(days=offset)).isoformat()
        total_m = mins_by_date.get(d_iso, 0)
        timeline.append({
            "date": d_iso,
            "dailyActiveUsers": len(dau_by_date.get(d_iso, set())),
            "newRegistrations": reg_by_date.get(d_iso, 0),
            "screenTimeMinutes": total_m,
            "screenTimeHours": round(total_m / 60, 2),
        })

    top_apps = [
        {
            "appName": app_name,
            "totalMinutes": mins,
            "totalHours": round(mins / 60, 1),
            "uniqueUsers": len(app_users.get(app_name, set())),
        }
        for app_name, mins in sorted(app_mins.items(), key=lambda x: x[1], reverse=True)[:10]
    ]

    connected_devices = sum(1 for d in all_devices if d.get("status") != "disconnected")
    disconnected_devices = len(all_devices) - connected_devices
    push_sent = sum(int(n.get("pushSentCount", 0)) for n in all_notifs)
    push_failed = sum(int(n.get("pushFailureCount", 0)) for n in all_notifs)

    return {
        "timezone": resolved_tz,
        "days": days,
        "timeline": timeline,
        "topApps": top_apps,
        "deviceConnectivity": {
            "total": len(all_devices),
            "connected": connected_devices,
            "disconnected": disconnected_devices,
        },
        "notificationStats": {
            "total": len(all_notifs),
            "pushSent": push_sent,
            "pushFailed": push_failed,
            "websiteOnly": sum(1 for n in all_notifs if n.get("deliveryChannel") == "website"),
        },
    }


@router.get("/audit-logs")
async def get_admin_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(auth_service.get_current_admin),
):
    audit_coll = db_manager.get_collection("admin_audit_logs")
    docs = await audit_coll.find({}, sort=[("createdAt", -1)], limit=limit).to_list(length=limit)
    for d in docs:
        d["id"] = d.get("id", str(d.get("_id")))
    return {"logs": docs, "total": len(docs)}
