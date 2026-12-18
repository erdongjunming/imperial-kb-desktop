"""
帝国知识库 - 记忆模块 Obsidian 同步 API
Memory Module Obsidian Sync API
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import get_db
from models import Book, BookNote, Review
from schemas import BookCreate, BookUpdate, BookNoteCreate, ReviewCreate
from services.memory_obsidian_sync import (
    VAULT_ROOT,
    export_book_to_obsidian,
    export_note_to_obsidian,
    export_review_to_obsidian,
    scan_obsidian_for_books,
    scan_obsidian_for_notes,
    scan_obsidian_for_reviews,
    get_sync_status,
    ensure_directories,
)

router = APIRouter()


# ============== 同步状态 ==============

@router.get("/status", tags=["📝 记忆 Obsidian 同步"])
def get_status():
    """获取同步状态"""
    return get_sync_status()


# ============== 书籍同步 ==============

@router.get("/books/scan", tags=["📝 记忆 Obsidian 同步"])
def scan_books_from_obsidian(db: Session = Depends(get_db)):
    """
    从 Obsidian 扫描书籍
    返回 Obsidian 中所有标记为 IKA 书籍的笔记
    """
    books = scan_obsidian_for_books()
    return {
        'count': len(books),
        'books': books,
    }


@router.post("/books/sync", tags=["📝 记忆 Obsidian 同步"])
def sync_books_to_obsidian(
    book_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    同步书籍到 Obsidian
    
    - 如果提供 book_id：同步单本书
    - 如果不提供：同步所有书籍
    """
    ensure_directories()
    
    if book_id:
        books = db.query(Book).filter(Book.id == book_id).all()
        if not books:
            raise HTTPException(status_code=404, detail="书籍不存在")
    else:
        books = db.query(Book).all()
    
    results = []
    for book in books:
        try:
            filepath = export_book_to_obsidian({
                'id': book.id,
                'title': book.title,
                'author': book.author,
                'isbn': book.isbn,
                'publisher': book.publisher,
                'status': book.status,
                'progress': book.progress,
                'rating': book.rating,
                'tags': book.tags,
            })
            results.append({
                'book_id': book.id,
                'title': book.title,
                'filepath': filepath,
                'status': 'success',
            })
        except Exception as e:
            results.append({
                'book_id': book.id,
                'title': book.title,
                'error': str(e),
                'status': 'failed',
            })
    
    return {
        'total': len(books),
        'success': len([r for r in results if r['status'] == 'success']),
        'failed': len([r for r in results if r['status'] == 'failed']),
        'results': results,
    }


@router.get("/books/{book_id}/obsidian", tags=["📝 记忆 Obsidian 同步"])
def get_book_obsidian_path(book_id: int, db: Session = Depends(get_db)):
    """获取书籍在 Obsidian 中的文件路径"""
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="书籍不存在")
    
    # 扫描 Obsidian 查找匹配的书籍
    obsidian_books = scan_obsidian_for_books()
    for ob in obsidian_books:
        if ob.get('ika_id') == book_id:
            return {
                'book_id': book_id,
                'title': book.title,
                'filepath': ob['filepath'],
                'filename': ob['filename'],
                'exists': True,
            }
    
    return {
        'book_id': book_id,
        'title': book.title,
        'exists': False,
        'message': '书籍尚未同步到 Obsidian',
    }


# ============== 笔记同步 ==============

@router.get("/notes/scan", tags=["📝 记忆 Obsidian 同步"])
def scan_notes_from_obsidian(db: Session = Depends(get_db)):
    """从 Obsidian 扫描读书笔记"""
    notes = scan_obsidian_for_notes()
    return {
        'count': len(notes),
        'notes': notes,
    }


