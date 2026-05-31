import os
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".svg"}


def collect_images_by_dir(path: Path, depth: int) -> dict[Path, list[Path]]:
    """按文件夹分组收集图片，每组内按文件名排序。
    返回 {文件夹路径: [图片路径列表]}"""
    result: dict[Path, list[Path]] = {}
    for root, dirs, files in os.walk(path):
        current_depth = len(Path(root).relative_to(path).parts)
        if current_depth >= depth:
            dirs[:] = []
            continue

        images = []
        for f in files:
            p = Path(root) / f
            if p.suffix.lower() in IMAGE_EXTS:
                images.append(p)

        if images:
            images.sort(key=lambda p: p.name.lower())
            result[Path(root)] = images

        if current_depth + 1 >= depth:
            dirs[:] = []

    return result


def _format_name(idx: int, ext: str, padding: int, fmt: str) -> str:
    num = str(idx).zfill(padding)
    return fmt.format(n=num, ext=ext)


def _rename_in_dir(
    images: list[Path],
    start: int,
    padding: int,
    dry_run: bool,
    fmt: str,
) -> list[tuple[Path, Path]]:
    """单个文件夹内的重命名逻辑，返回操作列表。"""
    if not images:
        return []

    total = len(images)
    if padding <= 0:
        padding = len(str(start + total - 1))

    ops = []
    for i, img in enumerate(images, start=start):
        ext = img.suffix.lower()
        new_name = _format_name(i, ext, padding, fmt)

        # 已经是目标编号，无需处理
        if img.name == new_name:
            continue

        new_path = img.parent / new_name

        # 目标文件已存在，跳过
        if new_path.exists() and new_path.resolve() != img.resolve():
            continue

        ops.append((img, new_path))

    if not dry_run:
        for old, new in ops:
            old.rename(new)

    return ops


def run_rename(
    path: Path,
    depth: int,
    start: int,
    padding: int,
    dry_run: bool,
    fmt: str,
) -> list[tuple[Path, Path]]:
    """执行重命名，按文件夹独立编号。"""
    dir_images = collect_images_by_dir(path, depth)
    all_ops = []
    for _dir_path, images in dir_images.items():
        ops = _rename_in_dir(images, start, padding, dry_run, fmt)
        all_ops.extend(ops)
    return all_ops
