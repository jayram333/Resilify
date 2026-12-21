from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Header
from backend.app.schemas.wellbeing import WellbeingScoreResponse, WellbeingRecalculateRequest
from backend.app.services.auth_service import auth_service
from backend.app.services.wellbeing_service import wellbeing_service
from backend.app.services.usage_service import usage_service
from backend.app.database.connection import db_manager

router = APIRouter(prefix="/wellbeing", tags=["Digital Wellbeing Score"])


@router.get("/score", response_model=WellbeingScoreResponse)
async def get_wellbeing_score(current_user: dict = Depends(auth_service.get_current_user)):
    return await wellbeing_service.compute_user_wellbeing(current_user["id"])


@router.post("/recalculate", response_model=WellbeingScoreResponse)
async def recalculate_score(req: WellbeingRecalculateRequest, current_user: dict = Depends(auth_service.get_current_user)):
    return await wellbeing_service.compute_user_wellbeing(current_user["id"], req.model_dump())


@router.get("/history")
async def get_wellbeing_history(
    x_timezone: Optional[str] = Header(None, alias="X-Timezone"),
    current_user: dict = Depends(auth_service.get_current_user),
):
    current = await wellbeing_service.compute_user_wellbeing(current_user["id"])
    history_analytics = await usage_service.get_historical_analytics(current_user["id"], days=7, tz_name=x_timezone)
    users_coll = db_manager.get_collection("users")
    user = await users_coll.find_one({"_id": current_user["id"]})
    daily_goal = float(user.get("dailyGoalHours", 4.0)) if user else 4.0

    past_days = []
    for day_item in history_analytics.get("dailyData", []):
        hrs = float(day_item.get("totalHours", 0.0))
        if hrs > 0:
            score = max(30, min(100, int(round(current["overallScore"] - (hrs - daily_goal) * 6))))
        else:
            score = current["overallScore"]
        past_days.append({
            "date": day_item["date"],
            "day": day_item["day"],
            "hours": hrs,
            "score": score,
        })

    return {
        "current": current,
        "pastDays": past_days,
    }
