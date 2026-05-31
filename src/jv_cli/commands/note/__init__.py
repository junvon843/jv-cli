import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

import typer

from jv_cli.commands.note.store import (
    bump_usage,
    delete_note,
    get_note,
    init_project,
    list_groups,
    list_notes,
    next_id,
    save_note,
    search_notes,
    try_copy,
)

note_app = typer.Typer(name="note", help="管理本地笔记（prompts / snippets / memos）")


@note_app.callback()
def note_main():
    pass


def _unescape(text: str) -> str:
    return text.replace("\\n", "\n").replace("\\t", "\t")


def _out_json(data):
    typer.echo(json.dumps(data, ensure_ascii=False, indent=2))


def _err_json(msg: str):
    _out_json({"error": msg})


def _out_table(headers, rows):
    if not rows:
        typer.echo("(empty)")
        return
    col_widths = [max(len(str(r[i])) for r in rows + [headers]) for i in range(len(headers))]
    sep = " | ".join("-" * (w + 2) for w in col_widths)

    def fmt(row):
        return " | ".join(f" {str(row[i]):<{col_widths[i]}} " for i in range(len(row)))

    typer.echo(fmt(headers))
    typer.echo(sep)
    for row in rows:
        typer.echo(fmt(row))


def _read_stdin() -> str:
    if not sys.stdin.isatty():
        return sys.stdin.read()
    return ""


