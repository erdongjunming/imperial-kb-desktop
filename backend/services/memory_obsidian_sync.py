"""
帝国知识库 - 记忆模块 Obsidian 双向同步服务
Memory Module Obsidian Sync Service
"""
import os
import re
import yaml
import json
from pathlib import Path
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import threading
import time

# Vault 2 路径（记忆模块专用）
VAULT_ROOT = "/mnt/e/AI_Tools/Obsidian/仓库 2/2"

# 子目录配置
DIR_BOOKS = "📚 书籍"
DIR_NOTES = "📝 读书笔记"
DIR_REVIEWS = "📊 复盘"

# 元数据键前缀
IKA_PREFIX = "ika_"


def ensure_directories():
    """确保所有子目录存在"""
    for subdir in [DIR_BOOKS, DIR_NOTES, DIR_REVIEWS]:
        os.makedirs(os.path.join(VAULT_ROOT, subdir), exist_ok=True)


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """解析 YAML Frontmatter"""
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)
    if not match:
        return {}, content
    
    yaml_str = match.group(1)
    body = content[match.end():]
    
    try:
        fm = yaml.safe_load(yaml_str) or {}
        return fm, body
    except yaml.YAMLError:
        return {}, content


def build_frontmatter(metadata: dict) -> str:
    """构建 YAML Frontmatter"""
    fm = {k: v for k, v in metadata.items() if v is not None}
    if not fm:
        return ""
    return "---\n" + yaml.dump(fm, allow_unicode=True, sort_keys=False) + "---\n"


def sanitize_filename(name: str) -> str:
    """清理文件名中的非法字符"""
    # 移除 Windows 非法字符
    illegal = '<>:"/\\|？*'
    for c in illegal:
        name = name.replace(c, '')
    # 移除前后空格
    name = name.strip()
    # 限制长度
    if len(name) > 200:
        name = name[:200]
    return name


# ============== IKA → Obsidian 导出 ==============

def export_book_to_obsidian(book: dict) -> str:
    """
    导出书籍到 Obsidian
    返回文件路径
    """
    ensure_directories()
    
    filename = sanitize_filename(book.get('title', '未命名书籍')) + ".md"
    filepath = os.path.join(VAULT_ROOT, DIR_BOOKS, filename)
    
    # 构建 Frontmatter
    frontmatter = {
        f"{IKA_PREFIX}id": book.get('id'),
        f"{IKA_PREFIX}type": "book",
        f"{IKA_PREFIX}updated": datetime.now().isoformat(),
        "title": book.get('title'),
        "author": book.get('author'),
        "isbn": book.get('isbn'),
        "publisher": book.get('publisher'),
        "status": book.get('status'),
        "progress": book.get('progress', 0),
        "rating": book.get('rating'),
        "tags": book.get('tags', '').split(',') if book.get('tags') else [],
    }
    
    # 构建笔记内容
    status_map = {
        'want_to_read': '📖 想读',
        'reading': '📖 在读',
        'completed': '✅ 已读',
        'dropped': '❌ 弃读',
    }
    
    progress_bar = ""
    if book.get('progress'):
        p = int(book.get('progress', 0))
        filled = int(p / 10)
        progress_bar = f"{'█' * filled}{'░' * (10 - filled)} {p}%"
    
    content = f"""{build_frontmatter(frontmatter)}
# {book.get('title')}

## 📖 书籍信息

| 项目 | 内容 |
|------|------|
| 作者 | {book.get('author', '未知')} |
| 出版社 | {book.get('publisher', '未知')} |
| ISBN | {book.get('isbn', '未知')} |
| 状态 | {status_map.get(book.get('status'), book.get('status'))} |
| 进度 | {progress_bar} |
| 评分 | {'⭐' * int(book.get('rating', 0) or 0)} |

## 📝 读书笔记

"""
    # 写入文件
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return filepath


