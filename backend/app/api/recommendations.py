from fastapi import APIRouter, Depends
from typing import List
from backend.app.schemas.recommendation import RecommendationItem
from backend.app.services.auth_service import auth_service
from backend.app.services.recommendation_service import recommendation_service

router = APIRouter(prefix="/recommendations", tags=["Personalized Recommendations"])


@router.get("", response_model=List[RecommendationItem])
async def get_recommendations(current_user: dict = Depends(auth_service.get_current_user)):
    return await recommendation_service.generate_recommendations(current_user["id"])


@router.post("/generate", response_model=List[RecommendationItem])
async def generate_recommendations(current_user: dict = Depends(auth_service.get_current_user)):
    return await recommendation_service.generate_recommendations(current_user["id"])


@router.patch("/{rec_id}/toggle")
async def toggle_recommendation(rec_id: str, current_user: dict = Depends(auth_service.get_current_user)):
    return await recommendation_service.toggle_recommendation(current_user["id"], rec_id)
