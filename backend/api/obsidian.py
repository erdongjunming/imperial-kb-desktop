"""
帝国知识库 - Obsidian 同步模块 API
"""
import asyncio
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from typing import List

from schemas import (
    ObsidianNoteMeta, ObsidianNoteContent,
    ObsidianNoteCreate, ObsidianNoteUpdate, ObsidianFolderTree
)
from services.obsidian_sync import (
    scan_notes, read_note, create_note, update_note, delete_note,
    scan_directory_tree
)
from services.obsidian_watchdog import start_watcher, stop_watcher, VAULT_ROOT

router = APIRouter()

# ─── REST Endpoints ───────────────────────────────────────

@router.get("/notes", response_model=List[ObsidianNoteMeta], tags=["📝 Obsidian"])
def get_notes(
    folder: str = Query("", description="子目录过滤"),
    tag: str = Query(None, description="按标签过滤"),
    search: str = Query(None, description="文件名模糊搜索")
):
    """扫描仓库中所有 .md 文件，返回元数据列表"""
    try:
        notes = scan_notes(folder)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if tag:
        notes = [n for n in notes if tag in n.get("tags", [])]
    if search:
        search_lower = search.lower()
        notes = [n for n in notes if search_lower in n["title"].lower()]

    return notes


@router.get("/notes/content", response_model=ObsidianNoteContent, tags=["📝 Obsidian"])
def get_note_content(path: str = Query(..., description="笔记相对路径")):
    """读取单篇笔记完整内容（含 frontmatter 解析）"""
    try:
        return read_note(path)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="笔记不存在")


@router.post("/notes", response_model=ObsidianNoteContent, tags=["📝 Obsidian"])
def create_obsidian_note(note: ObsidianNoteCreate):
    """创建新笔记"""
    try:
        return create_note(note.path, note.content, note.frontmatter)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileExistsError:
        raise HTTPException(status_code=409, detail="笔记已存在")


@router.put("/notes", response_model=ObsidianNoteContent, tags=["📝 Obsidian"])
def update_obsidian_note(note: ObsidianNoteUpdate):
    """更新笔记内容"""
    try:
        return update_note(note.path, note.content, note.frontmatter)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="笔记不存在")


@router.delete("/notes", tags=["📝 Obsidian"])
def delete_obsidian_note(path: str = Query(..., description="笔记相对路径")):
    """删除笔记"""
    try:
        deleted = delete_note(path)
        if not deleted:
            raise HTTPException(status_code=404, detail="笔记不存在")
        return {"message": "笔记已删除", "path": path}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/folders", response_model=ObsidianFolderTree, tags=["📝 Obsidian"])
def get_folders(root: str = Query("", description="起始目录，默认为仓库根")):
    """获取目录树结构"""
    try:
        return scan_directory_tree(root)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ─── WebSocket Endpoint ───────────────────────────────────

@router.websocket("/watch")
async def watch_vault(websocket: WebSocket):
    """实时监听仓库文件变更，推送 JSON 事件"""
    await websocket.accept()
    queue: asyncio.Queue = asyncio.Queue()
    observer = start_watcher(VAULT_ROOT, queue)

    try:
        while True:
            receive_task = asyncio.create_task(websocket.receive_text())
            queue_task = asyncio.create_task(queue.get())

            done, pending = await asyncio.wait(
                [receive_task, queue_task],
                return_when=asyncio.FIRST_COMPLETED
            )

            for task in pending:
                task.cancel()

            if queue_task in done:
                event = queue_task.result()
                await websocket.send_json(event)
            elif receive_task in done:
                msg = receive_task.result()
                if msg == "ping":
                    await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    finally:
        stop_watcher(observer)
