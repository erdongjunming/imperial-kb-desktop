"""
帝国知识库 - SQLAlchemy 数据模型
Data Models for Imperial Knowledge Archive
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, Date, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime, date
import enum

# ============== 指令模块 - 任务管理 ==============

class Task(Base):
    """
    任务模型 - 每日指令圣典
    用于管理每日任务清单
    """
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)  # 任务标题
    description = Column(Text)  # 任务描述
    completed = Column(Boolean, default=False, index=True)  # 完成状态
    priority = Column(String(20), default='medium', index=True)  # high, medium, low
    due_date = Column(DateTime)  # 截止日期
    category = Column(String(50), default='command', index=True)  # command/asset/health/memory/navigation
    tags = Column(String(500))  # JSON 格式标签
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)
    
    def __repr__(self):
        return f"<Task(id={self.id}, title='{self.title}', completed={self.completed})>"


# ============== 资产模块 - 物品管理 ==============

class Asset(Base):
    """
    资产模型 - 个人物品管理
    记录物品信息、状态、使用频率等
    """
    __tablename__ = "assets"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)  # 物品名称
    description = Column(Text)  # 物品描述
    price = Column(Float)  # 购买价格
    purchase_date = Column(Date)  # 购买日期
    status = Column(String(50), default='using', index=True)  # using/idle/selling/damaged/retired/collecting
    tags = Column(String(500))  # JSON 格式标签
    usage_frequency = Column(String(50), default='medium')  # high, medium, low, unused
    notes = Column(Text)  # 备注
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联图片
    images = relationship("AssetImage", back_populates="asset", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Asset(id={self.id}, name='{self.name}', status='{self.status}')>"


class AssetImage(Base):
    """
    资产图片模型
    每个资产可有多张图片
    """
    __tablename__ = "asset_images"
    
    id = Column(Integer, primary_key=True, index=True)
    asset_id = Column(Integer, ForeignKey('assets.id'), index=True)
    image_path = Column(String(500))  # 图片存储路径
    is_cover = Column(Boolean, default=False)  # 是否封面
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 反向关联
    asset = relationship("Asset", back_populates="images")
    
    def __repr__(self):
        return f"<AssetImage(id={self.id}, asset_id={self.asset_id})>"


# ============== 生命模块 - 健康记录 ==============

class HealthRecord(Base):
    """
    健康记录模型 - 身体数据追踪
    记录体重、睡眠、运动等健康指标
    """
    __tablename__ = "health_records"
    
    id = Column(Integer, primary_key=True, index=True)
    record_date = Column(Date, index=True, default=date.today)  # 记录日期
    weight = Column(Float)  # 体重 (kg)
    height = Column(Float)  # 身高 (cm)
    body_fat = Column(Float)  # 体脂率 (%)
    sleep_hours = Column(Float)  # 睡眠时长 (小时)
    sleep_quality = Column(Integer)  # 睡眠质量 (1-5)
    steps = Column(Integer)  # 步数
    heart_rate = Column(Integer)  # 心率 (bpm)
    blood_pressure_systolic = Column(Integer)  # 收缩压 (mmHg)
    blood_pressure_diastolic = Column(Integer)  # 舒张压 (mmHg)
    notes = Column(Text)  # 备注
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<HealthRecord(id={self.id}, date={self.record_date}, weight={self.weight})>"


# ============== 记忆模块 - 书籍与复盘 ==============

class Book(Base):
    """
    书籍模型 - 读书记录
    记录阅读进度、评分、笔记等
    """
    __tablename__ = "books"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False, index=True)  # 书名
    author = Column(String(200))  # 作者
    isbn = Column(String(50))  # ISBN
    publisher = Column(String(200))  # 出版社
    cover_image = Column(String(500))  # 封面图片路径
    status = Column(String(50), default='want_to_read', index=True)  # want_to_read, reading, completed
    progress = Column(Float, default=0)  # 阅读进度 (0-100)
    rating = Column(Float)  # 评分 (1-5)
    tags = Column(String(500))  # JSON 格式标签
    remark = Column(Text)  # 备注（避免与 notes 关系冲突）
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联笔记
    notes = relationship("BookNote", back_populates="book", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Book(id={self.id}, title='{self.title}', status='{self.status}')>"


class BookNote(Base):
    """
    读书笔记模型
    记录摘录、笔记、读后感
    """
    __tablename__ = "book_notes"
    
    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey('books.id'), index=True)
    content = Column(Text, nullable=False)  # 笔记内容
    page_number = Column(Integer)  # 页码
    type = Column(String(50), default='note')  # excerpt, note, review
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 反向关联
    book = relationship("Book", back_populates="notes")
    
    def __repr__(self):
        return f"<BookNote(id={self.id}, book_id={self.book_id}, type='{self.type}')>"


class Review(Base):
    """
    复盘模型 - 自我反思记录
    支持日/周/月复盘
    """
    __tablename__ = "reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    review_date = Column(Date, index=True, default=date.today)  # 复盘日期
    review_type = Column(String(50), nullable=False, index=True)  # daily, weekly, monthly
    content = Column(Text, nullable=False)  # 复盘内容
    tags = Column(String(500))  # JSON 格式标签
    mood = Column(String(50))  # 情绪标签
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<Review(id={self.id}, date={self.review_date}, type='{self.review_type}')>"
