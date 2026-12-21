from pydantic import BaseModel
from typing import Optional, Dict

class SentimentRequest(BaseModel):
    text: str
    consent_to_store: bool = True

class SentimentResponse(BaseModel):
    sentiment: str
    confidence: float
    summary: str
    suggestion: str
    scores: Dict[str, float]

class CyberbullyingRequest(BaseModel):
    text: str
    consent_to_store: bool = True

class CyberbullyingResponse(BaseModel):
    category: str
    confidence: float
    riskLevel: str
    safeResponse: str
    limitations: str
    categoryBreakdown: Dict[str, float]
