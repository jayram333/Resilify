from pydantic import BaseModel
from typing import Dict, List, Optional

class WellbeingScoreFactors(BaseModel):
    screenTimeControl: int
    usageConsistency: int
    goalAchievement: int
    breakFrequency: int
    emotionalBalance: int

class WellbeingScoreResponse(BaseModel):
    overallScore: int
    category: str
    factors: WellbeingScoreFactors
    formulaDescription: str
    improvementAreas: List[str]

class WellbeingRecalculateRequest(BaseModel):
    breakFrequency: int = 3
    stressLevel: int = 2
    sleepQuality: int = 4
