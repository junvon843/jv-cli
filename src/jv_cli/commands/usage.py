import os
from collections import defaultdict
from pathlib import Path


def human_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / 1024 ** 2:.1f} MB"
    else:
        return f"{size_bytes / 1024 ** 3:.1f} GB"


def scan(path: Path, depth: int, current_depth: int = 0) -> list[dict]:
    if current_depth >= depth:
        return []

    results = []
    try:
        for item in path.iterdir():
            if item.is_symlink():
                continue

            if item.is_file():
                try:
                    size = item.stat().st_size
                except (OSError, PermissionError):
                    size = 0
                results.append({
                    "name": item.name,
                    "size": size,
                    "type": item.suffix.lower() or "(no ext)",
                    "is_dir": False,
                })
            elif item.is_dir():
                dir_size = _dir_size(item)
                results.append({
                    "name": item.name + "/",
                    "size": dir_size,
                    "type": "folder",
                    "is_dir": True,
                })
                if current_depth + 1 < depth:
                    results.extend(scan(item, depth, current_depth + 1))
    except PermissionError:
        pass

    return results


def _dir_size(path: Path) -> int:
    total = 0
    try:
        for item in path.rglob("*"):
            if item.is_symlink():
                continue
            if item.is_file():
                try:
                    total += item.stat().st_size
                except (OSError, PermissionError):
                    pass
    except PermissionError:
        pass
    return total


def sort_results(results: list[dict], asc: bool) -> list[dict]:
    return sorted(results, key=lambda x: x["size"], reverse=not asc)


def group_by_type(results: list[dict], asc: bool) -> list[dict]:
    groups = defaultdict(int)
    for r in results:
        groups[r["type"]] += r["size"]

    grouped = [{"name": t, "size": s, "type": t, "is_dir": False} for t, s in groups.items()]
    return sorted(grouped, key=lambda x: x["size"], reverse=not asc)


def format_output(results: list[dict]) -> str:
    max_name = max(len(r["name"]) for r in results)
    max_name = min(max_name, 50)

    total = sum(r["size"] for r in results)
    lines = []
    lines.append(f"{'Name':<{max_name}}  {'Size':>10}  {'Type':<10}")
    lines.append("-" * (max_name + 24))

    for r in results:
        name = r["name"]
        if len(name) > max_name:
            name = name[: max_name - 3] + "..."
        lines.append(f"{name:<{max_name}}  {human_size(r['size']):>10}  {r['type']:<10}")

    lines.append("-" * (max_name + 24))
    lines.append(f"{'Total':<{max_name}}  {human_size(total):>10}")
    return "\n".join(lines)
