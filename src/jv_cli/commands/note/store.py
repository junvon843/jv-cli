import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import yaml


NOTES_DIR = Path(os.environ.get("JV_NOTES_DIR", Path.home() / ".jv" / "notes"))


def _render(text: str, name: str) -> str:
    return text.replace("{{project_name}}", name)


def _create_dirs(parent: Path, tree: dict):
    for dname, subtree in tree.items():
        sub = parent / dname
        sub.mkdir(parents=True, exist_ok=True)
        if subtree:
            _create_dirs(sub, subtree)


def init_project(note_id: int, target_dir: str, project_name: Optional[str]) -> dict:
    """用 YAML 模板初始化项目结构（核心逻辑，不依赖 CLI 框架）."""
    from jv_cli.commands.note.store import get_note

    note = get_note(note_id)
    if note is None:
        raise ValueError(f"Note {note_id} not found.")

    template = yaml.safe_load(note["content"]) or {}
    if not isinstance(template, dict):
        raise ValueError(f"Invalid YAML in note {note_id}: root must be a mapping.")

    base = Path(target_dir).expanduser().resolve()
    base.mkdir(parents=True, exist_ok=True)
    name = project_name or base.name

    created_dirs = []
    if template.get("directories"):
        _create_dirs(base, template["directories"])
        created_dirs = list(template["directories"].keys())

    created_files = []
    skipped_files = []
    for item in template.get("files", []):
        fpath = base / item["path"]
        fpath.parent.mkdir(parents=True, exist_ok=True)
        if fpath.exists():
            skipped_files.append(str(fpath))
            continue

        if "note_id" in item:
            src = get_note(item["note_id"])
            if src is None:
                skipped_files.append(f"{item['path']}: note {item['note_id']} not found")
                continue
            text = src["content"]
        else:
            text = item.get("content", "")

        text = _render(text, name)
        fpath.write_text(text, encoding="utf-8")
        created_files.append(str(fpath))

    return {
        "base": str(base),
        "project_name": name,
        "directories": created_dirs,
        "files": created_files,
        "skipped": skipped_files,
    }


def ensure_dir() -> Path:
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    return NOTES_DIR


def _parse_note(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    meta = {}
    content = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            meta = yaml.safe_load(parts[1]) or {}
            content = parts[2].lstrip("\n")
    return {
        "id": meta.get("id"),
        "name": meta.get("name", ""),
        "group": meta.get("group", ""),
        "created_at": meta.get("created_at", ""),
        "updated_at": meta.get("updated_at", ""),
        "usage_count": meta.get("usage_count", 0),
        "last_used_at": meta.get("last_used_at", ""),
        "content": content,
        "path": str(path),
    }


def _write_note(path: Path, meta: dict, content: str) -> None:
    front = yaml.dump(meta, allow_unicode=True, sort_keys=False)
    text = f"---\n{front}---\n\n{content}"
    path.write_text(text, encoding="utf-8")


def list_notes(group: Optional[str] = None) -> list[dict]:
    ensure_dir()
    notes = []
    for p in sorted(NOTES_DIR.glob("*.md"), key=lambda x: int(x.stem)):
        note = _parse_note(p)
        if note["id"] is None:
            continue
        if group and note.get("group") != group:
            continue
        notes.append(note)
    return notes


def get_note(note_id: int) -> Optional[dict]:
    path = NOTES_DIR / f"{note_id}.md"
    if not path.exists():
        return None
    return _parse_note(path)


def next_id() -> int:
    ensure_dir()
    ids = [int(p.stem) for p in NOTES_DIR.glob("*.md") if p.stem.isdigit()]
    return max(ids, default=0) + 1


def save_note(
    note_id: int,
    name: str,
    group: str,
    content: str,
    usage_count: int = 0,
    last_used_at: str = "",
    created_at: Optional[str] = None,
) -> dict:
    ensure_dir()
    path = NOTES_DIR / f"{note_id}.md"
    now = datetime.now(timezone.utc).isoformat()
    meta = {
        "id": note_id,
        "name": name,
        "group": group,
        "updated_at": now,
        "usage_count": usage_count,
        "last_used_at": last_used_at,
    }
    if path.exists():
        old = _parse_note(path)
        meta["created_at"] = old.get("created_at", now)
    else:
        meta["created_at"] = created_at or now
    _write_note(path, meta, content)
    return {**meta, "content": content, "path": str(path)}


def delete_note(note_id: int) -> bool:
    path = NOTES_DIR / f"{note_id}.md"
    if path.exists():
        path.unlink()
        return True
    return False


def list_groups() -> list[str]:
    ensure_dir()
    groups = set()
    for p in NOTES_DIR.glob("*.md"):
        note = _parse_note(p)
        group = note.get("group", "")
        if group:
            groups.add(group)
    return sorted(groups)


def search_notes(keyword: str) -> list[dict]:
    kw = keyword.lower()
    results = []
    for note in list_notes():
        if kw in note["name"].lower() or kw in note["content"].lower():
            results.append(note)
    return results


def bump_usage(note_id: int) -> None:
    note = get_note(note_id)
    if note is None:
        return
    now = datetime.now(timezone.utc).isoformat()
    save_note(
        note_id=note_id,
        name=note["name"],
        group=note["group"],
        content=note["content"],
        usage_count=note.get("usage_count", 0) + 1,
        last_used_at=now,
        created_at=note.get("created_at"),
    )


def try_copy(text: str) -> bool:
    """跨平台复制到剪贴板。"""
    system = platform.system()
    if system == "Windows":
        # 方案1: pyperclip（最可靠，优先尝试）
        try:
            import pyperclip
            pyperclip.copy(text)
            return True
        except ImportError:
            pass
        # 方案2: PowerShell Set-Clipboard（UTF-8 安全）
        try:
            subprocess.run(
                ["powershell", "-command", "Set-Clipboard"],
                input=text.encode("utf-8"),
                check=True,
            )
            return True
        except Exception:
            pass
    elif system == "Darwin":
        try:
            subprocess.run(["pbcopy"], input=text.encode(), check=True)
            return True
        except Exception:
            pass
    else:
        for cmd in (["xclip", "-selection", "clipboard"], ["wl-copy"]):
            try:
                subprocess.run(cmd, input=text.encode(), check=True)
                return True
            except Exception:
                pass
    return False
