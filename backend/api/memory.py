"""
帝国知识库 - 记忆模块 API
Memory (Books & Reviews) API
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import date
from typing import List

from database import get_db
from models import Book, BookNote, Review
from schemas import (
    BookCreate, BookUpdate, BookResponse,
    BookNoteCreate, BookNoteResponse,
    ReviewCreate, ReviewUpdate, ReviewResponse
)

router = APIRouter()


# ============== 书籍管理 ==============

@router.get("/books", response_model=List[BookResponse], tags=["记忆"])
def get_books(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: str = Query(None, description="筛选阅读状态"),
    db: Session = Depends(get_db)
):
    """获取书籍列表"""
    query = db.query(Book)
    if status:
        query = query.filter(Book.status == status)
    
    books = query.order_by(Book.created_at.desc()).offset(skip).limit(limit).all()
    return books


@router.get("/books/recent", response_model=List[BookResponse], tags=["记忆"])
def get_recent_books(limit: int = Query(3, ge=1, le=10), db: Session = Depends(get_db)):
    """获取最近添加的书籍（首页展示用）"""
    books = db.query(Book).order_by(Book.created_at.desc()).limit(limit).all()
    return books


@router.get("/books/{book_id}", response_model=BookResponse, tags=["记忆"])
def get_book(book_id: int, db: Session = Depends(get_db)):
    """获取单本书籍详情"""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    return book


@router.post("/books", response_model=BookResponse, tags=["记忆"])
def create_book(book: BookCreate, db: Session = Depends(get_db)):
    """
    创建书籍记录
    
    - **title**: 书名（必填）
    - **author**: 作者
    - **isbn**: ISBN
    - **publisher**: 出版社
    - **status**: 阅读状态
    - **progress**: 阅读进度 (0-100)
    - **rating**: 评分 (1-5)
    """
    db_book = Book(**book.model_dump())
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


@router.put("/books/{book_id}", response_model=BookResponse, tags=["记忆"])
def update_book(book_id: int, book: BookUpdate, db: Session = Depends(get_db)):
    """更新书籍信息"""
    db_book = db.query(Book).filter(Book.id == book_id).first()
    if not db_book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    update_data = book.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_book, key, value)
    
    db.commit()
    db.refresh(db_book)
    return db_book


@router.delete("/books/{book_id}", tags=["记忆"])
def delete_book(book_id: int, db: Session = Depends(get_db)):
    """删除书籍"""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    db.delete(book)
    db.commit()
    return {"message": "书籍已删除"}


# ============== 读书笔记 ==============

@router.get("/notes", response_model=List[BookNoteResponse], tags=["记忆"])
def get_all_notes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """获取所有读书笔记"""
    notes = db.query(BookNote).offset(skip).limit(limit).all()
    return notes


@router.get("/books/{book_id}/notes", response_model=List[BookNoteResponse], tags=["记忆"])
def get_book_notes(book_id: int, db: Session = Depends(get_db)):
    """获取某本书的所有笔记"""
    notes = db.query(BookNote).filter(BookNote.book_id == book_id).all()
    return notes


@router.post("/notes", response_model=BookNoteResponse, tags=["记忆"])
def create_note(note: BookNoteCreate, db: Session = Depends(get_db)):
    """创建读书笔记（通用端点）"""
    db_note = BookNote(**note.model_dump())
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


@router.post("/books/{book_id}/notes", response_model=BookNoteResponse, tags=["记忆"])
def create_book_note(book_id: int, note: BookNoteCreate, db: Session = Depends(get_db)):
    """
    创建读书笔记
    
    - **content**: 笔记内容（必填）
    - **page_number**: 页码
    - **type**: 类型 (excerpt/note/review)
    """
    # 验证书籍存在
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    db_note = BookNote(**note.model_dump(), book_id=book_id)
    db.add(db_note)
    db.commit()
    db.refresh(db_note)
    return db_note


@router.delete("/notes/{note_id}", tags=["记忆"])
def delete_book_note(note_id: int, db: Session = Depends(get_db)):
    """删除读书笔记"""
    note = db.query(BookNote).filter(BookNote.id == note_id).first()
    if not note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    
    db.delete(note)
    db.commit()
    return {"message": "笔记已删除"}


@router.put("/notes/{note_id}", response_model=BookNoteResponse, tags=["记忆"])
def update_note(note_id: int, note: BookNoteCreate, db: Session = Depends(get_db)):
    """更新读书笔记"""
    db_note = db.query(BookNote).filter(BookNote.id == note_id).first()
    if not db_note:
        raise HTTPException(status_code=404, detail="笔记不存在")
    
    update_data = note.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_note, key, value)
    
    db.commit()
    db.refresh(db_note)
    return db_note


# ============== 复盘管理 ==============

@router.get("/reviews", response_model=List[ReviewResponse], tags=["记忆"])
def get_reviews(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    review_type: str = Query(None, description="筛选复盘类型"),
    db: Session = Depends(get_db)
):
    """获取复盘列表"""
    query = db.query(Review)
    if review_type:
        query = query.filter(Review.review_type == review_type)
    
    reviews = query.order_by(Review.review_date.desc()).offset(skip).limit(limit).all()
    return reviews


@router.get("/reviews/recent", response_model=List[ReviewResponse], tags=["记忆"])
def get_recent_reviews(limit: int = Query(2, ge=1, le=10), db: Session = Depends(get_db)):
    """获取最近复盘（首页展示用）"""
    reviews = db.query(Review).order_by(Review.review_date.desc()).limit(limit).all()
    return reviews


@router.get("/reviews/stats/summary", tags=["记忆"])
def get_review_stats(db: Session = Depends(get_db)):
    """获取复盘统计。"""
    from sqlalchemy import func
    from datetime import timedelta
    total = db.query(Review).count()
    by_type = db.query(Review.review_type, func.count(Review.id)).group_by(Review.review_type).all()
    this_week = db.query(Review).filter(Review.review_date >= date.today() - timedelta(days=7)).count()
    this_month = db.query(Review).filter(Review.review_date >= date.today() - timedelta(days=30)).count()
    return {"total": total, "by_type": dict(by_type), "this_week": this_week, "this_month": this_month}


@router.get("/reviews/{review_id}", response_model=ReviewResponse, tags=["记忆"])
def get_review(review_id: int, db: Session = Depends(get_db)):
    """获取单条复盘详情"""
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="复盘不存在")
    return review


@router.post("/reviews", response_model=ReviewResponse, tags=["记忆"])
def create_review(review: ReviewCreate, db: Session = Depends(get_db)):
    """
    创建复盘
    
    - **review_type**: 复盘类型 (daily/weekly/monthly)
    - **content**: 复盘内容（必填）
    - **review_date**: 复盘日期（默认今天）
    - **mood**: 情绪标签
    """
    db_review = Review(**review.model_dump())
    if db_review.review_date is None:
        db_review.review_date = date.today()
    
    db.add(db_review)
    db.commit()
    db.refresh(db_review)
    return db_review


@router.put("/reviews/{review_id}", response_model=ReviewResponse, tags=["记忆"])
def update_review(review_id: int, review: ReviewUpdate, db: Session = Depends(get_db)):
    """更新复盘"""
    db_review = db.query(Review).filter(Review.id == review_id).first()
    if not db_review:
        raise HTTPException(status_code=404, detail="复盘不存在")
    
    update_data = review.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_review, key, value)
    
    db.commit()
    db.refresh(db_review)
    return db_review


@router.delete("/reviews/{review_id}", tags=["记忆"])
def delete_review(review_id: int, db: Session = Depends(get_db)):
    """删除复盘"""
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="复盘不存在")
    
    db.delete(review)
    db.commit()
    return {"message": "复盘已删除"}

