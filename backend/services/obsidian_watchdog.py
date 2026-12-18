import asyncio
import os
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from services.obsidian_sync import VAULT_ROOT


class VaultEventHandler(FileSystemEventHandler):
    """Watchdog handler that pushes .md file events to an asyncio.Queue."""

    def __init__(self, queue: asyncio.Queue):
        super().__init__()
        self._queue = queue

    def _is_md(self, path: str) -> bool:
        return path.endswith('.md')

    def _is_ignored(self, path: str) -> bool:
        """Ignore .obsidian directory and other hidden files."""
        return '.obsidian' in path.replace("\\", "/")

    def _push(self, event_type: str, src_path: str, dest_path: str = None):
        if self._is_ignored(src_path):
            return
        if not self._is_md(src_path):
            return

        vault_root = os.path.realpath(VAULT_ROOT).replace("\\", "/")
        src_rel = src_path.replace("\\", "/")
        if src_rel.startswith(vault_root + "/"):
            src_rel = src_rel[len(vault_root) + 1:]

        event = {
            "type": event_type,
            "path": src_rel,
        }
        if dest_path:
            dest_rel = dest_path.replace("\\", "/")
            if dest_rel.startswith(vault_root + "/"):
                dest_rel = dest_rel[len(vault_root) + 1:]
            event["dest_path"] = dest_rel

        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            pass

    def on_modified(self, event):
        if not event.is_directory:
            self._push("modified", event.src_path)

    def on_created(self, event):
        if not event.is_directory:
            self._push("created", event.src_path)

    def on_deleted(self, event):
        if not event.is_directory:
            self._push("deleted", event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self._push("moved", event.src_path, event.dest_path)


def start_watcher(vault_root: str, queue: asyncio.Queue) -> Observer:
    """Start watchdog observer on the vault root. Returns the observer."""
    handler = VaultEventHandler(queue)
    observer = Observer()
    observer.schedule(handler, vault_root, recursive=True)
    observer.start()
    return observer


def stop_watcher(observer: Observer):
    """Stop and join the observer."""
    if observer and observer.is_alive():
        observer.stop()
        observer.join()
