import os
import re
import yaml
from pathlib import Path
from typing import Tuple, Optional, List
from datetime import datetime

VAULT_ROOT = "/mnt/e/AI_Tools/Obsidian/仓库1/1"
MAX_FILE_SIZE = 1_048_576  # 1MB

# ─── Path Security ────────────────────────────────────────

def _resolve_safe_path(relative_path: str) -> str:
    """
    Validate and resolve a path within the vault.
    Returns absolute path with forward slashes.
    Raises ValueError if path escapes the vault root.
    """
    vault_root = os.path.realpath(VAULT_ROOT).replace("\\", "/")

    cleaned = relative_path.replace("\\", "/").lstrip("/")
    full_path = os.path.join(vault_root, cleaned)
    resolved = os.path.realpath(full_path).replace("\\", "/")

    if not resolved.startswith(vault_root + "/") and resolved != vault_root:
        raise ValueError(f"路径超出仓库范围: {relative_path}")

    return resolved

def _get_relative_path(absolute_path: str) -> str:
    """Convert absolute path to vault-relative path."""
    vault_root = os.path.realpath(VAULT_ROOT).replace("\\", "/")
    abs_path = absolute_path.replace("\\", "/")
    return abs_path[len(vault_root) + 1:]

# ─── Frontmatter Parsing ──────────────────────────────────

def parse_frontmatter(content: str) -> Tuple[dict, str]:
    """
    Extract YAML frontmatter (between --- delimiters) and body.
    Returns (frontmatter_dict, body_content).
    """
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)
    if not match:
        return {}, content

    yaml_str = match.group(1)
    body = content[match.end():]

    try:
        fm = yaml.safe_load(yaml_str) or {}
    except yaml.YAMLError:
        fm = {}
        for line in yaml_str.split('\n'):
            if ':' in line:
                key, _, val = line.partition(':')
                fm[key.strip()] = val.strip()

    if not isinstance(fm, dict):
        fm = {}

    return fm, body

def serialize_frontmatter(frontmatter: dict, content: str) -> str:
    """Serialize frontmatter dict + body back into a full markdown string."""
    if not frontmatter:
        return content
    yaml_str = yaml.dump(frontmatter, allow_unicode=True, default_flow_style=False)
    return f"---\n{yaml_str}---\n{content}"

# ─── Tag Extraction ───────────────────────────────────────

def extract_tags(content: str) -> List[str]:
    """Extract #tag and frontmatter tags from content."""
    tags = set()
    # Inline #tags
    for match in re.finditer(r'(?<!\w)#([^\s#]+)', content):
        tags.add(match.group(1))
    # Frontmatter tags
    fm, _ = parse_frontmatter(content)
    fm_tags = fm.get("tags", [])
    if isinstance(fm_tags, list):
        for t in fm_tags:
            if isinstance(t, str):
                tags.add(t)
    elif isinstance(fm_tags, str):
        tags.add(fm_tags)
    return sorted(tags)

# ─── File Operations ──────────────────────────────────────

def scan_notes(directory: str = "") -> List[dict]:
    """
    Recursively scan for .md files under the vault.
    Returns list of dicts with: title, path, tags, modified_at, size.
    """
    base = _resolve_safe_path(directory) if directory else os.path.realpath(VAULT_ROOT).replace("\\", "/")
    results = []

    for root, dirs, files in os.walk(base):
        # Skip .obsidian and other dot-directories
        dirs[:] = [d for d in dirs if not d.startswith('.')]

        for f in files:
            if not f.endswith('.md'):
                continue
            full = os.path.join(root, f)
            rel = _get_relative_path(full)
            stat = os.stat(full)
            title = f[:-3]  # remove .md

            try:
                with open(full, 'r', encoding='utf-8') as fh:
                    raw = fh.read()
                tags = extract_tags(raw)
            except Exception:
                tags = []

            results.append({
                "title": title,
                "path": rel,
                "tags": tags,
                "modified_at": stat.st_mtime,
                "size": stat.st_size,
            })

    results.sort(key=lambda x: x["modified_at"] or 0, reverse=True)
    return results

