# Copilot Instructions for python-zwoasi

## Project Purpose & Structure
- **Goal:** Python bindings for the ZWO ASI v2 camera SDK, enabling control and image capture from ZWO USB cameras.
- **Core logic:** All camera interaction is in `zwoasi/__init__.py` (single-module design, no submodules).
  - Uses `ctypes` to wrap the ZWO C SDK (DLL/SO/DYLIB).
  - Exposes camera enumeration, initialization, control, and image capture.
  - Custom exceptions: `ZWO_Error`, `ZWO_IOError`, `ZWO_CaptureError`.
- **Examples (Updated Demo Suite):**
  - `zwoasi/examples/demo_basic.py`: Streamlined introduction with minimal setup and interactive plotting.
  - `zwoasi/examples/demo_advanced.py`: Comprehensive feature tour including video mode, buffer optimization, and auto-exposure.

## Developer Workflows
- **Build/install:**
  - Use `pip install .` from the repo root (uses `setuptools`, see `pyproject.toml`).
- **Running examples:**
  - Requires ZWO ASI SDK shared library (not bundled).
  - `asi.init()` searches `ZWO_ASI_LIB` (file or directory), system library paths, and common ZWO/ASIStudio install directories, or accepts an explicit path.
  - **Demo progression:** `demo_basic.py` → `demo_advanced.py` for comprehensive learning.
  - **Interactive features:** Demos use `matplotlib` side-by-side comparisons and restore camera settings via `try`/`finally`.
- **Testing:**
  - No formal test suite. Validate via example scripts.
  - Demos include visual verification through side-by-side image comparisons.
- **Docs:**
  - Public functions, classes, and methods use NumPy-style docstrings (no Sphinx `:param:`/`:class:` markup; private `_...` helpers omit docstrings).

## Key Patterns & Conventions
- **ctypes usage:** All SDK calls are wrapped with error checking and custom exceptions.
- **No type hints:** Classic Python style, no type annotations.
- **No test/CI folder:** Manual testing only.
- **No package data:** Only Python code is packaged (see `pyproject.toml`).
- **Image arrays:** Always named `image*` in examples.
- **FITS output:** Images saved as FITS using `astropy.io.fits` (lazy-imported when `filename` is given; not PNG/JPG/Pillow).
- **Visual feedback:** Side-by-side comparisons with colorbars for parameter change demonstrations.

## Integration & Dependencies
- **External:** Requires ZWO ASI SDK (user must provide DLL/SO/DYLIB or have ZWO ASIStudio installed).
- **Python:** Only hard dependency is `numpy` (see `pyproject.toml`).
- **Optional:** `astropy` (for FITS output) and `matplotlib` (for visual demos).

## Quick Reference
- **Initialize SDK:** `asi.init('/path/to/ASICamera2.dll')`
- **List cameras:** `asi.list_cameras()`
- **Open camera:** `camera = asi.Camera(camera_id)`
- **Capture:** Use `camera.capture()` or video methods as in examples.

## Upstream & Further Info
- For missing features, see [camera_zwo_asi](https://github.com/MPI-IS/camera_zwo_asi).
- For SDK details, see ZWO's official documentation.
