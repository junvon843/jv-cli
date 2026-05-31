from pathlib import Path

import typer

from jv_cli.commands import read, rename, sortimg, usage
from jv_cli.commands.note import note_app
from jv_cli.utils import clean_path

app = typer.Typer(help="jv 个人 CLI 工具库")


@app.callback()
def main():
    pass


@app.command(name="usage")
def usage_cmd(
    path: Path = typer.Argument(Path("."), help="目标路径"),
    depth: int = typer.Option(1, "--depth", "-d", help="遍历深度"),
    by_type: bool = typer.Option(False, "--by-type", "-t", help="按文件类型分组"),
    asc: bool = typer.Option(False, "--asc", "-a", help="升序排列"),
):
    """分析目录存储占用"""
    if not path.exists():
        typer.echo(f"[ERR] 路径不存在: {path}")
        raise typer.Exit(1)

    results = usage.scan(path, depth)

    if not results:
        typer.echo("[empty] 目录为空或无法访问")
        return

    if by_type:
        results = usage.group_by_type(results, asc)
    else:
        results = usage.sort_results(results, asc)

    typer.echo(usage.format_output(results))


@app.command(name="rename")
def rename_cmd(
    path: Path = typer.Argument(Path("."), help="目标目录"),
    depth: int = typer.Option(1, "--depth", "-d", help="扫描深度"),
    start: int = typer.Option(1, "--start", "-s", help="起始序号"),
    padding: int = typer.Option(0, "--padding", "-p", help="序号位数(0=自动)"),
    dry_run: bool = typer.Option(False, "--dry-run", "-n", help="预览模式"),
    fmt: str = typer.Option("{n}{ext}", "--format", "-f", help="命名格式"),
):
    """批量重命名图片为连续序号"""
    if not path.exists():
        typer.echo(f"[ERR] 路径不存在: {path}")
        raise typer.Exit(1)
    if not path.is_dir():
        typer.echo(f"[ERR] 不是目录: {path}")
        raise typer.Exit(1)

    dir_images = rename.collect_images_by_dir(path, depth)
    total_files = sum(len(imgs) for imgs in dir_images.values())

    if total_files == 0:
        typer.echo("[empty] 未找到图片文件")
        return

    ops = rename.run_rename(path, depth, start, padding, dry_run, fmt)

    if not ops:
        typer.echo(f"[OK] 共 {total_files} 张图片，均已是目标编号，无需处理")
        return

    action = "[预览]" if dry_run else "[OK]"
    for old, new in ops:
        typer.echo(f"{action} {old.name} -> {new.name}")


@app.command(name="sortimg")
def sortimg_cmd(
    path: Path = typer.Argument(Path("."), help="目标目录"),
    depth: int = typer.Option(1, "--depth", "-d", help="扫描深度"),
    start: int = typer.Option(1, "--start", "-s", help="起始序号"),
    padding: int = typer.Option(0, "--padding", "-p", help="序号位数(0=自动)"),
    dry_run: bool = typer.Option(False, "--dry-run", "-n", help="预览模式"),
    fmt: str = typer.Option("{n}{ext}", "--format", "-f", help="命名格式"),
):
    """按扩展名归到子文件夹并编号"""
    if not path.exists():
        typer.echo(f"[ERR] 路径不存在: {path}")
        raise typer.Exit(1)
    if not path.is_dir():
        typer.echo(f"[ERR] 不是目录: {path}")
        raise typer.Exit(1)

    dir_images = sortimg.collect_images_by_dir(path, depth)
    total_files = sum(len(imgs) for imgs in dir_images.values())

    if total_files == 0:
        typer.echo("[empty] 未找到图片文件")
        return

    ops = sortimg.run_sortimg(path, depth, start, padding, dry_run, fmt)

    if not ops:
        typer.echo(f"[OK] 共 {total_files} 张图片，均已是目标编号，无需处理")
        return

    action = "[预览]" if dry_run else "[OK]"
    for old, new in ops:
        typer.echo(f"{action} {old} -> {new}")


@app.command(name="read")
def read_cmd(
    file: str = typer.Argument(..., help="要阅读的文件"),
    output: str = typer.Option(None, "--output", "-o", help="输出到文件"),
):
    """读取文档并转为 Markdown"""
    path = clean_path(file)

    if not path.exists():
        typer.echo(f"[ERR] 文件不存在: {path}")
        raise typer.Exit(1)

    try:
        text = read.read_file(path)
    except ValueError as e:
        typer.echo(f"[ERR] {e}")
        raise typer.Exit(1)

    if output:
        out_path = clean_path(output)
        out_path.write_text(text, encoding="utf-8")
        typer.echo(f"[OK] 已保存到 {out_path}")
    else:
        typer.echo(text)


app.add_typer(note_app)

if __name__ == "__main__":
    app()
