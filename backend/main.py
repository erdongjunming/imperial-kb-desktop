"""
帝国知识库 - FastAPI 应用入口
Imperial Knowledge Archive - Main Application
"""
import sys

if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, OSError):
        pass

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from database import engine, Base, init_db
from services.sync_scheduler import init_scheduler, start_scheduler


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """在服务启动/关闭时管理同步线程，避免导入模块产生副作用。"""
    scheduler = None
    print("🕐 启动记忆模块 Obsidian 定时同步...")
    try:
        scheduler = init_scheduler(export_interval_minutes=5, scan_interval_minutes=10)
        scheduler.on_export_complete = lambda data: print(f"🔄 Obsidian 同步完成：{data}")
        scheduler.on_error = lambda msg: print(f"⚠️ Obsidian 同步错误：{msg}")
        start_scheduler()
        print("✅ 定时同步已启动（导出 5 分钟/扫描 10 分钟）")
    except Exception as exc:
        print(f"⚠️ 定时同步启动失败：{exc}")
    try:
        yield
    finally:
        if scheduler:
            scheduler.stop()

# 创建数据库表
print("🔧 正在初始化数据库...")
init_db()
print("✅ 数据库初始化完成")

# 创建 FastAPI 应用
app = FastAPI(
    title="帝国知识库 API",
    description="""
## Imperial Knowledge Archive API

太空歌剧风格个人知识库管理系统

### 核心模块

- **⚔️ 指令** - 每日任务管理
- **💎 资产** - 个人物品管理
- **❤️ 生命** - 健康数据追踪
- **📖 记忆** - 读书与复盘
- **🗺️ 航线** - 旅游路线（开发中）

### 技术栈

- FastAPI
- SQLAlchemy
- SQLite
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 配置（允许前端访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录（图片上传）
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# 健康检查
@app.get("/health", tags=["系统"])
def health_check():
    """健康检查"""
    return {
        "status": "operational",
        "database": "connected"
    }


# 挂载前端静态文件
# 使用当前工作目录的相对路径
frontend_path = os.path.join(os.getcwd(), "..", "frontend")
frontend_path = os.path.abspath(frontend_path)
print(f"📁 前端路径: {frontend_path}")
print(f"📁 前端存在: {os.path.exists(frontend_path)}")

if os.path.exists(frontend_path):
    from fastapi.responses import FileResponse
    
    @app.get("/app", tags=["系统"])
    def serve_frontend():
        """提供前端界面"""
        return FileResponse(os.path.join(frontend_path, "index.html"))
    
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_path, "assets")), name="frontend-assets")
    print("✅ 前端服务已挂载")
else:
    print("⚠️  前端目录不存在，跳过前端服务挂载")


# 注册 API 路由
from api import tasks, assets, health, memory, obsidian, memory_obsidian

app.include_router(tasks.router, prefix="/api/tasks", tags=["⚔️ 指令"])
app.include_router(assets.router, prefix="/api/assets", tags=["💎 资产"])
app.include_router(health.router, prefix="/api/health", tags=["❤️ 生命"])
app.include_router(memory.router, prefix="/api/memory", tags=["📖 记忆"])
app.include_router(obsidian.router, prefix="/api/obsidian", tags=["📝 Obsidian"])
app.include_router(memory_obsidian.router, prefix="/api/memory-obsidian", tags=["📝 记忆 Obsidian 同步"])

# 启动信息
if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60)
    print("⚜  帝国知识库 API 服务启动  ⚜")
    print("="*60)
    print("📍 本地访问：http://localhost:8000")
    print("📍 API 文档：http://localhost:8000/docs")
    print("📍 Redoc:    http://localhost:8000/redoc")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
