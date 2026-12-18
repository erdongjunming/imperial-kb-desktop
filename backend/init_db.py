#!/usr/bin/env python3
"""
帝国知识库 - 数据初始化脚本
初始化数据库，添加预设任务和示例数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal, engine, Base
from models import Task, Asset, HealthRecord, Book, BookNote, Review
from datetime import datetime, date, timedelta

def init_database():
    """初始化数据库表"""
    print("📀 正在创建数据库表...")
    Base.metadata.create_all(bind=engine)
    print("✅ 数据库表创建完成")

def seed_data():
    """添加预设数据"""
    db = SessionLocal()
    
    try:
        # ============== 预设任务 ==============
        print("\n⚔️  添加预设指令...")
        
        default_tasks = [
            {
                "title": "晨间仪式 - 启动星舰系统",
                "description": "检查各模块状态，确认系统正常运行",
                "completed": False,
                "priority": "high",
                "category": "指令",
                "created_at": datetime.utcnow()
            },
            {
                "title": "资产盘点 - 检查物资储备",
                "description": "更新资产状态，标记闲置物品",
                "completed": False,
                "priority": "medium",
                "category": "资产",
                "created_at": datetime.utcnow()
            },
            {
                "title": "生命体征记录",
                "description": "记录今日体重、睡眠、运动数据",
                "completed": False,
                "priority": "high",
                "category": "生命",
                "created_at": datetime.utcnow()
            },
            {
                "title": "阅读进度更新",
                "description": "更新当前书籍阅读进度",
                "completed": False,
                "priority": "medium",
                "category": "记忆",
                "created_at": datetime.utcnow()
            },
            {
                "title": "每日复盘",
                "description": "记录今日收获与改进点",
                "completed": False,
                "priority": "high",
                "category": "记忆",
                "created_at": datetime.utcnow()
            },
        ]
        
        for task_data in default_tasks:
            task = Task(**task_data)
            db.add(task)
            print(f"  ✓ 添加任务：{task.title}")
        
        # ============== 示例资产 ==============
        print("\n💎 添加示例资产...")
        
        sample_assets = [
            {
                "name": "MacBook Pro 16\"",
                "description": "主力生产力工具",
                "price": 18999.0,
                "purchase_date": date(2025, 1, 15),
                "status": "使用中",
                "usage_frequency": "high",
                "notes": "用于开发和设计工作",
                "created_at": datetime.utcnow()
            },
            {
                "name": "iPad Pro 12.9\"",
                "description": "阅读和笔记设备",
                "price": 8999.0,
                "purchase_date": date(2024, 6, 20),
                "status": "使用中",
                "usage_frequency": "medium",
                "notes": "用于阅读电子书和做笔记",
                "created_at": datetime.utcnow()
            },
            {
                "name": "Sony WH-1000XM5",
                "description": "降噪耳机",
                "price": 2499.0,
                "purchase_date": date(2024, 3, 10),
                "status": "使用中",
                "usage_frequency": "high",
                "notes": "通勤和专注时使用",
                "created_at": datetime.utcnow()
            },
        ]
        
        for asset_data in sample_assets:
            asset = Asset(**asset_data)
            db.add(asset)
            print(f"  ✓ 添加资产：{asset.name}")
        
        # ============== 示例健康记录 ==============
        print("\n❤️ 添加示例健康记录...")
        
        sample_health = [
            {
                "record_date": date.today(),
                "weight": 75.5,
                "body_fat": 18.2,
                "sleep_hours": 7.5,
                "sleep_quality": 4,
                "steps": 8500,
                "heart_rate": 72,
                "notes": "状态良好"
            },
            {
                "record_date": date.today() - timedelta(days=1),
                "weight": 75.8,
                "body_fat": 18.5,
                "sleep_hours": 6.5,
                "sleep_quality": 3,
                "steps": 5200,
                "heart_rate": 75,
                "notes": "睡眠不足"
            },
        ]
        
        for health_data in sample_health:
            record = HealthRecord(**health_data)
            db.add(record)
            print(f"  ✓ 添加健康记录：{record.record_date}")
        
        # ============== 示例书籍 ==============
        print("\n📚 添加示例书籍...")
        
        sample_books = [
            {
                "title": "三体",
                "author": "刘慈欣",
                "isbn": "9787536692930",
                "publisher": "重庆出版社",
                "status": "reading",
                "progress": 65.0,
                "rating": 5.0,
                "remark": "科幻经典，宏大叙事",
                "created_at": datetime.now()
            },
            {
                "title": "深度工作",
                "author": "Cal Newport",
                "isbn": "9787210097631",
                "publisher": "江西人民出版社",
                "status": "completed",
                "progress": 100.0,
                "rating": 4.5,
                "remark": "提升专注力的好书",
                "created_at": datetime.now()
            },
            {
                "title": "思考，快与慢",
                "author": "Daniel Kahneman",
                "isbn": "9787508614168",
                "publisher": "中信出版社",
                "status": "want_to_read",
                "progress": 0.0,
                "remark": "心理学经典",
                "created_at": datetime.now()
            },
        ]
        
        for book_data in sample_books:
            book = Book(**book_data)
            db.add(book)
            print(f"  ✓ 添加书籍：{book.title}")
        
        # ============== 示例复盘 ==============
        print("\n📊 添加示例复盘...")
        
        sample_reviews = [
            {
                "review_date": date.today(),
                "review_type": "daily",
                "content": "今日完成了帝国知识库项目的初始化，五大模块架构已搭建完成。明日继续完善星图可视化功能。",
                "mood": "good",
                "created_at": datetime.utcnow()
            },
            {
                "review_date": date.today() - timedelta(days=1),
                "review_type": "daily",
                "content": "学习了 FastAPI 和 React 的集成方法，为项目开发打下基础。需要加强时间管理。",
                "mood": "normal",
                "created_at": datetime.utcnow()
            },
        ]
        
        for review_data in sample_reviews:
            review = Review(**review_data)
            db.add(review)
            print(f"  ✓ 添加复盘：{review.review_date} - {review.review_type}")
        
        # 提交所有数据
        db.commit()
        print("\n✅ 数据初始化完成！")
        print("\n" + "="*50)
        print("📊 数据统计:")
        print(f"  ⚔️  任务：{db.query(Task).count()} 个")
        print(f"  💎 资产：{db.query(Asset).count()} 个")
        print(f"  ❤️  健康记录：{db.query(HealthRecord).count()} 个")
        print(f"  📚 书籍：{db.query(Book).count()} 本")
        print(f"  📊 复盘：{db.query(Review).count()} 篇")
        print("="*50)
        
    except Exception as e:
        db.rollback()
        print(f"\n❌ 初始化失败：{e}")
        raise
    finally:
        db.close()

if __name__ == "__main__":
    print("="*50)
    print("🏛️  帝国知识库 - 数据初始化")
    print("="*50)
    
    init_database()
    seed_data()
    
    print("\n✨ 初始化完成！请重启后端服务查看效果。")
