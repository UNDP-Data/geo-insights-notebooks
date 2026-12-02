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


if __name__ == "__main__":
    app.run()
