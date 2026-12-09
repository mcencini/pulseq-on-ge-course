# Pulseq on GE (pge2) course

Hands-on material for writing Pulseq sequences that run well on GE scanners
with the pge2 interpreter.

## Part 1: writing a GE-friendly Pulseq sequence

Each notebook starts from the same 2D gradient echo (gre2d), breaks one
pge2 design rule, shows what the checks report, and asks you to fix it.

| notebook | topic | Colab |
|---|---|---|
| [00_gre2d_reference](exercises/00_gre2d_reference.ipynb) | the GE-friendly gre2d and the check chain: `pulseg.fromSeq`, `pge2.check`, `pge2.validate`, `pge2.serialize` | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/00_gre2d_reference.ipynb) |
| [01_raster_time](exercises/01_raster_time.ipynb) | risk #1: pypulseq's default rasters are not GE's | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/01_raster_time.ipynb) |
| [02_events_in_loop](exercises/02_events_in_loop.ipynb) | risk #2: creating gradients inside the scan loop | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/02_events_in_loop.ipynb) |
| [03a_trid_gre](exercises/03a_trid_gre.ipynb) | risk #3: where TRID labels go (segment consistency and segment length) | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/03a_trid_gre.ipynb) |
| [03b_trid_mprage](exercises/03b_trid_mprage.ipynb) | risk #3 in an MPRAGE: one segment per shot vs one per kind of TR | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/03b_trid_mprage.ipynb) |
| [03c_trid_multislice](exercises/03c_trid_multislice.ipynb) | risk #3 in a multislice sequence: a pure delay segment to fill the TR | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/03c_trid_multislice.ipynb) |
| [04_ssp_windows](exercises/04_ssp_windows.ipynb) | risk #4: room around RF and ADC (SSP packets) at segment edges | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/04_ssp_windows.ipynb) |
| [06_fse_timing](exercises/06_fse_timing.ipynb) | timing: an FSE echo train in one segment, packed gradients | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/06_fse_timing.ipynb) |
| [07_epi_timing](exercises/07_epi_timing.ipynb) | timing: an EPI train in one segment, blips in the readout ramps | [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/mcencini/pulseq-on-ge-course/blob/main/colab/07_epi_timing.ipynb) |

The rules themselves are in the
[pge2 sequence design rules](https://github.com/HarmonizedMRI/SequenceExamples-GE/blob/main/pge2/docs/pge2-sequence-design-rules.md).

## Running the notebooks

The sequences are written in Python with [pypulseq](https://github.com/imr-framework/pypulseq).
They are checked with the same MATLAB toolboxes used before a scan,
[pulseg](https://github.com/HarmonizedMRI/pulseg) and [pge2](https://github.com/HarmonizedMRI/pge2),
running in GNU Octave and called from Python through
[pge2py](https://github.com/mcencini/pge2py), which bundles the toolboxes at
pinned commits, with the calls of the MATLAB toolboxes:

```python
import pge2py as pge2
from pge2py import pulseg

psq = pulseg.fromSeq(seq)
sys_ge = pge2.opts(100e-6, 100e-6, 0.25, 5, 20, "xrm")
params = pge2.check(psq, sys_ge)
pge2.validate(psq, sys_ge)
pge2.serialize(psq, "sequence.pge", pislquant=10, params=params)
```

**In the browser** (nothing to install, runs on your own computer): open the
course site, <https://mcencini.github.io/pulseq-on-ge-course/>, and a notebook.
pge2py runs GNU Octave compiled to WebAssembly inside the browser tab; the site
serves everything, including Python (Pyodide), and the packages are loaded
when the notebook starts: there is no setup cell. Tested in Chrome.

**Google Colab**: use a notebook's badge in the table above and run its first
code cell, which installs this package, pge2py and GNU Octave (about 2 minutes).

**Your own computer**: install [GNU Octave](https://octave.org/download), then,
in this repository,

```bash
pip install -e ".[octave]" jupyterlab
jupyter lab
```

## For course authors

Notebooks are generated from the percent-format scripts in `exercises/src/`,
which diff cleanly. Edit the script, then rebuild and test:

```bash
pip install -e .[dev]
python exercises/build.py
pytest -q
```

`build.py` writes each notebook twice: to `exercises/`, and to `colab/` with
the install cell of `exercises/src/_colab.py`. `exercises/src/_setup.py` holds
the setup cell shared by both.
Solution cells carry Colab's `cellView: form`, so Colab shows them collapsed.
"Your turn" cells are tagged `raises-exception`, so a notebook still runs top
to bottom before the participant fills them in.

The course site is built by `lite/build_site.py` (see `.github/workflows/site.yml`,
which deploys it to GitHub Pages from `main`). To build and try it locally:

```bash
pip install -r lite/requirements.txt
python lite/build_site.py                      # or --pge2py path/to/pge2py.whl
(cd lite/_output && python -m http.server 8768) &
node lite/tests/run_notebook.js http://localhost:8768 00_gre2d_reference.ipynb
```

`run_notebook.js` runs a notebook in headless Chromium with every request
outside the site blocked.
