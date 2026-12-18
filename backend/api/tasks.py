"""
帝国知识库 - API 路由
API Routes for Imperial Knowledge Archive
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from typing import List

from database import get_db
from models import Task
from schemas import TaskCreate, TaskUpdate, TaskResponse

router = APIRouter()


@router.get("/", response_model=List[TaskResponse], tags=["指令"])
def get_tasks(
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(50, ge=1, le=100, description="返回数量"),
    completed: bool = Query(None, description="筛选完成状态"),
    category: str = Query(None, description="筛选分类"),
    db: Session = Depends(get_db)
):
    """
    获取任务列表
    
    - **skip**: 跳过前 N 条
    - **limit**: 最多返回 N 条
    - **completed**: 筛选完成/未完成
    - **category**: 筛选分类
    """
    query = db.query(Task)
    
    if completed is not None:
        query = query.filter(Task.completed == completed)
    if category:
        query = query.filter(Task.category == category)
    
    tasks = query.order_by(Task.created_at.desc()).offset(skip).limit(limit).all()
    return tasks


@router.get("/today", response_model=List[TaskResponse], tags=["指令"])
def get_today_tasks(db: Session = Depends(get_db)):
    """
    获取今日任务
    
    返回今日到期且未完成的任务（最多 5 条）
    """
    today = date.today()
    tomorrow = today + timedelta(days=1)
    
    tasks = db.query(Task).filter(
        Task.due_date >= today,
        Task.due_date < tomorrow,
        Task.completed == False
    ).order_by(Task.priority.desc()).limit(5).all()
    
    return tasks


@router.get("/pending", response_model=List[TaskResponse], tags=["指令"])
def get_pending_tasks(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db)):
    """
    获取待办任务
    
    返回未完成任务（按优先级排序）
    """
    tasks = db.query(Task).filter(
        Task.completed == False
    ).order_by(Task.priority.desc(), Task.due_date.asc()).limit(limit).all()
    
    return tasks


@router.post("/", response_model=TaskResponse, tags=["指令"])
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    """
    创建新任务
    
    - **title**: 任务标题（必填）
    - **description**: 任务描述
    - **priority**: 优先级 (high/medium/low)
    - **due_date**: 截止日期
    - **category**: 分类
    """
    db_task = Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@router.get("/stats/summary", tags=["指令"])
def get_task_stats(db: Session = Depends(get_db)):
    """获取任务统计。"""
    total = db.query(Task).count()
    completed = db.query(Task).filter(Task.completed == True).count()
    pending = db.query(Task).filter(Task.completed == False).count()
    overdue = db.query(Task).filter(Task.completed == False, Task.due_date < date.today()).count()
    return {"total": total, "completed": completed, "pending": pending, "overdue": overdue}


@router.get("/{task_id}", response_model=TaskResponse, tags=["指令"])
def get_task(task_id: int, db: Session = Depends(get_db)):
    """获取单个任务详情"""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.put("/{task_id}", response_model=TaskResponse, tags=["指令"])
def update_task(task_id: int, task: TaskUpdate, db: Session = Depends(get_db)):
    """
    更新任务
    
    可更新任意字段
    """
    db_task = db.query(Task).filter(Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    update_data = task.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_task, key, value)
    
    db.commit()
    db.refresh(db_task)
    return db_task


@router.put("/{task_id}/toggle", response_model=TaskResponse, tags=["指令"])
def toggle_task(task_id: int, db: Session = Depends(get_db)):
    """
    切换任务完成状态
    
    完成 ↔ 未完成
    """
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task.completed = not task.completed
    if task.completed:
        task.completed_at = datetime.utcnow()
    else:
        task.completed_at = None
    
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", tags=["指令"])
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """删除任务"""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    db.delete(task)
    db.commit()
    return {"message": "任务已删除"}

