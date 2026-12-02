import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import rapida
    import pkgutil
    for mod in pkgutil.iter_modules(rapida.__path__):
        print(mod.name)
    return (mo,)


@app.cell
def _(mo):
    mo.md("""
    # 🚀 New Notebook\nStart building your insights here.
    """)


if __name__ == "__main__":
    app.run()
