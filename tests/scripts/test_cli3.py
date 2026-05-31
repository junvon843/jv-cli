import typer

app = typer.Typer()

@app.command()
def hello(name: str = typer.Argument("world")):
    print(f"Hello {name}!")

@app.command()
def bye():
    print("Bye!")

if __name__ == "__main__":
    app()