def _edit_text(default: str = "") -> str:
    """打开系统默认编辑器让用户输入内容。"""
    editor = os.environ.get("EDITOR", "notepad" if os.name == "nt" else "vi")
    with tempfile.NamedTemporaryFile(mode="w+", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(default)
        path = f.name
    try:
        subprocess.run([editor, path], check=True)
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return default
    finally:
        os.unlink(path)


def _group_complete() -> list[str]:
    return list_groups()


@note_app.command(name="list")
def note_list(
    group: Optional[str] = typer.Option(None, "--group", "-g", help="按分组过滤", autocompletion=_group_complete),
    sort_by: str = typer.Option("id", "--sort", help="排序字段 (id/name/created/updated/usage)"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """列出所有笔记。"""
    notes = list_notes(group=group)
    key_map = {
        "id": lambda n: n["id"],
        "name": lambda n: n["name"].lower(),
        "created": lambda n: n.get("created_at", ""),
        "updated": lambda n: n.get("updated_at", ""),
        "usage": lambda n: n.get("usage_count", 0),
    }
    if sort_by not in key_map:
        typer.echo(f"[ERR] 不支持排序字段: {sort_by}", err=True)
        raise typer.Exit(1)
    notes.sort(key=key_map[sort_by], reverse=(sort_by == "usage"))
    if json_out:
        _out_json([{k: v for k, v in n.items() if k != "content"} for n in notes])
        return
    rows = [(str(n["id"]), n["name"], n.get("group", "") or "-", str(n.get("usage_count", 0))) for n in notes]
    _out_table(["ID", "Name", "Group", "Usage"], rows)


@note_app.command(name="show")
def note_show(
    note_id: int = typer.Argument(..., help="笔记 ID"),
    raw: bool = typer.Option(False, "--raw", help="只输出内容（裸文本）"),
    copy_out: bool = typer.Option(False, "--copy", help="复制到剪贴板"),
    no_bump: bool = typer.Option(False, "--no-bump", help="不增加 usage_count（适合 AI 调用）"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """查看笔记详情。"""
    note = get_note(note_id)
    if note is None:
        msg = f"Note {note_id} not found."
        if json_out:
            _err_json(msg)
        else:
            typer.echo(msg, err=True)
        raise typer.Exit(1)
    if not no_bump:
        bump_usage(note_id)
    if raw:
        typer.echo(note["content"])
        return
    if copy_out:
        ok = try_copy(note["content"])
        if ok:
            typer.echo("Copied to clipboard.")
        else:
            typer.echo(note["content"])
            typer.echo("(clipboard tool not found, printed above)", err=True)
        return
    if json_out:
        _out_json(note)
        return
    typer.echo(f"ID:       {note['id']}")
    typer.echo(f"Name:     {note['name']}")
    typer.echo(f"Group:    {note.get('group') or '-'}")
    typer.echo(f"Usage:    {note.get('usage_count', 0)}")
    typer.echo(f"Created:  {note.get('created_at', '-')}")
    typer.echo(f"Updated:  {note.get('updated_at', '-')}")
    typer.echo("-" * 40)
    typer.echo(note["content"])


@note_app.command(name="add")
def note_add(
    name: str = typer.Argument(..., help="笔记名称"),
    content: Optional[str] = typer.Option(None, "--content", "-c", help="笔记内容（不传则交互输入）"),
    content_stdin: bool = typer.Option(False, "--content-stdin", help="从 stdin 读取内容（支持 pipe）"),
    group: str = typer.Option("", "--group", "-g", help="分组", autocompletion=_group_complete),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """新增笔记。"""
    if content_stdin:
        content = _read_stdin()
    elif content is None:
        content = _edit_text()
    if content is None:
        content = ""
    content = _unescape(content)
    note_id = next_id()
    note = save_note(note_id=note_id, name=name, group=group, content=content)
    if json_out:
        _out_json(note)
    else:
        typer.echo(f"Created note {note_id}: {name}")


@note_app.command(name="update")
def note_update(
    note_id: int = typer.Argument(..., help="笔记 ID"),
    name: Optional[str] = typer.Option(None, "--name", "-n", help="新名称"),
    content: Optional[str] = typer.Option(None, "--content", "-c", help="新内容"),
    content_stdin: bool = typer.Option(False, "--content-stdin", help="从 stdin 读取内容"),
    group: Optional[str] = typer.Option(None, "--group", "-g", help="新分组", autocompletion=_group_complete),
    overwrite: bool = typer.Option(False, "--overwrite", help="覆盖模式（默认追加到末尾）"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """更新笔记（改名/改内容/改分组）。"""
    old = get_note(note_id)
    if old is None:
        msg = f"Note {note_id} not found."
        if json_out:
            _err_json(msg)
        else:
            typer.echo(msg, err=True)
        raise typer.Exit(1)
    if content_stdin:
        content = _read_stdin()
    if content is not None:
        content = _unescape(content)
        if not overwrite:
            old_content = old["content"]
            if old_content:
                content = old_content + "\n\n---\n\n" + content
    else:
        content = old["content"]
    note = save_note(
        note_id=note_id,
        name=name if name is not None else old["name"],
        group=group if group is not None else old.get("group", ""),
        content=content,
        usage_count=old.get("usage_count", 0),
        last_used_at=old.get("last_used_at", ""),
        created_at=old.get("created_at"),
    )
    if json_out:
        _out_json(note)
    else:
        typer.echo(f"Updated note {note_id}: {note['name']}")


@note_app.command(name="delete")
def note_delete(
    note_id: int = typer.Argument(..., help="笔记 ID"),
    yes: bool = typer.Option(False, "--yes", "-y", help="跳过确认"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """删除笔记。"""
    note = get_note(note_id)
    if note is None:
        msg = f"Note {note_id} not found."
        if json_out:
            _err_json(msg)
        else:
            typer.echo(msg, err=True)
        raise typer.Exit(1)
    if not yes:
        if not typer.confirm(f"Delete '{note['name']}'?"):
            raise typer.Abort()
    delete_note(note_id)
    if json_out:
        _out_json({"status": "deleted", "id": note_id})
    else:
        typer.echo(f"Deleted note {note_id}.")


@note_app.command(name="search")
def note_search(
    keyword: str = typer.Argument(..., help="搜索关键词"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """搜索笔记（名称+内容）。"""
    results = search_notes(keyword)
    if json_out:
        _out_json([{k: v for k, v in n.items() if k != "content"} for n in results])
        return
    rows = [(str(n["id"]), n["name"], n.get("group", "") or "-") for n in results]
    _out_table(["ID", "Name", "Group"], rows)


@note_app.command(name="copy")
def note_copy(
    note_id: int = typer.Argument(..., help="笔记 ID"),
    name: Optional[str] = typer.Option(None, "--name", "-n", help="新名称（默认原名+副本）"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """复制笔记。"""
    old = get_note(note_id)
    if old is None:
        msg = f"Note {note_id} not found."
        if json_out:
            _err_json(msg)
        else:
            typer.echo(msg, err=True)
        raise typer.Exit(1)
    new_id = next_id()
    new_name = name or f"{old['name']} (copy)"
    note = save_note(note_id=new_id, name=new_name, group=old.get("group", ""), content=old["content"])
    if json_out:
        _out_json(note)
    else:
        typer.echo(f"Copied to note {new_id}: {new_name}")


@note_app.command(name="export")
def note_export(
    note_id: int = typer.Argument(..., help="笔记 ID"),
    target_to: Optional[str] = typer.Option(None, "--to", help="目标文件路径（不提供则 stdout 预览）"),
    force: bool = typer.Option(False, "--force", help="强覆盖，不备份"),
    append: bool = typer.Option(False, "--append", help="追加到文件末尾"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """导出笔记内容到文件。"""
    note = get_note(note_id)
    if note is None:
        msg = f"Note {note_id} not found."
        if json_out:
            _err_json(msg)
        else:
            typer.echo(msg, err=True)
        raise typer.Exit(1)

    content = note["content"]

    if target_to is None:
        if json_out:
            _out_json({"id": note_id, "content": content})
        else:
            typer.echo(content)
        return

    dest_path = Path(target_to).expanduser().resolve()
    dest_dir = dest_path.parent
    dest_dir.mkdir(parents=True, exist_ok=True)

    backup_path = None
    if dest_path.exists() and not force and not append:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = dest_path.parent / f"{dest_path.name}.bak.{timestamp}"
        os.rename(dest_path, backup_path)

    mode = "a" if append else "w"
    with open(dest_path, mode, encoding="utf-8") as f:
        if append and dest_path.exists() and dest_path.stat().st_size > 0:
            f.write("\n\n")
        f.write(content)

    if json_out:
        result = {
            "status": "exported",
            "id": note_id,
            "path": str(dest_path),
            "mode": "append" if append else "overwrite" if force else "write",
        }
        if backup_path:
            result["backup"] = str(backup_path)
        _out_json(result)
    else:
        if backup_path:
            typer.echo(f"Backup: {backup_path}")
        action = "Appended to" if append else "Exported to"
        typer.echo(f"{action} {dest_path}")


@note_app.command(name="init")
def note_init(
    note_id: int = typer.Argument(..., help="模板笔记 ID"),
    target_dir: str = typer.Option(".", "--to", help="目标目录（默认：当前目录）"),
    project_name: Optional[str] = typer.Option(None, "--name", "-n", help="项目名称（替换 {{project_name}}）"),
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """用 YAML 模板初始化项目结构。"""
    try:
        result = init_project(note_id, target_dir, project_name)
    except ValueError as e:
        if json_out:
            _err_json(str(e))
        else:
            typer.echo(str(e), err=True)
        raise typer.Exit(1)

    if json_out:
        _out_json(result)
    else:
        typer.echo(f"Initialized: {result['base']}")
        typer.echo(f"Project: {result['project_name']}")
        if result["directories"]:
            typer.echo(f"Dirs: {', '.join(result['directories'])}")
        if result["files"]:
            typer.echo(f"Files: {len(result['files'])}")
        if result["skipped"]:
            typer.echo(f"Skipped: {len(result['skipped'])}")


@note_app.command(name="groups")
def note_groups(
    json_out: bool = typer.Option(False, "--json", help="JSON 输出"),
):
    """列出所有分组。"""
    groups = list_groups()
    if json_out:
        _out_json(groups)
        return
    if not groups:
        typer.echo("(no groups)")
        return
    for g in groups:
        typer.echo(g)