@router.post("/notes/sync", tags=["📝 记忆 Obsidian 同步"])
def sync_notes_to_obsidian(
    note_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    同步读书笔记到 Obsidian
    
    - 如果提供 note_id：同步单条笔记
    - 如果不提供：同步所有笔记
    """
    ensure_directories()
    
    if note_id:
        notes = db.query(BookNote).filter(BookNote.id == note_id).all()
        if not notes:
            raise HTTPException(status_code=404, detail="笔记不存在")
    else:
        notes = db.query(BookNote).all()
    
    results = []
    for note in notes:
        try:
            # 获取书籍标题
            book = db.query(Book).filter(Book.id == note.book_id).first()
            book_title = book.title if book else f"书籍_{note.book_id}"
            
            filepath = export_note_to_obsidian({
                'id': note.id,
                'book_id': note.book_id,
                'content': note.content,
                'page_number': note.page_number,
                'type': note.type,
                'created_at': note.created_at.isoformat() if note.created_at else None,
            }, book_title)
            
            results.append({
                'note_id': note.id,
                'book_title': book_title,
                'filepath': filepath,
                'status': 'success',
            })
        except Exception as e:
            results.append({
                'note_id': note.id,
                'error': str(e),
                'status': 'failed',
            })
    
    return {
        'total': len(notes),
        'success': len([r for r in results if r['status'] == 'success']),
        'failed': len([r for r in results if r['status'] == 'failed']),
        'results': results,
    }


# ============== 复盘同步 ==============

@router.get("/reviews/scan", tags=["📝 记忆 Obsidian 同步"])
def scan_reviews_from_obsidian():
    """从 Obsidian 扫描复盘笔记"""
    reviews = scan_obsidian_for_reviews()
    return {
        'count': len(reviews),
        'reviews': reviews,
    }


@router.post("/reviews/sync", tags=["📝 记忆 Obsidian 同步"])
def sync_reviews_to_obsidian(
    review_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """
    同步复盘到 Obsidian
    
    - 如果提供 review_id：同步单条复盘
    - 如果不提供：同步所有复盘
    """
    ensure_directories()
    
    if review_id:
        reviews = db.query(Review).filter(Review.id == review_id).all()
        if not reviews:
            raise HTTPException(status_code=404, detail="复盘不存在")
    else:
        reviews = db.query(Review).all()
    
    results = []
    for review in reviews:
        try:
            filepath = export_review_to_obsidian({
                'id': review.id,
                'review_date': review.review_date.isoformat() if review.review_date else None,
                'review_type': review.review_type,
                'content': review.content,
                'mood': review.mood,
                'tags': review.tags,
                'created_at': review.created_at.isoformat() if review.created_at else None,
            })
            
            results.append({
                'review_id': review.id,
                'review_type': review.review_type,
                'review_date': review.review_date.isoformat() if review.review_date else None,
                'filepath': filepath,
                'status': 'success',
            })
        except Exception as e:
            results.append({
                'review_id': review.id,
                'error': str(e),
                'status': 'failed',
            })
    
    return {
        'total': len(reviews),
        'success': len([r for r in results if r['status'] == 'success']),
        'failed': len([r for r in results if r['status'] == 'failed']),
        'results': results,
    }


# ============== 双向同步 ==============

@router.post("/sync/all", tags=["📝 记忆 Obsidian 同步"])
def sync_all_to_obsidian(db: Session = Depends(get_db)):
    """
    一键同步所有数据到 Obsidian
    包括：书籍、读书笔记、复盘
    """
    ensure_directories()
    
    # 同步书籍
    books = db.query(Book).all()
    book_results = []
    for book in books:
        try:
            filepath = export_book_to_obsidian({
                'id': book.id,
                'title': book.title,
                'author': book.author,
                'isbn': book.isbn,
                'publisher': book.publisher,
                'status': book.status,
                'progress': book.progress,
                'rating': book.rating,
                'tags': book.tags,
            })
            book_results.append({'id': book.id, 'title': book.title, 'filepath': filepath, 'status': 'success'})
        except Exception as e:
            book_results.append({'id': book.id, 'title': book.title, 'error': str(e), 'status': 'failed'})
    
    # 同步笔记
    notes = db.query(BookNote).all()
    note_results = []
    for note in notes:
        try:
            book = db.query(Book).filter(Book.id == note.book_id).first()
            book_title = book.title if book else f"书籍_{note.book_id}"
            filepath = export_note_to_obsidian({
                'id': note.id,
                'book_id': note.book_id,
                'content': note.content,
                'page_number': note.page_number,
                'type': note.type,
                'created_at': note.created_at.isoformat() if note.created_at else None,
            }, book_title)
            note_results.append({'id': note.id, 'book_title': book_title, 'filepath': filepath, 'status': 'success'})
        except Exception as e:
            note_results.append({'id': note.id, 'error': str(e), 'status': 'failed'})
    
    # 同步复盘
    reviews = db.query(Review).all()
    review_results = []
    for review in reviews:
        try:
            filepath = export_review_to_obsidian({
                'id': review.id,
                'review_date': review.review_date.isoformat() if review.review_date else None,
                'review_type': review.review_type,
                'content': review.content,
                'mood': review.mood,
                'tags': review.tags,
                'created_at': review.created_at.isoformat() if review.created_at else None,
            })
            review_results.append({
                'id': review.id, 
                'review_type': review.review_type,
                'review_date': review.review_date.isoformat() if review.review_date else None,
                'filepath': filepath, 
                'status': 'success'
            })
        except Exception as e:
            review_results.append({'id': review.id, 'error': str(e), 'status': 'failed'})
    
    return {
        'books': {
            'total': len(books),
            'success': len([r for r in book_results if r['status'] == 'success']),
            'results': book_results,
        },
        'notes': {
            'total': len(notes),
            'success': len([r for r in note_results if r['status'] == 'success']),
            'results': note_results,
        },
        'reviews': {
            'total': len(reviews),
            'success': len([r for r in review_results if r['status'] == 'success']),
            'results': review_results,
        },
    }


@router.get("/sync/from-obsidian", tags=["📝 记忆 Obsidian 同步"])
def sync_from_obsidian(db: Session = Depends(get_db)):
    """
    从 Obsidian 导入数据
    返回 Obsidian 中所有 IKA 标记的数据
    """
    books = scan_obsidian_for_books()
    notes = scan_obsidian_for_notes()
    reviews = scan_obsidian_for_reviews()
    
    return {
        'books': {
            'count': len(books),
            'data': books,
        },
        'notes': {
            'count': len(notes),
            'data': notes,
        },
        'reviews': {
            'count': len(reviews),
            'data': reviews,
        },
    }