def read_note(relative_path: str) -> dict:
    """Read a single note with full content and frontmatter parsing."""
    abs_path = _resolve_safe_path(relative_path)

    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"笔记不存在: {relative_path}")

    stat = os.stat(abs_path)

    if stat.st_size > MAX_FILE_SIZE:
        with open(abs_path, 'r', encoding='utf-8') as fh:
            raw = fh.read()
    else:
        with open(abs_path, 'r', encoding='utf-8') as fh:
            raw = fh.read()

    fm, body = parse_frontmatter(raw)
    tags = extract_tags(raw)
    title = os.path.splitext(os.path.basename(relative_path))[0]

    return {
        "path": relative_path,
        "title": title,
        "content": body,
        "frontmatter": fm,
        "raw": raw,
        "tags": tags,
        "modified_at": stat.st_mtime,
        "size": stat.st_size,
    }

def create_note(relative_path: str, content: str, frontmatter: Optional[dict] = None) -> dict:
    """Create a new .md file with optional frontmatter. Creates intermediate directories."""
    abs_path = _resolve_safe_path(relative_path)

    if os.path.exists(abs_path):
        raise FileExistsError(f"笔记已存在: {relative_path}")

    # Ensure .md extension
    if not abs_path.endswith('.md'):
        abs_path += '.md'

    os.makedirs(os.path.dirname(abs_path), exist_ok=True)

    full_content = serialize_frontmatter(frontmatter or {}, content)

    with open(abs_path, 'w', encoding='utf-8') as fh:
        fh.write(full_content)

    return read_note(relative_path)

def update_note(relative_path: str, content: str, frontmatter: Optional[dict] = None) -> dict:
    """
    Update an existing note.
    If frontmatter is None, preserves original frontmatter.
    """
    abs_path = _resolve_safe_path(relative_path)

    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"笔记不存在: {relative_path}")

    if frontmatter is None:
        # Preserve original frontmatter
        with open(abs_path, 'r', encoding='utf-8') as fh:
            old_raw = fh.read()
        old_fm, _ = parse_frontmatter(old_raw)
        full_content = serialize_frontmatter(old_fm, content)
    else:
        full_content = serialize_frontmatter(frontmatter, content)

    with open(abs_path, 'w', encoding='utf-8') as fh:
        fh.write(full_content)

    return read_note(relative_path)

def delete_note(relative_path: str) -> bool:
    """Delete a .md file. Returns True if deleted, False if not found."""
    abs_path = _resolve_safe_path(relative_path)

    if not os.path.exists(abs_path):
        return False

    os.remove(abs_path)
    return True

def scan_directory_tree(root: str = "") -> dict:
    """
    Build a recursive directory tree structure.
    Returns dict following ObsidianFolderTree shape.
    """
    base = _resolve_safe_path(root) if root else os.path.realpath(VAULT_ROOT).replace("\\", "/")
    vault_root = os.path.realpath(VAULT_ROOT).replace("\\", "/")

    def build_node(path: str) -> dict:
        name = os.path.basename(path)
        is_dir = os.path.isdir(path)
        rel = _get_relative_path(path) if path != vault_root else ""

        if is_dir:
            try:
                entries = sorted(os.listdir(path))
                children = []
                note_count = 0
                for entry in entries:
                    if entry.startswith('.'):
                        continue
                    child_path = os.path.join(path, entry)
                    child_node = build_node(child_path)
                    if child_node:
                        children.append(child_node)
                        if not child_node["is_directory"]:
                            note_count += 1
                        else:
                            note_count += child_node.get("note_count", 0)
                return {
                    "name": name,
                    "path": rel,
                    "is_directory": True,
                    "children": children,
                    "note_count": note_count,
                }
            except PermissionError:
                return None
        else:
            if name.endswith('.md'):
                return {
                    "name": name[:-3],
                    "path": rel,
                    "is_directory": False,
                    "children": [],
                    "note_count": None,
                }
            return None

    root_node = build_node(base)
    # Root should always be a directory
    if root_node is None:
        return {"name": os.path.basename(vault_root), "path": "", "is_directory": True, "children": [], "note_count": 0}
    return root_node
