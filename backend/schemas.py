"""
帝国知识库 - Pydantic 数据模式
Pydantic Schemas for API Request/Response
"""
from pydantic import BaseModel, Field, HttpUrl
from datetime import datetime, date
from typing import Optional, List
from enum import Enum


# ============== 枚举类型 ==============

class PriorityEnum(str, Enum):
    """任务优先级"""
    high = "high"
    medium = "medium"
    low = "low"


class TaskCategoryEnum(str, Enum):
    """任务分类"""
    command = "command"
    asset = "asset"
    health = "health"
    memory = "memory"
    navigation = "navigation"


class AssetStatusEnum(str, Enum):
    """资产状态"""
    using = "using"
    idle = "idle"
    selling = "selling"
    damaged = "damaged"
    retired = "retired"
    collecting = "collecting"


class UsageFrequencyEnum(str, Enum):
    """使用频率"""
    high = "high"
    medium = "medium"
    low = "low"
    unused = "unused"


class BookStatusEnum(str, Enum):
    """阅读状态"""
    want_to_read = "want_to_read"
    reading = "reading"
    completed = "completed"
    dropped = "dropped"


class ReviewTypeEnum(str, Enum):
    """复盘类型"""
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"


# ============== 指令模块 - 任务 ==============

class TaskBase(BaseModel):
    """任务基础模式"""
    title: str = Field(..., min_length=1, max_length=200, description="任务标题")
    description: Optional[str] = Field(None, description="任务描述")
    priority: Optional[PriorityEnum] = Field(PriorityEnum.medium, description="优先级")
    due_date: Optional[datetime] = Field(None, description="截止日期")
    category: Optional[TaskCategoryEnum] = Field(None, description="分类")
    tags: Optional[str] = Field(None, description="标签 (JSON)")


class TaskCreate(TaskBase):
    """创建任务请求"""
    pass