def export_note_to_obsidian(note: dict, book_title: str = None) -> str:
    """
    导出读书笔记到 Obsidian
    返回文件路径
    """
    ensure_directories()
    
    # 生成文件名：书名 - 笔记类型 - 页码.md
    book_slug = sanitize_filename(book_title or f"书籍_{note.get('book_id', 'unknown')}")
    note_type = note.get('type', 'note')
    page = note.get('page_number', '')
    
    filename = f"{book_slug} - {note_type}"
    if page:
        filename += f" - P{page}"
    filename += ".md"
    
    filepath = os.path.join(VAULT_ROOT, DIR_NOTES, filename)
    
    # 构建 Frontmatter
    frontmatter = {
        f"{IKA_PREFIX}id": note.get('id'),
        f"{IKA_PREFIX}type": "book_note",
        f"{IKA_PREFIX}updated": datetime.now().isoformat(),
        f"{IKA_PREFIX}book_id": note.get('book_id'),
        "book_title": book_title,
        "page_number": note.get('page_number'),
        "note_type": note.get('type'),
        "created_at": note.get('created_at'),
    }
    
    type_map = {
        'excerpt': '📋 摘录',
        'note': '💭 笔记',
        'review': '📝 读后感',
    }
    
    content = f"""{build_frontmatter(frontmatter)}
# {type_map.get(note.get('type', 'note'), '笔记')}

**来源书籍**：[[{book_title or '未知书籍'}]]

{f'**页码**：P{note.get("page_number")}' if note.get('page_number') else ''}

---

{note.get('content', '')}
"""
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return filepath


def export_review_to_obsidian(review: dict) -> str:
    """
    导出复盘到 Obsidian
    返回文件路径
    """
    ensure_directories()
    
    review_date = review.get('review_date', date.today().isoformat())
    review_type = review.get('review_type', 'free')
    
    type_map = {
        'daily': '日报',
        'weekly': '周报',
        'monthly': '月报',
        'free': '自由复盘',
    }
    
    filename = f"{review_date} - {type_map.get(review_type, review_type)}.md"
    filepath = os.path.join(VAULT_ROOT, DIR_REVIEWS, filename)
    
    # 构建 Frontmatter
    frontmatter = {
        f"{IKA_PREFIX}id": review.get('id'),
        f"{IKA_PREFIX}type": "review",
        f"{IKA_PREFIX}updated": datetime.now().isoformat(),
        "review_date": review_date,
        "review_type": review_type,
        "mood": review.get('mood'),
        "tags": review.get('tags', '').split(',') if review.get('tags') else [],
        "created_at": review.get('created_at'),
    }
    
    emoji_map = {
        'great': '😄',
        'good': '😊',
        'normal': '😐',
        'bad': '😕',
        'terrible': '😫',
    }
    
    content = f"""{build_frontmatter(frontmatter)}
# {type_map.get(review_type, '复盘')} - {review_date}

{f'**情绪**：{emoji_map.get(review.get("mood", ""), "")} {review.get("mood", "")}' if review.get('mood') else ''}

---

{review.get('content', '')}
"""
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    return filepath


# ============== Obsidian → IKA 导入 ==============

