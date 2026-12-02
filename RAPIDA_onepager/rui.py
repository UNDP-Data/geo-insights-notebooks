import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md("""
    # 🚀 New Notebook\nStart building your insights here.
    """)


@app.cell
def _():
    import rapida
    import pkgutil
    for mod in pkgutil.iter_modules(rapida.__path__):
        print(mod.name)


if __name__ == "__main__":
    app.run()
