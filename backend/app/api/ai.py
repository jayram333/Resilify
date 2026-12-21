import uuid
from datetime import datetime
from fastapi import APIRouter, Depends
from backend.app.schemas.ai import SentimentRequest, SentimentResponse, CyberbullyingRequest, CyberbullyingResponse
from backend.app.services.auth_service import auth_service
from backend.app.ml.sentiment_service import sentiment_service
from backend.app.ml.cyberbullying_service import cyberbullying_service
from backend.app.database.connection import db_manager

router = APIRouter(prefix="/ai", tags=["AI & NLP Analysis"])

@router.post("/sentiment/analyze", response_model=SentimentResponse)
async def analyze_sentiment(req: SentimentRequest, current_user: dict = Depends(auth_service.get_current_user)):
    result = sentiment_service.analyze(req.text)
    if req.consent_to_store:
        coll = db_manager.get_collection("sentiment_analyses")
        await coll.insert_one({
            "_id": str(uuid.uuid4()),
            "userId": current_user["id"],
            "text": req.text,
            "sentiment": result["sentiment"],
            "confidence": result["confidence"],
            "createdAt": datetime.utcnow().isoformat()
        })
    return result

@router.get("/sentiment/history")
async def get_sentiment_history(current_user: dict = Depends(auth_service.get_current_user)):
    coll = db_manager.get_collection("sentiment_analyses")
    cursor = coll.find({"userId": current_user["id"]}, sort=[("createdAt", -1)], limit=20)
    docs = await cursor.to_list(length=20)
    return [
        {
            "id": str(d.get("_id")),
            "text": d.get("text", ""),
            "sentiment": d.get("sentiment", "neutral"),
            "confidence": d.get("confidence", 0.0),
            "createdAt": d.get("createdAt"),
        }
        for d in docs
    ]

@router.post("/cyberbullying/analyze", response_model=CyberbullyingResponse)
async def analyze_cyberbullying(req: CyberbullyingRequest, current_user: dict = Depends(auth_service.get_current_user)):
    result = cyberbullying_service.analyze(req.text)
    if req.consent_to_store:
        coll = db_manager.get_collection("cyberbullying_analyses")
        await coll.insert_one({
            "_id": str(uuid.uuid4()),
            "userId": current_user["id"],
            "text": req.text,
            "category": result["category"],
            "confidence": result["confidence"],
            "riskLevel": result["riskLevel"],
            "createdAt": datetime.utcnow().isoformat()
        })
    return result

@router.get("/cyberbullying/history")
async def get_cyberbullying_history(current_user: dict = Depends(auth_service.get_current_user)):
    coll = db_manager.get_collection("cyberbullying_analyses")
    cursor = coll.find({"userId": current_user["id"]}, sort=[("createdAt", -1)], limit=20)
    docs = await cursor.to_list(length=20)
    return [
        {
            "id": str(d.get("_id")),
            "text": d.get("text", ""),
            "category": d.get("category", "Non-bullying"),
            "confidence": d.get("confidence", 0.0),
            "riskLevel": d.get("riskLevel", "Low"),
            "createdAt": d.get("createdAt"),
        }
        for d in docs
    ]
