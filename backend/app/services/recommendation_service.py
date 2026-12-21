from datetime import datetime
from typing import List, Dict, Any
from backend.app.database.connection import db_manager
from backend.app.services.usage_service import usage_service
from backend.app.services.wellbeing_service import wellbeing_service


class RecommendationService:
    async def generate_recommendations(self, user_id: str) -> List[Dict[str, Any]]:
        summary = await usage_service.get_usage_summary(user_id)
        await wellbeing_service.compute_user_wellbeing(user_id)

        recommendations = []

        # 1. Screen Time Recommendation
        if summary.get("totalHours", 0) > 4.5:
            recommendations.append({
                "id": "rec-screen-excess",
                "category": "Screen Time",
                "title": "Reduce Extended Daily Consumption",
                "description": f"Your recorded screen time ({summary.get('totalHours')} hrs) is elevated. Introduce a strict 45-minute pause during afternoons.",
                "impact": "High Impact",
                "effort": "Moderate",
                "action": "Set a hard alarm for 4:00 PM to step outside for a 15-minute nature walk.",
            })
        else:
            recommendations.append({
                "id": "rec-screen-healthy",
                "category": "Screen Time",
                "title": "Maintain Balanced Focus Intervals",
                "description": "Your screen time control is stable. Adopt the 50/10 focus cycle during upcoming deep-work or study blocks.",
                "impact": "Medium Impact",
                "effort": "Easy",
                "action": "Keep your smartphone out of arm's reach during focused reading or work sessions.",
            })

        # 2. Platform Specific Intervention
        most_used = summary.get("mostUsedPlatform", "Instagram")
        if most_used in ["Instagram", "TikTok / Reels", "YouTube"]:
            recommendations.append({
                "id": "rec-platform-batch",
                "category": "Digital Detox",
                "title": f"Batch {most_used} Checking Intervals",
                "description": f"You spend the largest share of time on {most_used}. Limit scrolling to two designated 20-minute windows daily.",
                "impact": "High Impact",
                "effort": "Moderate",
                "action": "Disable non-essential push notifications for this app in your mobile settings.",
            })

        # 3. Sleep & Nighttime
        recommendations.append({
            "id": "rec-sleep-sunset",
            "category": "Sleep Health",
            "title": "Implement Digital Sunset at 10:30 PM",
            "description": "Cease social media scrolling 60 minutes before bedtime. Blue display wavelength suppresses natural melatonin synthesis.",
            "impact": "High Impact",
            "effort": "Moderate",
            "action": "Turn on grayscale mode in phone accessibility settings after 9:30 PM.",
        })

        # 4. Cyber Resilience
        recommendations.append({
            "id": "rec-cyber-delayed",
            "category": "Cyber Safety",
            "title": "Apply the 24-Hour Delayed Reply Rule",
            "description": "When provoked in group chats or online comment threads, pause for 24 hours to prevent reactive escalation.",
            "impact": "High Impact",
            "effort": "Easy",
            "action": "Draft replies in private notes first rather than sending immediate public responses.",
        })

        # 5. Deep Focus Concentration
        recommendations.append({
            "id": "rec-focus-blocker",
            "category": "Deep Concentration",
            "title": "Eliminate Algorithmic Video Distractions",
            "description": "Browsing feeds while doing focused work or learning fractures attention span and doubles cognitive load.",
            "impact": "Medium Impact",
            "effort": "Easy",
            "action": "Use browser focus mode to hide video recommendation columns.",
        })

        # Persist recommendations and preserve completion state in MongoDB
        try:
            rec_coll = db_manager.get_collection("recommendations")
            existing_docs = await rec_coll.find({"userId": user_id}).to_list(length=50)
            completed_lookup = {d.get("recId"): bool(d.get("completed", False)) for d in existing_docs}

            now_iso = datetime.utcnow().isoformat()
            for item in recommendations:
                is_done = completed_lookup.get(item["id"], False)
                item["completed"] = is_done
                await rec_coll.update_one(
                    {"userId": user_id, "recId": item["id"]},
                    {
                        "$set": {
                            "userId": user_id,
                            "recId": item["id"],
                            "category": item["category"],
                            "title": item["title"],
                            "description": item["description"],
                            "impact": item["impact"],
                            "effort": item["effort"],
                            "action": item["action"],
                            "completed": is_done,
                            "updatedAt": now_iso,
                        },
                        "$setOnInsert": {"createdAt": now_iso},
                    },
                    upsert=True,
                )
        except Exception:
            for item in recommendations:
                item.setdefault("completed", False)

        return recommendations

    async def toggle_recommendation(self, user_id: str, rec_id: str) -> dict:
        rec_coll = db_manager.get_collection("recommendations")
        existing = await rec_coll.find_one({"userId": user_id, "recId": rec_id})
        now_iso = datetime.utcnow().isoformat()
        new_completed = not bool(existing.get("completed", False)) if existing else True
        await rec_coll.update_one(
            {"userId": user_id, "recId": rec_id},
            {
                "$set": {"completed": new_completed, "updatedAt": now_iso},
                "$setOnInsert": {"userId": user_id, "recId": rec_id, "createdAt": now_iso},
            },
            upsert=True,
        )
        return {"id": rec_id, "completed": new_completed}


recommendation_service = RecommendationService()
