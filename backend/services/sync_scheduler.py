"""
帝国知识库 - 定时同步调度器
Scheduled Sync Scheduler for Memory-Obsidian Sync
"""
import os
import sys
import time
import threading
from datetime import datetime, timedelta
from typing import Optional, Callable

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy.orm import Session
from database import get_db
from models import Book, BookNote, Review
from services.memory_obsidian_sync import (
    scan_obsidian_for_books,
    scan_obsidian_for_notes,
    scan_obsidian_for_reviews,
    export_book_to_obsidian,
    export_note_to_obsidian,
    export_review_to_obsidian,
)


class SyncScheduler:
    """
    定时同步调度器
    
    功能：
    1. 定时从 IKA 数据库导出到 Obsidian（IKA → Obsidian）
    2. 定时从 Obsidian 扫描变更（Obsidian → IKA）
    3. 可配置的扫描间隔
    """
    
    def __init__(self, export_interval_minutes: int = 5, scan_interval_minutes: int = 10):
        """
        初始化调度器
        
        Args:
            export_interval_minutes: IKA → Obsidian 导出间隔（分钟）
            scan_interval_minutes: Obsidian → IKA 扫描间隔（分钟）
        """
        self.export_interval = export_interval_minutes * 60
        self.scan_interval = scan_interval_minutes * 60
        
        self.export_thread: Optional[threading.Thread] = None
        self.scan_thread: Optional[threading.Thread] = None
        
        self.running = False
        self._stop_event = threading.Event()
        self.last_export_time: Optional[datetime] = None
        self.last_scan_time: Optional[datetime] = None
        
        # 回调函数
        self.on_export_complete: Optional[Callable] = None
        self.on_scan_complete: Optional[Callable] = None
        self.on_error: Optional[Callable] = None
    
    def _get_db_session(self) -> Session:
        """获取数据库会话"""
        return next(get_db())
    
    def _export_to_obsidian(self):
        """导出所有数据到 Obsidian"""
        try:
            db = self._get_db_session()
            
            # 导出书籍
            books = db.query(Book).all()
            for book in books:
                try:
                    export_book_to_obsidian({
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
                except Exception as e:
                    if self.on_error:
                        self.on_error(f"导出书籍失败：{book.title} - {e}")
            
            # 导出笔记
            notes = db.query(BookNote).all()
            for note in notes:
                try:
                    book = db.query(Book).filter(Book.id == note.book_id).first()
                    book_title = book.title if book else f"书籍_{note.book_id}"
                    export_note_to_obsidian({
                        'id': note.id,
                        'book_id': note.book_id,
                        'content': note.content,
                        'page_number': note.page_number,
                        'type': note.type,
                        'created_at': note.created_at.isoformat() if note.created_at else None,
                    }, book_title)
                except Exception as e:
                    if self.on_error:
                        self.on_error(f"导出笔记失败：{e}")
            
            # 导出复盘
            reviews = db.query(Review).all()
            for review in reviews:
                try:
                    export_review_to_obsidian({
                        'id': review.id,
                        'review_date': review.review_date.isoformat() if review.review_date else None,
                        'review_type': review.review_type,
                        'content': review.content,
                        'mood': review.mood,
                        'tags': review.tags,
                        'created_at': review.created_at.isoformat() if review.created_at else None,
                    })
                except Exception as e:
                    if self.on_error:
                        self.on_error(f"导出复盘失败：{e}")
            
            self.last_export_time = datetime.now()
            
            if self.on_export_complete:
                self.on_export_complete({
                    'books': len(books),
                    'notes': len(notes),
                    'reviews': len(reviews),
                    'timestamp': self.last_export_time.isoformat(),
                })
            
            db.close()
            
        except Exception as e:
            if self.on_error:
                self.on_error(f"导出任务失败：{e}")
    
    def _scan_from_obsidian(self):
        """从 Obsidian 扫描变更"""
        try:
            db = self._get_db_session()
            
            # 扫描书籍
            obsidian_books = scan_obsidian_for_books()
            
            # 扫描笔记
            obsidian_notes = scan_obsidian_for_notes()
            
            # 扫描复盘
            obsidian_reviews = scan_obsidian_for_reviews()
            
            self.last_scan_time = datetime.now()
            
            if self.on_scan_complete:
                self.on_scan_complete({
                    'books': len(obsidian_books),
                    'notes': len(obsidian_notes),
                    'reviews': len(obsidian_reviews),
                    'timestamp': self.last_scan_time.isoformat(),
                })
            
            db.close()
            
        except Exception as e:
            if self.on_error:
                self.on_error(f"扫描任务失败：{e}")
    
    def _export_loop(self):
        """导出循环"""
        while self.running:
            if self._stop_event.wait(self.export_interval):
                break
            self._export_to_obsidian()
    
    def _scan_loop(self):
        """扫描循环"""
        while self.running:
            if self._stop_event.wait(self.scan_interval):
                break
            self._scan_from_obsidian()
    
    def start(self):
        """启动调度器"""
        if self.running:
            print("⚠️  调度器已在运行中")
            return
        
        self.running = True
        self._stop_event.clear()
        print(f"🕐 同步调度器启动")
        print(f"   导出间隔：{self.export_interval // 60} 分钟")
        print(f"   扫描间隔：{self.scan_interval // 60} 分钟")
        
        # 启动导出线程
        self.export_thread = threading.Thread(target=self._export_loop, daemon=True)
        self.export_thread.start()
        
        # 启动扫描线程
        self.scan_thread = threading.Thread(target=self._scan_loop, daemon=True)
        self.scan_thread.start()
        
        # 立即执行一次
        print("🔄 执行首次同步...")
        self._export_to_obsidian()
        self._scan_from_obsidian()
    
    def stop(self):
        """停止调度器"""
        self.running = False
        self._stop_event.set()
        print("🛑 同步调度器已停止")
    
    def get_status(self) -> dict:
        """获取调度器状态"""
        return {
            'running': self.running,
            'export_interval_minutes': self.export_interval // 60,
            'scan_interval_minutes': self.scan_interval // 60,
            'last_export': self.last_export_time.isoformat() if self.last_export_time else None,
            'last_scan': self.last_scan_time.isoformat() if self.last_scan_time else None,
        }


# 全局调度器实例
_scheduler: Optional[SyncScheduler] = None


def get_scheduler() -> Optional[SyncScheduler]:
    """获取全局调度器实例"""
    return _scheduler


def init_scheduler(export_interval_minutes: int = 5, scan_interval_minutes: int = 10) -> SyncScheduler:
    """初始化全局调度器"""
    global _scheduler
    _scheduler = SyncScheduler(export_interval_minutes, scan_interval_minutes)
    return _scheduler


def start_scheduler():
    """启动全局调度器"""
    if _scheduler:
        _scheduler.start()
    else:
        raise RuntimeError("调度器未初始化，请先调用 init_scheduler()")


if __name__ == "__main__":
    # 测试
    print("=" * 60)
    print("定时同步调度器 - 测试")
    print("=" * 60)
    
    scheduler = init_scheduler(export_interval_minutes=1, scan_interval_minutes=2)
    
    def on_export(data):
        print(f"✅ 导出完成：{data}")
    
    def on_scan(data):
        print(f"✅ 扫描完成：{data}")
    
    def on_error(msg):
        print(f"❌ 错误：{msg}")
    
    scheduler.on_export_complete = on_export
    scheduler.on_scan_complete = on_scan
    scheduler.on_error = on_error
    
    scheduler.start()
    
    print("\n调度器运行中... (Ctrl+C 停止)")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        scheduler.stop()
