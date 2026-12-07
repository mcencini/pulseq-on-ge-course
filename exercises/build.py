"""Build the exercise notebooks from the percent-format sources in src/.

Each source gives two notebooks: exercises/<name>.ipynb (browser site and
local Jupyter) and colab/<name>.ipynb, which also has the install cell.

Usage: python exercises/build.py
"""

from pathlib import Path

import jupytext

HERE = Path(__file__).parent
SRC = HERE / "src"
SETUP = (SRC / "_setup.py").read_text()
COLAB = (SRC / "_colab.py").read_text()
VARIANTS = {HERE: SETUP, HERE.parent / "colab": COLAB + SETUP}

for out, setup in VARIANTS.items():
    for src in sorted(SRC.glob("[0-9]*.py")):
        text = src.read_text().replace("# %%\n#INCLUDE _setup.py\n", setup)
        nb = jupytext.reads(text, fmt="py:percent")
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        nb.metadata["colab"] = {"provenance": []}
        # jupytext builds this filter from a set, so its order changes between
        # runs; sort it so that rebuilding an unchanged source is a no-op.
        filt = nb.metadata.get("jupytext", {}).get("cell_metadata_filter")
        if filt:
            keys = filt.split(",")
            nb.metadata["jupytext"]["cell_metadata_filter"] = ",".join(
                sorted(k for k in keys if not k.startswith("-")) + [k for k in keys if k.startswith("-")]
            )
        for i, cell in enumerate(nb.cells):
            cell.id = f"cell-{i:02d}"
        out.mkdir(exist_ok=True)
        jupytext.write(nb, out / f"{src.stem}.ipynb", fmt="ipynb")
        print("wrote", f"{out.name}/{src.stem}.ipynb")
