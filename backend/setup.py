from cx_Freeze import setup, Executable
import sys
import os

# 依赖包
build_exe_options = {
    "packages": [
        "fastapi",
        "uvicorn",
        "sqlalchemy",
        "pydantic",
        "pydantic_core",
        "aiofiles",
        "python_multipart",
        "yaml",
        "watchdog",
    ],
    "include_files": [
        ("ika.db", "ika.db"),
    ],
    "excludes": ["tkinter", "unittest", "email", "http", "xml", "pydoc"],
}

# 基础设置
base = "gui" if sys.platform == "win32" else None  # 不显示控制台

setup(
    name="帝国知识库",
    version="1.0.0",
    description="帝国知识库 - 太空歌剧风格个人知识库",
    options={"build_exe": build_exe_options},
    executables=[
        Executable(
            "main.py",
            target_name="ika-backend.exe",
            icon=None,
            base=base,
        )
    ],
)
