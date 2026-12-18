"""
帝国知识库 - 资产模块 API
Asset Management API
"""
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session
from datetime import date
from typing import List
import os
import uuid

from database import get_db
from models import Asset, AssetImage
from schemas import AssetCreate, AssetUpdate, AssetResponse, AssetImageResponse

router = APIRouter()

# 上传目录配置
UPLOAD_DIR = "uploads/assets"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.get("/", response_model=List[AssetResponse], tags=["资产"])
def get_assets(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: str = Query(None, description="筛选状态"),
    db: Session = Depends(get_db)
):
    """获取资产列表"""
    query = db.query(Asset)
    if status:
        query = query.filter(Asset.status == status)
    
    assets = query.order_by(Asset.created_at.desc()).offset(skip).limit(limit).all()
    return assets


@router.get("/recent", response_model=List[AssetResponse], tags=["资产"])
def get_recent_assets(limit: int = Query(3, ge=1, le=10), db: Session = Depends(get_db)):
    """获取最近添加的资产（首页展示用）"""
    assets = db.query(Asset).order_by(Asset.created_at.desc()).limit(limit).all()
    return assets


@router.get("/stats/summary", tags=["资产"])
def get_asset_stats(db: Session = Depends(get_db)):
    """获取资产统计。"""
    from sqlalchemy import func
    total_value = db.query(func.sum(Asset.price)).scalar() or 0
    count = db.query(Asset).count()
    by_status = db.query(Asset.status, func.count(Asset.id)).group_by(Asset.status).all()
    by_frequency = db.query(Asset.usage_frequency, func.count(Asset.id)).group_by(Asset.usage_frequency).all()
    return {
        "total_value": total_value,
        "count": count,
        "by_status": dict(by_status),
        "by_frequency": dict(by_frequency),
    }


@router.get("/{asset_id}", response_model=AssetResponse, tags=["资产"])
def get_asset(asset_id: int, db: Session = Depends(get_db)):
    """获取单个资产详情"""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="资产不存在")
    return asset


@router.post("/", response_model=AssetResponse, tags=["资产"])
def create_asset(asset: AssetCreate, db: Session = Depends(get_db)):
    """
    创建新资产
    
    - **name**: 物品名称（必填）
    - **description**: 物品描述
    - **price**: 购买价格
    - **purchase_date**: 购买日期
    - **status**: 状态
    - **usage_frequency**: 使用频率
    """
    db_asset = Asset(**asset.model_dump())
    if db_asset.purchase_date is None:
        db_asset.purchase_date = date.today()
    
    db.add(db_asset)
    db.commit()
    db.refresh(db_asset)
    return db_asset


@router.put("/{asset_id}", response_model=AssetResponse, tags=["资产"])
def update_asset(asset_id: int, asset: AssetUpdate, db: Session = Depends(get_db)):
    """更新资产信息"""
    db_asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not db_asset:
        raise HTTPException(status_code=404, detail="资产不存在")
    
    update_data = asset.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_asset, key, value)
    
    db.commit()
    db.refresh(db_asset)
    return db_asset


@router.post("/{asset_id}/upload", response_model=AssetImageResponse, tags=["资产"])
async def upload_asset_image(
    asset_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    上传资产图片
    
    支持格式：jpg, jpeg, png, webp
    """
    # 验证资产存在
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="资产不存在")
    
    # 验证文件类型
    allowed_types = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="不支持的文件格式")
    
    # 生成唯一文件名
    ext = file.filename.split(".")[-1] if "." in file.filename else "jpg"
    filename = f"{uuid.uuid4()}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    
    # 保存文件
    try:
        with open(filepath, "wb") as f:
            content = await file.read()
            f.write(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存失败：{str(e)}")
    
    # 创建图片记录（第一张设为封面）
    existing_images = db.query(AssetImage).filter(AssetImage.asset_id == asset_id).all()
    is_cover = len(existing_images) == 0
    
    db_image = AssetImage(
        asset_id=asset_id,
        image_path=f"/uploads/assets/{filename}",
        is_cover=is_cover
    )
    db.add(db_image)
    db.commit()
    db.refresh(db_image)
    
    return db_image


@router.delete("/{asset_id}", tags=["资产"])
def delete_asset(asset_id: int, db: Session = Depends(get_db)):
    """删除资产及其图片"""
    asset = db.query(Asset).filter(Asset.id == asset_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="资产不存在")
    
    # 删除关联图片文件
    for image in asset.images:
        stored_path = image.image_path or ""
        file_path = stored_path if os.path.isabs(stored_path) else os.path.join(UPLOAD_DIR, os.path.basename(stored_path))
        if os.path.exists(file_path):
            os.remove(file_path)
    
    db.delete(asset)
    db.commit()
    return {"message": "资产已删除"}