def scan_obsidian_for_books() -> List[dict]:
    """扫描 Obsidian 中的书籍笔记"""
    ensure_directories()
    books_dir = os.path.join(VAULT_ROOT, DIR_BOOKS)
    
    results = []
    if not os.path.exists(books_dir):
        return results
    
    for filename in os.listdir(books_dir):
        if not filename.endswith('.md'):
            continue
        
        filepath = os.path.join(books_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        frontmatter, body = parse_frontmatter(content)
        
        if frontmatter.get(f"{IKA_PREFIX}type") == "book":
            results.append({
                'ika_id': frontmatter.get(f"{IKA_PREFIX}id"),
                'filename': filename,
                'filepath': filepath,
                'title': frontmatter.get('title'),
                'author': frontmatter.get('author'),
                'isbn': frontmatter.get('isbn'),
                'publisher': frontmatter.get('publisher'),
                'status': frontmatter.get('status'),
                'progress': frontmatter.get('progress'),
                'rating': frontmatter.get('rating'),
                'tags': ','.join(frontmatter.get('tags', [])) if frontmatter.get('tags') else '',
                'modified_at': os.path.getmtime(filepath),
            })
    
    return results


def scan_obsidian_for_notes() -> List[dict]:
    """扫描 Obsidian 中的读书笔记"""
    ensure_directories()
    notes_dir = os.path.join(VAULT_ROOT, DIR_NOTES)
    
    results = []
    if not os.path.exists(notes_dir):
        return results
    
    for filename in os.listdir(notes_dir):
        if not filename.endswith('.md'):
            continue
        
        filepath = os.path.join(notes_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        frontmatter, body = parse_frontmatter(content)
        
        if frontmatter.get(f"{IKA_PREFIX}type") == "book_note":
            # 提取正文内容（去掉 frontmatter）
            body_stripped = body.strip()
            
            results.append({
                'ika_id': frontmatter.get(f"{IKA_PREFIX}id"),
                'ika_book_id': frontmatter.get(f"{IKA_PREFIX}book_id"),
                'filename': filename,
                'filepath': filepath,
                'book_title': frontmatter.get('book_title'),
                'page_number': frontmatter.get('page_number'),
                'note_type': frontmatter.get('note_type'),
                'content': body_stripped,
                'modified_at': os.path.getmtime(filepath),
            })
    
    return results


def scan_obsidian_for_reviews() -> List[dict]:
    """扫描 Obsidian 中的复盘笔记"""
    ensure_directories()
    reviews_dir = os.path.join(VAULT_ROOT, DIR_REVIEWS)
    
    results = []
    if not os.path.exists(reviews_dir):
        return results
    
    for filename in os.listdir(reviews_dir):
        if not filename.endswith('.md'):
            continue
        
        filepath = os.path.join(reviews_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        frontmatter, body = parse_frontmatter(content)
        
        if frontmatter.get(f"{IKA_PREFIX}type") == "review":
            body_stripped = body.strip()
            
            results.append({
                'ika_id': frontmatter.get(f"{IKA_PREFIX}id"),
                'filename': filename,
                'filepath': filepath,
                'review_date': frontmatter.get('review_date'),
                'review_type': frontmatter.get('review_type'),
                'mood': frontmatter.get('mood'),
                'tags': ','.join(frontmatter.get('tags', [])) if frontmatter.get('tags') else '',
                'content': body_stripped,
                'modified_at': os.path.getmtime(filepath),
            })
    
    return results


# ============== 定时扫描器 ==============

class ObsidianSyncHandler(FileSystemEventHandler):
    """文件变更监听处理器"""
    
    def __init__(self, callback):
        self.callback = callback
        self.debounce_timer = None
        self.debounce_seconds = 2
    
    def on_modified(self, event):
        if event.is_directory:
            return
        if not event.src_path.endswith('.md'):
            return
        
        self._debounce_callback()
    
    def on_created(self, event):
        if event.is_directory:
            return
        if not event.src_path.endswith('.md'):
            return
        
        self._debounce_callback()
    
    def on_deleted(self, event):
        if event.is_directory:
            return
        if not event.src_path.endswith('.md'):
            return
        
        self._debounce_callback()
    
    def _debounce_callback(self):
        """防抖处理"""
        if self.debounce_timer:
            self.debounce_timer.cancel()
        
        self.debounce_timer = threading.Timer(self.debounce_seconds, self.callback)
        self.debounce_timer.start()


class ObsidianWatcher:
    """Obsidian Vault 监听器"""
    
    def __init__(self, callback):
        self.callback = callback
        self.observer = None
        self.running = False
    
    def start(self):
        """启动监听"""
        ensure_directories()
        
        self.observer = Observer()
        handler = ObsidianSyncHandler(self.callback)
        
        # 监听所有子目录
        for subdir in [DIR_BOOKS, DIR_NOTES, DIR_REVIEWS]:
            path = os.path.join(VAULT_ROOT, subdir)
            self.observer.schedule(handler, path, recursive=False)
        
        self.observer.start()
        self.running = True
        print(f"👁️  Obsidian 监听器已启动：{VAULT_ROOT}")
    
    def stop(self):
        """停止监听"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.running = False
            print("🛑 Obsidian 监听器已停止")


# ============== 工具函数 ==============

def get_sync_status() -> dict:
    """获取同步状态"""
    ensure_directories()
    
    stats = {
        'vault_root': VAULT_ROOT,
        'vault_exists': os.path.exists(VAULT_ROOT),
        'directories': {},
        'file_counts': {},
    }
    
    for subdir in [DIR_BOOKS, DIR_NOTES, DIR_REVIEWS]:
        path = os.path.join(VAULT_ROOT, subdir)
        stats['directories'][subdir] = {
            'exists': os.path.exists(path),
            'path': path,
        }
        
        if os.path.exists(path):
            files = [f for f in os.listdir(path) if f.endswith('.md')]
            stats['file_counts'][subdir] = len(files)
    
    return stats


if __name__ == "__main__":
    # 测试
    print("=" * 60)
    print("记忆模块 Obsidian 同步服务 - 测试")
    print("=" * 60)
    
    status = get_sync_status()
    print(f"\nVault 路径：{status['vault_root']}")
    print(f"路径存在：{status['vault_exists']}")
    
    print("\n目录状态：")
    for dir_name, info in status['directories'].items():
        exists = "✅" if info['exists'] else "❌"
        print(f"  {exists} {dir_name}: {info['path']}")
    
    print("\n文件统计：")
    for dir_name, count in status['file_counts'].items():
        print(f"  {dir_name}: {count} 篇笔记")