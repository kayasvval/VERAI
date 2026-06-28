from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db import get_db
from app.models.clothing import Clothing
from app.models.user import User
from app.services.ai_service import AIService
import shutil
import os
import uuid
import logging
from app.core.deps import get_current_user
from app.core.config import UPLOADS_DIR

router = APIRouter()
logger = logging.getLogger(__name__)


class BulkDeleteRequest(BaseModel):
    item_ids: List[int]


class UpdateClothingRequest(BaseModel):
    name: str | None = None
    category: str | None = None
    color: str | None = None
    fabric: str | None = None


def _save_and_analyze_file(file: UploadFile, current_user: User, db: Session) -> Clothing:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

    file_ext = os.path.splitext(file.filename)[1]
    file_name = f"{uuid.uuid4()}{file_ext}"
    file_path = str(UPLOADS_DIR / file_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        analysis = AIService.analyze_clothing(file_path)
    except Exception as e:
        logger.exception("AI analysis failed: %s", e)
        analysis = {
            "category": "top",
            "name": file.filename,
            "color": "Unknown",
            "fabric": "Unknown",
            "style_tags": [],
        }

    new_item = Clothing(
        name=analysis.get("name", file.filename),
        category=analysis.get("category", "top"),
        color=analysis.get("color"),
        fabric=analysis.get("fabric"),
        style_tags=analysis.get("style_tags"),
        image_url=f"/uploads/{file_name}",
        user_id=current_user.id
    )

    db.add(new_item)
    db.flush()
    db.refresh(new_item)
    return new_item


@router.post("/upload")
async def upload_clothing(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    item = _save_and_analyze_file(file, current_user, db)
    db.commit()
    return item


@router.post("/upload/multiple")
async def upload_multiple_clothing(
    files: List[UploadFile] = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not files:
        raise HTTPException(status_code=400, detail="En az bir görsel seçmelisin.")

    created_items = []
    try:
        for file in files:
            created_items.append(_save_and_analyze_file(file, current_user, db))
        db.commit()
    except Exception as e:
        db.rollback()
        logger.exception("Multi upload failed: %s", e)
        raise HTTPException(status_code=500, detail="Toplu yükleme sırasında hata oluştu.")

    return {"items": created_items, "count": len(created_items)}

@router.get("/")
def list_clothes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Clothing).filter(Clothing.user_id == current_user.id).all()


@router.post("/{item_id}/favorite")
def toggle_favorite(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(Clothing).filter(Clothing.id == item_id, Clothing.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    item.is_favorite = not bool(item.is_favorite)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "is_favorite": item.is_favorite}


@router.api_route("/{item_id}", methods=["PUT", "POST"])
def update_clothing(
    item_id: int,
    payload: UpdateClothingRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(Clothing).filter(Clothing.id == item_id, Clothing.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    if payload.name is not None:
        item.name = payload.name.strip() or item.name
    if payload.category is not None:
        item.category = payload.category.strip() or item.category
    if payload.color is not None:
        item.color = payload.color.strip() or item.color
    if payload.fabric is not None:
        item.fabric = payload.fabric.strip() or item.fabric

    db.commit()
    db.refresh(item)
    return item

@router.delete("/{item_id}")
def delete_clothing(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(Clothing).filter(Clothing.id == item_id, Clothing.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    
    # Delete image file if exists
    if item.image_url:
        image_name = os.path.basename(item.image_url)
        path = UPLOADS_DIR / image_name
        if path.exists():
            path.unlink()
            
    db.delete(item)
    db.commit()
    return {"message": "Item deleted"}


@router.post("/bulk-delete")
def bulk_delete_clothing(
    payload: BulkDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item_ids = list({int(item_id) for item_id in payload.item_ids if item_id})
    if not item_ids:
        raise HTTPException(status_code=400, detail="Silinecek urun secilmedi.")

    items = (
        db.query(Clothing)
        .filter(Clothing.user_id == current_user.id, Clothing.id.in_(item_ids))
        .all()
    )
    deleted_count = 0
    for item in items:
        if item.image_url and item.image_url.startswith("/uploads/"):
            image_name = os.path.basename(item.image_url)
            path = UPLOADS_DIR / image_name
            if path.exists():
                path.unlink()
        db.delete(item)
        deleted_count += 1

    db.commit()
    return {"message": "Success", "deleted_count": deleted_count}
