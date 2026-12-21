from pydantic import BaseModel
from typing import List, Dict, Any, Optional

class PlatformStat(BaseModel):
    name: str
    value: float

class DayProgress(BaseModel):
    day: str
    hours: float
    score: int
    minutes: int = 0

class DashboardAnalyticsResponse(BaseModel):
    dailyScreenTime: str
    todayTotalMinutes: int = 0
    todayTotalSeconds: int = 0
    lastSyncTimestamp: Optional[str] = None
    weeklyAverage: str
    wellbeingScore: int
    scoreCategory: str
    sentimentSummary: Dict[str, int]
    cyberbullyingStats: Dict[str, int]
    weeklyProgress: List[DayProgress]
    platformDistribution: List[PlatformStat]
    recommendations: List[Dict[str, Any]]
    recentActivities: List[Dict[str, Any]]
    connectedDevicesCount: int = 0
    exceededLimitsCount: int = 0
    mostUsedPlatform: str = "None"
