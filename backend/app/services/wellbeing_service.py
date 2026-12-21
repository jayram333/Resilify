from typing import Any, Dict, List, Optional
from datetime import datetime
from backend.app.services.usage_service import usage_service
from backend.app.database.connection import db_manager


class WellbeingService:
    def calculate_category(self, score: int) -> str:
        if score >= 85:
            return "Excellent"
        elif score >= 70:
            return "Good"
        elif score >= 50:
            return "Moderate"
        elif score >= 35:
            return "Needs Attention"
        else:
            return "Critical"

    async def compute_user_wellbeing(self, user_id: str, custom_factors: dict = None) -> dict:
        summary = await usage_service.get_usage_summary(user_id)
        records = await usage_service.get_user_usage(user_id)
        users_coll = db_manager.get_collection("users")
        wb_coll = db_manager.get_collection("wellbeing_scores")

        user = await users_coll.find_one({"_id": user_id})
        daily_goal = float(user.get("dailyGoalHours", 4.0)) if user else 4.0

        # Retrieve previously saved assessment inputs if user did not pass new custom_factors
        effective_factors = custom_factors
        if effective_factors is None:
            latest_saved = await wb_coll.find_one({"userId": user_id}, sort=[("updatedAt", -1)])
            if latest_saved and isinstance(latest_saved.get("selfReportInputs"), dict):
                effective_factors = latest_saved["selfReportInputs"]

        is_tracking_available = bool(records)
        daily_avg_hours = summary.get("weeklyAverageHours", 0.0)

        # Calculate factor 1: Screen-Time Control (target: <= daily_goal hours)
        if is_tracking_available and daily_avg_hours > 0:
            if daily_avg_hours <= daily_goal:
                screen_control = min(100, int(95 - (daily_avg_hours / max(daily_goal, 1)) * 15))
            else:
                overage = daily_avg_hours - daily_goal
                screen_control = max(30, int(80 - (overage * 18)))
        else:
            screen_control = 80

        # Factor 2: Usage Consistency & Routine
        consistency = 82 if is_tracking_available else 75

        # Factor 3: User-defined Goal Achievement
        goal_achievement = (
            90 if (is_tracking_available and screen_control >= 75)
            else (80 if not is_tracking_available else 65)
        )

        # Factor 4: Break Frequency & Eye Rest (from saved/submitted self-check or default)
        if effective_factors:
            break_val = int(effective_factors.get("breakFrequency", 4))
            break_freq = max(20, min(100, break_val * 20))
        else:
            break_freq = 75

        # Factor 5: Emotional Valence & Sentiment Balance
        if effective_factors:
            stress = int(effective_factors.get("stressLevel", 2))
            sleep = int(effective_factors.get("sleepQuality", 4))
            emotional_balance = min(100, max(30, int((5 - stress) * 15 + sleep * 5)))
        else:
            emotional_balance = 85

        # Weighted Composite Score
        composite = round(
            0.30 * screen_control
            + 0.20 * consistency
            + 0.20 * goal_achievement
            + 0.15 * break_freq
            + 0.15 * emotional_balance
        )
        composite = max(10, min(100, composite))
        category = self.calculate_category(composite)

        improvement_areas = []
        if not is_tracking_available:
            improvement_areas.append(
                "Usage tracking data incomplete. Connect the Android Companion app for automatic screen-time synchronization."
            )
        if screen_control < 75:
            improvement_areas.append(
                f"Daily screen-time average ({daily_avg_hours}h) exceeded your goal of {daily_goal}h. Consider setting per-app daily limits."
            )
        if break_freq < 70:
            improvement_areas.append("Take regular 20-second gaze breaks every 20 minutes to reduce eye fatigue.")
        if emotional_balance < 70:
            improvement_areas.append("Limit exposure to conflict-heavy social media threads in the evening.")
        if not improvement_areas:
            improvement_areas.append("Maintain your consistent digital balance schedule and regular sleep routine.")

        result = {
            "overallScore": composite,
            "category": category,
            "isTrackingAvailable": is_tracking_available,
            "factors": {
                "screenTimeControl": screen_control,
                "usageConsistency": consistency,
                "goalAchievement": goal_achievement,
                "breakFrequency": break_freq,
                "emotionalBalance": emotional_balance,
            },
            "formulaDescription": "Weighted Composite: 0.30*(ScreenTime) + 0.20*(Consistency) + 0.20*(GoalCompliance) + 0.15*(Breaks) + 0.15*(Valence)",
            "improvementAreas": improvement_areas,
        }

        # Persist assessment & wellbeing snapshot to MongoDB whenever recalculated explicitly or missing for today
        try:
            today_iso = summary.get("currentDate") or datetime.utcnow().strftime("%Y-%m-%d")
            now_iso = datetime.utcnow().isoformat()
            doc_to_save: Dict[str, Any] = {
                "userId": user_id,
                "date": today_iso,
                "overallScore": composite,
                "category": category,
                "isTrackingAvailable": is_tracking_available,
                "factors": result["factors"],
                "improvementAreas": improvement_areas,
                "updatedAt": now_iso,
            }
            if effective_factors:
                doc_to_save["selfReportInputs"] = {
                    "breakFrequency": int(effective_factors.get("breakFrequency", 3)),
                    "stressLevel": int(effective_factors.get("stressLevel", 2)),
                    "sleepQuality": int(effective_factors.get("sleepQuality", 4)),
                }

            await wb_coll.update_one(
                {"userId": user_id, "date": today_iso},
                {"$set": doc_to_save, "$setOnInsert": {"createdAt": now_iso}},
                upsert=True,
            )
        except Exception:
            # Never break read calculation if persistence logging encounters a transient error
            pass

        return result


wellbeing_service = WellbeingService()
