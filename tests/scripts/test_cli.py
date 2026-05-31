import typer
from pathlib import Path

app = typer.Typer(help="test")

@app.command()
def usage_cmd(path: Path = typer.Argument(Path("."))):
    print(path)

if __name__ == "__main__":
    app()
