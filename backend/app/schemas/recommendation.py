from pydantic import BaseModel
from typing import Optional

class RecommendationItem(BaseModel):
    id: str
    category: str
    title: str
    description: str
    impact: str
    effort: str
    action: Optional[str] = None
    completed: bool = False
