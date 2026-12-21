from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import StreamingResponse
from datetime import date, timedelta
from typing import Optional
from backend.app.schemas.analytics import DashboardAnalyticsResponse
from backend.app.services.auth_service import auth_service
from backend.app.services.usage_service import usage_service, _record_seconds, _format_rounded_minutes
from backend.app.services.wellbeing_service import wellbeing_service
from backend.app.services.recommendation_service import recommendation_service
from backend.app.services.pdf_service import pdf_report_service
from backend.app.database.connection import db_manager

router = APIRouter(prefix="/analytics", tags=["Analytics & Reports"])


@router.get("/dashboard", response_model=DashboardAnalyticsResponse)
async def get_dashboard(
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    summary = await usage_service.get_usage_summary(current_user["id"], tz_name=x_timezone)
    wellbeing = await wellbeing_service.compute_user_wellbeing(current_user["id"])
    recs = await recommendation_service.generate_recommendations(current_user["id"])
    mobile_status = await usage_service.get_mobile_status(current_user["id"], tz_name=x_timezone)

    sentiment_coll = db_manager.get_collection("sentiment_analyses")
    sent_docs = await sentiment_coll.find({"userId": current_user["id"]}).to_list(length=None)
    pos = sum(1 for d in sent_docs if d.get("sentiment") == "positive")
    neu = sum(1 for d in sent_docs if d.get("sentiment") == "neutral")
    neg = sum(1 for d in sent_docs if d.get("sentiment") == "negative")

    cb_coll = db_manager.get_collection("cyberbullying_analyses")
    cb_docs = await cb_coll.find({"userId": current_user["id"]}).to_list(length=None)
    flagged = sum(1 for d in cb_docs if d.get("category") != "Non-bullying")

    platform_dist = summary.get("platformDistribution", [])

    # Use resolved local calendar date (not server UTC date) for weekly progress
    today_str = mobile_status.get("currentDate") or summary.get("currentDate") or date.today().isoformat()
    today = date.fromisoformat(today_str)
    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    all_usage = await usage_service.get_user_usage(current_user["id"])

    # Deduplicate same app on same day using exact seconds before summing
    daily_app_secs = {}
    for u in all_usage:
        d = u.get("date")
        app_key = (u.get("packageName") or u.get("appName") or u.get("platform") or "App").lower()
        secs = _record_seconds(u)
        if d not in daily_app_secs:
            daily_app_secs[d] = {}
        daily_app_secs[d][app_key] = max(daily_app_secs[d].get(app_key, 0), secs)

    date_secs_map = {d: sum(apps.values()) for d, apps in daily_app_secs.items()}

    weekly_progress = []
    for i in range(6, -1, -1):
        d_obj = today - timedelta(days=i)
        d_str = d_obj.isoformat()
        day_label = day_names[d_obj.weekday()]
        mins = _format_rounded_minutes(date_secs_map.get(d_str, 0))
        hours = round(date_secs_map.get(d_str, 0) / 3600.0, 1)
        day_score = max(50, min(100, int(wellbeing["overallScore"] - (hours - 4.0) * 5))) if hours > 0 else wellbeing["overallScore"]
        weekly_progress.append({"day": day_label, "hours": hours, "score": day_score, "minutes": mins})

    today_mins = int(mobile_status.get("todayTotalMinutes", 0))
    today_h, today_rem_m = divmod(today_mins, 60)
    daily_screen_label = f"{today_h}h {today_rem_m}m" if today_h > 0 else f"{today_rem_m}m"
    recent_acts = [
        {"type": "wellbeing", "title": f"Wellbeing Score: {wellbeing['overallScore']}/100", "time": "Current", "badge": wellbeing["category"]},
        {"type": "usage", "title": f"Today ({today_str}): {daily_screen_label}", "time": "Present Day", "badge": "Screen-Time"},
        {"type": "mobile", "title": f"{mobile_status['connectedDevicesCount']} Android Device(s) Synced", "time": mobile_status.get("lastSyncTime") or "Ready", "badge": "Sync Active" if mobile_status["connectedDevicesCount"] > 0 else "Offline"},
    ]

    return {
        "dailyScreenTime": daily_screen_label,
        "todayTotalMinutes": today_mins,
        "todayTotalSeconds": int(mobile_status.get("todayTotalSeconds", today_mins * 60)),
        "lastSyncTimestamp": mobile_status.get("lastSyncTimestamp"),
        "weeklyAverage": f"{summary.get('weeklyAverageHours', 0.0)} hrs",
        "wellbeingScore": wellbeing["overallScore"],
        "scoreCategory": wellbeing["category"],
        "sentimentSummary": {"positive": pos, "neutral": neu, "negative": neg},
        "cyberbullyingStats": {"totalChecked": len(cb_docs), "flagged": flagged},
        "weeklyProgress": weekly_progress,
        "platformDistribution": platform_dist,
        "recommendations": recs[:2],
        "recentActivities": recent_acts,
        "connectedDevicesCount": mobile_status["connectedDevicesCount"],
        "exceededLimitsCount": mobile_status["exceededLimitsCount"],
        "mostUsedPlatform": summary.get("mostUsedPlatform", "None"),
    }


@router.get("/weekly")
async def get_weekly_analytics(
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await usage_service.get_historical_analytics(current_user["id"], days=7, tz_name=timezone or x_timezone)


@router.get("/monthly")
async def get_monthly_analytics(
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await usage_service.get_historical_analytics(current_user["id"], days=30, tz_name=timezone or x_timezone)


@router.get("/reports")
async def get_reports_analytics(
    days: int = Query(7, ge=1, le=90),
    timezone: Optional[str] = Query(None),
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    return await usage_service.get_historical_analytics(current_user["id"], days=days, tz_name=timezone or x_timezone)


@router.get("/export-pdf")
async def export_pdf_report(current_user: dict = Depends(auth_service.get_current_user)):
    pdf_buffer = await pdf_report_service.generate_user_report(
        user_id=current_user["id"],
        user_name=current_user["name"],
        location=current_user.get("location") or "",
    )
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=Resilify_User_Wellbeing_Report.pdf"},
    )
