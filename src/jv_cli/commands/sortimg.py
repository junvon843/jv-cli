import os
from collections import defaultdict
from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".svg"}


def collect_images_by_dir(path: Path, depth: int) -> dict[Path, list[Path]]:
    """按文件夹分组收集图片，跳过已归类的扩展名子文件夹。"""
    sort_dirs = {ext.lstrip(".") for ext in IMAGE_EXTS}
    result: dict[Path, list[Path]] = {}

    for root, dirs, files in os.walk(path):
        current_depth = len(Path(root).relative_to(path).parts)
        if current_depth >= depth:
            dirs[:] = []
            continue

        # 跳过已归类的子文件夹，避免重复处理
        for d in list(dirs):
            if d.lower() in sort_dirs:
                dirs.remove(d)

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


def _sort_in_dir(
    images: list[Path],
    start: int,
    padding: int,
    dry_run: bool,
    fmt: str,
) -> list[tuple[Path, Path]]:
    """单个文件夹内按扩展名归子文件夹并编号。"""
    if not images:
        return []

    # 按扩展名分组
    groups = defaultdict(list)
    for img in images:
        groups[img.suffix.lower()].append(img)

    # 只有一种扩展名，原地编号不建子文件夹
    if len(groups) == 1:
        ext, imgs = next(iter(groups.items()))
        pad = padding if padding > 0 else len(str(start + len(imgs) - 1))

        ops = []
        for i, img in enumerate(imgs, start=start):
            new_name = _format_name(i, ext, pad, fmt)
            if img.name == new_name:
                continue
            new_path = img.parent / new_name
            if new_path.exists() and new_path.resolve() != img.resolve():
                continue
            ops.append((img, new_path))

        if not dry_run:
            for old, new in ops:
                old.rename(new)
        return ops

    # 多种扩展名，按扩展名创建子文件夹
    ops = []
    for ext, imgs in groups.items():
        subdir = imgs[0].parent / ext.lstrip(".")
        if not dry_run and not subdir.exists():
            subdir.mkdir()

        pad = padding if padding > 0 else len(str(start + len(imgs) - 1))

        for i, img in enumerate(imgs, start=start):
            new_name = _format_name(i, ext, pad, fmt)
            new_path = subdir / new_name

            # 已经在目标位置且名字正确，跳过
            if img.name == new_name and img.parent == subdir:
                continue

            # 目标已存在，跳过
            if new_path.exists() and new_path.resolve() != img.resolve():
                continue

            ops.append((img, new_path))

    if not dry_run:
        for old, new in ops:
            old.rename(new)

    return ops


def run_sortimg(
    path: Path,
    depth: int,
    start: int,
    padding: int,
    dry_run: bool,
    fmt: str,
) -> list[tuple[Path, Path]]:
    """执行归类+编号，按文件夹独立处理。"""
    dir_images = collect_images_by_dir(path, depth)
    all_ops = []
    for _dir_path, images in dir_images.items():
        ops = _sort_in_dir(images, start, padding, dry_run, fmt)
        all_ops.extend(ops)
    return all_ops