class TaskUpdate(BaseModel):
    """更新任务请求"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[PriorityEnum] = None
    due_date: Optional[datetime] = None
    category: Optional[TaskCategoryEnum] = None
    tags: Optional[str] = None


class TaskResponse(TaskBase):
    """任务响应"""
    id: int
    completed: bool = False
    created_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ============== 资产模块 ==============

class AssetBase(BaseModel):
    """资产基础模式"""
    name: str = Field(..., min_length=1, max_length=200, description="物品名称")
    description: Optional[str] = Field(None, description="物品描述")
    price: Optional[float] = Field(None, ge=0, description="购买价格")
    purchase_date: Optional[date] = Field(None, description="购买日期")
    status: Optional[AssetStatusEnum] = Field(AssetStatusEnum.using, description="状态")
    tags: Optional[str] = Field(None, description="标签 (JSON)")
    usage_frequency: Optional[UsageFrequencyEnum] = Field(UsageFrequencyEnum.medium, description="使用频率")
    notes: Optional[str] = Field(None, description="备注")


class AssetCreate(AssetBase):
    """创建资产请求"""
    pass


class AssetUpdate(BaseModel):
    """更新资产请求"""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    price: Optional[float] = Field(None, ge=0)
    purchase_date: Optional[date] = None
    status: Optional[AssetStatusEnum] = None
    tags: Optional[str] = None
    usage_frequency: Optional[UsageFrequencyEnum] = None
    notes: Optional[str] = None


class AssetImageResponse(BaseModel):
    """资产图片响应"""
    id: int
    asset_id: int
    image_path: str
    is_cover: bool = False
    created_at: datetime
    
    class Config:
        from_attributes = True


class AssetResponse(AssetBase):
    """资产响应"""
    id: int
    created_at: datetime
    updated_at: datetime
    images: List[AssetImageResponse] = []
    
    class Config:
        from_attributes = True


# ============== 生命模块 - 健康记录 ==============

class HealthRecordBase(BaseModel):
    """健康记录基础模式"""
    record_date: Optional[date] = Field(None, description="记录日期")
    weight: Optional[float] = Field(None, ge=0, le=500, description="体重 (kg)")
    height: Optional[float] = Field(None, ge=0, le=300, description="身高 (cm)")
    body_fat: Optional[float] = Field(None, ge=0, le=100, description="体脂率 (%)")
    sleep_hours: Optional[float] = Field(None, ge=0, le=24, description="睡眠时长 (h)")
    sleep_quality: Optional[int] = Field(None, ge=1, le=5, description="睡眠质量 (1-5)")
    steps: Optional[int] = Field(None, ge=0, description="步数")
    heart_rate: Optional[int] = Field(None, ge=0, le=300, description="心率 (bpm)")
    blood_pressure_systolic: Optional[int] = Field(None, ge=0, le=300, description="收缩压")
    blood_pressure_diastolic: Optional[int] = Field(None, ge=0, le=200, description="舒张压")
    notes: Optional[str] = Field(None, description="备注")


class HealthRecordCreate(HealthRecordBase):
    """创建健康记录请求"""
    pass


class HealthRecordUpdate(BaseModel):
    """更新健康记录请求"""
    weight: Optional[float] = Field(None, ge=0, le=500)
    height: Optional[float] = Field(None, ge=0, le=300)
    body_fat: Optional[float] = Field(None, ge=0, le=100)
    sleep_hours: Optional[float] = Field(None, ge=0, le=24)
    sleep_quality: Optional[int] = Field(None, ge=1, le=5)
    steps: Optional[int] = Field(None, ge=0)
    heart_rate: Optional[int] = Field(None, ge=0, le=300)
    notes: Optional[str] = None


class HealthRecordResponse(HealthRecordBase):
    """健康记录响应"""
    id: int
    record_date: date
    created_at: datetime
    
    class Config:
        from_attributes = True


class HealthStats(BaseModel):
    """健康统计响应"""
    avg_weight: Optional[float] = None
    avg_sleep: Optional[float] = None
    avg_body_fat: Optional[float] = None
    total_records: int = 0


# ============== 记忆模块 - 书籍 ==============

class BookBase(BaseModel):
    """书籍基础模式"""
    title: str = Field(..., min_length=1, max_length=300, description="书名")
    author: Optional[str] = Field(None, max_length=200, description="作者")
    isbn: Optional[str] = Field(None, max_length=50, description="ISBN")
    publisher: Optional[str] = Field(None, max_length=200, description="出版社")
    cover_image: Optional[str] = Field(None, description="封面图片路径")
    status: Optional[BookStatusEnum] = Field(BookStatusEnum.want_to_read, description="阅读状态")
    progress: Optional[float] = Field(0, ge=0, le=100, description="阅读进度")
    rating: Optional[float] = Field(None, ge=1, le=5, description="评分")
    tags: Optional[str] = Field(None, description="标签 (JSON)")
    remark: Optional[str] = Field(None, description="备注")


class BookCreate(BookBase):
    """创建书籍请求"""
    pass


class BookUpdate(BaseModel):
    """更新书籍请求"""
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    author: Optional[str] = None
    isbn: Optional[str] = None
    publisher: Optional[str] = None
    cover_image: Optional[str] = None
    status: Optional[BookStatusEnum] = None
    progress: Optional[float] = Field(None, ge=0, le=100)
    rating: Optional[float] = Field(None, ge=1, le=5)
    tags: Optional[str] = None
    remark: Optional[str] = None


class BookResponse(BookBase):
    """书籍响应"""
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ============== 记忆模块 - 读书笔记 ==============

class BookNoteBase(BaseModel):
    """读书笔记基础模式"""
    content: str = Field(..., min_length=1, description="笔记内容")
    page_number: Optional[int] = Field(None, ge=0, description="页码")
    type: Optional[str] = Field('note', description="类型：excerpt/note/review")


class BookNoteCreate(BookNoteBase):
    """创建读书笔记请求"""
    book_id: Optional[int] = Field(None, description="关联书籍ID（可选）")


class BookNoteResponse(BookNoteBase):
    """读书笔记响应"""
    id: int
    book_id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== 记忆模块 - 复盘 ==============

class ReviewBase(BaseModel):
    """复盘基础模式"""
    review_date: Optional[date] = Field(None, description="复盘日期")
    review_type: ReviewTypeEnum = Field(..., description="复盘类型")
    content: str = Field(..., min_length=1, description="复盘内容")
    tags: Optional[str] = Field(None, description="标签 (JSON)")
    mood: Optional[str] = Field(None, max_length=50, description="情绪标签")


class ReviewCreate(ReviewBase):
    """创建复盘请求"""
    pass


class ReviewUpdate(BaseModel):
    """更新复盘请求"""
    review_type: Optional[ReviewTypeEnum] = None
    content: Optional[str] = None
    tags: Optional[str] = None
    mood: Optional[str] = None


class ReviewResponse(ReviewBase):
    """复盘响应"""
    id: int
    review_date: date
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== 通用响应 ==============

class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str


class ErrorResponse(BaseModel):
    """错误响应"""
    error: str
    detail: Optional[str] = None


# ============== Obsidian 同步模块 ==============

class ObsidianNoteMeta(BaseModel):
    """笔记元数据（列表用）"""
    title: str = Field(..., description="文件名（不含 .md）")
    path: str = Field(..., description="相对于仓库根目录的路径，正斜杠分隔")
    tags: List[str] = Field(default_factory=list, description="标签列表")
    modified_at: Optional[float] = Field(None, description="文件修改时间戳")
    size: Optional[int] = Field(None, description="文件大小（字节）")


class ObsidianNoteContent(BaseModel):
    """笔记完整内容（单篇读取用）"""
    path: str = Field(..., description="相对于仓库根目录的路径")
    title: str = Field(..., description="文件名（不含 .md）")
    content: str = Field(..., description="正文（不含 frontmatter）")
    frontmatter: dict = Field(default_factory=dict, description="解析后的 frontmatter")
    raw: str = Field(..., description="原始 Markdown 全文")
    tags: List[str] = Field(default_factory=list, description="标签列表")
    modified_at: Optional[float] = Field(None, description="文件修改时间戳")
    size: Optional[int] = Field(None, description="文件大小（字节）")


class ObsidianNoteCreate(BaseModel):
    """创建笔记请求"""
    path: str = Field(..., min_length=1, description="相对路径（含文件名，如 folder/笔记.md）")
    content: str = Field(..., min_length=1, description="Markdown 内容")
    frontmatter: Optional[dict] = Field(None, description="可选的 YAML frontmatter，以 dict 传入")


class ObsidianNoteUpdate(BaseModel):
    """更新笔记请求"""
    path: str = Field(..., min_length=1, description="要更新的笔记相对路径")
    content: str = Field(..., min_length=1, description="新的 Markdown 内容")
    frontmatter: Optional[dict] = Field(None, description="新的 frontmatter（若为 None 则保留原 frontmatter）")


class ObsidianFolderTree(BaseModel):
    """目录树节点"""
    name: str = Field(..., description="目录/文件名")
    path: str = Field(..., description="相对路径")
    is_directory: bool = Field(..., description="是否为目录")
    children: List['ObsidianFolderTree'] = Field(default_factory=list, description="子节点")
    note_count: Optional[int] = Field(None, description="目录下 .md 文件数（仅目录节点）")


ObsidianFolderTree.model_rebuild()
