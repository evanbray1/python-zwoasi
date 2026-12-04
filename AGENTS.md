# Agent Instructions for python-zwoasi

## Audience
- Intended users of this fork are engineers and researchers in astronomy using ZWO cameras in optical testbeds. Keep APIs, docstrings, and examples geared toward laboratory/scientific workflows (e.g. quantitative FITS output, explicit camera control, reproducible state).

## Architecture & Style
- **Single-module design:** Keep all library code in `zwoasi/__init__.py`; do not split into submodules.
- **No type hints:** Maintain classic Python style without type annotations.
- **Docstrings:** Use NumPy-style docstrings for public functions, classes, and methods (no Sphinx `:param:`/`:class:` markup). Omit docstrings on private `_...` helpers.
- **SDK calls:** Wrap all `ctypes` SDK calls with the existing error-checking helpers and custom exceptions (`ZWO_Error`, `ZWO_IOError`, `ZWO_CaptureError`).

## Dependencies & Output
- Keep `numpy` as the only hard dependency.
- Save images as FITS using lazy-imported `astropy.io.fits` (do not use Pillow/PNG/JPG).

## Testing & Demos
- There is no automated test suite or CI (validation requires a physical ZWO camera); do not add a test/CI setup unless requested.
- In example scripts: restore camera settings in `try`/`finally`, name image arrays `image*`, and use side-by-side `matplotlib` plots with colorbars for parameter comparisons.
