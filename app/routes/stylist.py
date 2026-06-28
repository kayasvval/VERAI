from fastapi import APIRouter, Depends, HTTPException
import re
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.user import User
from app.models.clothing import Clothing
from app.models.recommendation import Recommendation
from app.services.ai_service import AIService
from app.core.deps import get_current_user
from pydantic import BaseModel

router = APIRouter()


def _normalize_text(value: str) -> str:
    return (value or "").strip().lower()


def _parse_item_ids(raw_ids) -> list[int]:
    parsed = []
    seen = set()
    for raw in raw_ids or []:
        try:
            item_id = int(raw)
        except (TypeError, ValueError):
            continue
        if item_id not in seen:
            seen.add(item_id)
            parsed.append(item_id)
    return parsed


def _fallback_match_items(closet: list[Clothing], content: str) -> list[Clothing]:
    content_norm = _normalize_text(content)
    if not content_norm:
        return closet[:4]

    scored = []
    for item in closet:
        score = 0
        name = _normalize_text(item.name)
        category = _normalize_text(item.category)
        color = _normalize_text(item.color or "")

        if name and name in content_norm:
            score += 5
        if category and re.search(rf"\b{re.escape(category)}\b", content_norm):
            score += 3
        if color and re.search(rf"\b{re.escape(color)}\b", content_norm):
            score += 2

        for tag in item.style_tags or []:
            tag_norm = _normalize_text(tag)
            if tag_norm and tag_norm in content_norm:
                score += 1

        scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [item for score, item in scored if score > 0][:4]
    if top:
        return top

    # If no textual signal exists, pick a balanced subset by category.
    by_category = {}
    for item in closet:
        by_category.setdefault(item.category or "other", []).append(item)
    picked = []
    for _, items in by_category.items():
        picked.append(items[0])
        if len(picked) >= 5:
            break
    if len(picked) < 5:
        for item in closet:
            if item not in picked:
                picked.append(item)
            if len(picked) >= 5:
                break
    return picked


def _serialize_item(item: Clothing) -> dict:
    return {
        "id": item.id,
        "name": item.name or f"Parca {item.id}",
        "category": item.category or "other",
        "color": item.color or "Bilinmiyor",
        "fabric": item.fabric or "Bilinmiyor",
        "style_tags": item.style_tags or [],
        "image_url": item.image_url or "",
    }

class RecommendRequest(BaseModel):
    weather: str
    style: str
    regenerate: bool = False
    item_ids: list[int] = []
    favorite_only: bool = False
    language: str = "tr"

@router.post("/recommend")
async def recommend_outfit(
    req: RecommendRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get all clothes for this user
    closet_query = db.query(Clothing).filter(Clothing.user_id == current_user.id)
    if req.favorite_only:
        closet_query = closet_query.filter(Clothing.is_favorite == True)
    if req.item_ids:
        unique_ids = list({int(item_id) for item_id in req.item_ids if item_id})
        closet_query = closet_query.filter(Clothing.id.in_(unique_ids))
    closet = closet_query.all()
    
    if not closet:
        detail = "Secilen urunlerde kombin olusturmak icin parca bulunamadi."
        if req.favorite_only:
            detail = "Favori urun bulunamadi. Once gardiroptan favori sec."
        raise HTTPException(status_code=400, detail=detail)
    
    # Get recommendation from AI
    try:
        suggestion = AIService.suggest_outfit(
            req.weather,
            req.style,
            closet,
            req.regenerate,
            req.language,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Stylist Hatası: {str(e)}")
    
    unique_item_ids = _parse_item_ids(suggestion.get("item_ids"))

    referenced_items = [item for item in closet if item.id in unique_item_ids]
    if not referenced_items:
        referenced_items = _fallback_match_items(closet, suggestion.get("content", ""))
        unique_item_ids = [item.id for item in referenced_items]
    else:
        # Keep ordering aligned with AI-provided IDs.
        order_map = {item_id: idx for idx, item_id in enumerate(unique_item_ids)}
        referenced_items.sort(key=lambda item: order_map.get(item.id, 999))

    # Save recommendation
    new_rec = Recommendation(
        user_id=current_user.id,
        weather_info=req.weather,
        style_preference=req.style,
        content=suggestion.get("content"),
        suggested_item_ids=unique_item_ids
    )
    
    db.add(new_rec)
    db.commit()
    db.refresh(new_rec)
    
    return {
        "id": new_rec.id,
        "weather_info": new_rec.weather_info,
        "style_preference": new_rec.style_preference,
        "content": new_rec.content,
        "suggested_item_ids": unique_item_ids,
        "created_at": new_rec.created_at,
        "referenced_items": [_serialize_item(item) for item in referenced_items],
    }

@router.get("/history")
def get_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Recommendation).filter(Recommendation.user_id == current_user.id).order_by(Recommendation.created_at.desc()).all()
