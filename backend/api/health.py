"""
帝国知识库 - 健康模块 API
Health Records API
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import date, timedelta
from typing import List
from sqlalchemy import func

from database import get_db
from models import HealthRecord
from schemas import HealthRecordCreate, HealthRecordUpdate, HealthRecordResponse, HealthStats

router = APIRouter()


@router.get("/", response_model=List[HealthRecordResponse], tags=["生命"])
def get_health_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取健康记录列表（按日期倒序）"""
    records = db.query(HealthRecord).order_by(
        HealthRecord.record_date.desc()
    ).offset(skip).limit(limit).all()
    return records


@router.get("/latest", response_model=HealthRecordResponse, tags=["生命"])
def get_latest_record(db: Session = Depends(get_db)):
    """获取最新一次健康记录"""
    record = db.query(HealthRecord).order_by(
        HealthRecord.record_date.desc()
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="暂无健康记录")
    return record


@router.get("/trend", response_model=List[HealthRecordResponse], tags=["生命"])
def get_health_trend(
    days: int = Query(30, ge=1, le=365, description="天数"),
    db: Session = Depends(get_db)
):
    """
    获取健康趋势
    
    返回最近 N 天的健康记录
    """
    start_date = date.today() - timedelta(days=days)
    records = db.query(HealthRecord).filter(
        HealthRecord.record_date >= start_date
    ).order_by(HealthRecord.record_date).all()
    return records


@router.post("/", response_model=HealthRecordResponse, tags=["生命"])
def create_health_record(record: HealthRecordCreate, db: Session = Depends(get_db)):
    """
    创建健康记录
    
    - **record_date**: 记录日期（默认今天）
    - **weight**: 体重 (kg)
    - **height**: 身高 (cm)
    - **body_fat**: 体脂率 (%)
    - **sleep_hours**: 睡眠时长 (h)
    - **sleep_quality**: 睡眠质量 (1-5)
    - **steps**: 步数
    - **heart_rate**: 心率 (bpm)
    """
    db_record = HealthRecord(**record.model_dump())
    if db_record.record_date is None:
        db_record.record_date = date.today()
    
    db.add(db_record)
    db.commit()
    db.refresh(db_record)
    return db_record


@router.get("/stats/summary", response_model=HealthStats, tags=["生命"])
def get_health_stats(db: Session = Depends(get_db)):
    """获取健康统计。"""
    stats = db.query(
        func.avg(HealthRecord.weight).label('avg_weight'),
        func.avg(HealthRecord.sleep_hours).label('avg_sleep'),
        func.avg(HealthRecord.body_fat).label('avg_body_fat'),
    ).first()
    total = db.query(HealthRecord).count()
    return HealthStats(
        avg_weight=round(stats.avg_weight, 2) if stats.avg_weight is not None else None,
        avg_sleep=round(stats.avg_sleep, 2) if stats.avg_sleep is not None else None,
        avg_body_fat=round(stats.avg_body_fat, 2) if stats.avg_body_fat is not None else None,
        total_records=total,
    )


@router.get("/stats/daily", tags=["生命"])
def get_daily_stats(target_date: date = Query(None, description="目标日期，默认今天"), db: Session = Depends(get_db)):
    """获取指定日期的健康数据。"""
    target_date = target_date or date.today()
    record = db.query(HealthRecord).filter(HealthRecord.record_date == target_date).first()
    if not record:
        return {"message": f"{target_date} 暂无记录"}
    return {
        "date": target_date,
        "weight": record.weight,
        "sleep_hours": record.sleep_hours,
        "sleep_quality": record.sleep_quality,
        "steps": record.steps,
        "heart_rate": record.heart_rate,
    }


@router.get("/{record_id}", response_model=HealthRecordResponse, tags=["生命"])
def get_health_record(record_id: int, db: Session = Depends(get_db)):
    """获取单条健康记录"""
    record = db.query(HealthRecord).filter(HealthRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    return record


@router.put("/{record_id}", response_model=HealthRecordResponse, tags=["生命"])
def update_health_record(
    record_id: int,
    record: HealthRecordUpdate,
    db: Session = Depends(get_db)
):
    """更新健康记录"""
    db_record = db.query(HealthRecord).filter(HealthRecord.id == record_id).first()
    if not db_record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    update_data = record.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_record, key, value)
    
    db.commit()
    db.refresh(db_record)
    return db_record


@router.delete("/{record_id}", tags=["生命"])
def delete_health_record(record_id: int, db: Session = Depends(get_db)):
    """删除健康记录"""
    record = db.query(HealthRecord).filter(HealthRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    
    db.delete(record)
    db.commit()
    return {"message": "记录已删除"}

