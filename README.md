# python-zwoasi

Python wrapper for the ZWO ASI v2 camera SDK, enabling configuration, still-frame capture, and video streaming from ZWO USB cameras. This version includes user-friendly convenience methods and expanded NumPy-style documentation across the public API.

For a version of the manufacturer's repo with ONLY improved documentation (no updated functionality), refer to the branch titled `Improved-documentation-only`.

## User-friendly vs original syntax

This fork adds convenience methods so common operations read naturally:

```python
# User-friendly syntax (this fork)
camera.set_exposure(1000)          # microseconds
camera.set_gain(50)
print(camera.get_exposure())       # 1000
print(camera.get_temperature())    # 22.3  (°C, auto-converted to sensible units)

# Original / advanced syntax (still fully supported)
camera.set_control_value(asi.ASI_EXPOSURE, 1000)
camera.set_control_value(asi.ASI_GAIN, 50)
print(camera.get_control_value(asi.ASI_EXPOSURE)[0])  # 1000
```

See `zwoasi/examples/demo_basic.py` for the friendly style and `zwoasi/examples/demo_advanced.py` for the original style with full SDK access.

## Features

- Object-oriented `Camera` interface wrapping the ZWO ASI C SDK via `ctypes`
- User-friendly convenience methods (`set_exposure`, `get_exposure`, `set_gain`, `get_gain`, `set_brightness`, `get_brightness`, `get_temperature`, `set_cooler`, `get_cooler`) alongside full low-level control access
- Still-frame capture (`Camera.capture()`) and continuous video mode (`Camera.capture_video_frame()`) with optional direct FITS output via `astropy.io.fits`
- Control of exposure, gain, gamma, offset/brightness, white balance, TEC cooling, hardware/software binning, ROI, ST4 pulse guiding, and external triggers
- Pre-allocated `bytearray` buffer support for low-overhead frame acquisition
- Step-by-step IDE-friendly basic and advanced visual demos

## Requirements

- **ZWO ASI Camera SDK** (`ASICamera2.dll` on Windows, `libASICamera2.so` on Linux, `libASICamera2.dylib` on macOS), available from [ZWO's Software & Drivers page](https://www.zwoastro.com/software/) (under the *Developers* tab) or installed with ZWO `ASIStudio`
- **Python 3.7+**
- **Required Python package:** `numpy>=1.7` (installed automatically)
- **Optional Python packages:**
  - `astropy` — required only when passing `filename=...` to `capture()` or `capture_video_frame()` to save FITS files
  - `matplotlib` — required only to run the interactive visual demos in `zwoasi/examples/`

## Quickstart

1. **Install `python-zwoasi`:**

   ```bash
   pip install .
   pip install ".[examples]"  # Optionally install astropy and matplotlib
   ```

2. **Configure access to the ZWO ASI SDK library:**

   On `import zwoasi`, the module automatically calls `asi.init()`, searching in order:
   1. The `ZWO_ASI_LIB` environment variable (file path or SDK directory path)
   2. Standard system library paths (`PATH` / `LD_LIBRARY_PATH` / `DYLD_LIBRARY_PATH`)
   3. Common ZWO installation directories (such as ZWO `ASIStudio`)

   - If the SDK library is stored in a custom directory and `ZWO_ASI_LIB` is not set, `import zwoasi` will log a harmless warning; call `asi.init('/path/to/ASICamera2.dll')` (or pass the SDK folder path) before calling any camera functions.
   - Once the SDK library has been initialized, subsequent calls to `asi.init(...)` are no-ops.

3. **Basic usage:**

   ```python
   import zwoasi as asi

   asi.init()  # Or asi.init('/path/to/ASICamera2.dll')

   cameras = asi.list_cameras()
   if not cameras:
       raise RuntimeError('No ZWO ASI cameras found')

   camera = asi.Camera(0)
   try:
       camera.set_exposure(10000)  # 10,000 us (10 ms)
       camera.set_gain(50)
       image = camera.capture()
   finally:
       camera.close()
   ```

## Example Scripts

- `zwoasi/examples/demo_basic.py` — Minimal, easy-to-read script demonstrating camera initialization, user-friendly exposure/gain/ROI adjustment, and side-by-side `matplotlib` visualization.
- `zwoasi/examples/demo_advanced.py` — Guided feature tour covering camera property/control inspection, gamma, pixel binning, offset/brightness, 8-bit vs. 16-bit modes, video mode streaming rates, auto-exposure vs. manual exposure, and TEC cooling control.

## Directory Structure

| Path | Description |
|------|-------------|
| `zwoasi/` | Main Python package (all SDK bindings and `Camera` logic in `zwoasi/__init__.py`) |
| `zwoasi/examples/` | Interactive `matplotlib` example scripts (`demo_basic.py`, `demo_advanced.py`) |
| `docs/` | Legacy Sphinx documentation sources |
| `pyproject.toml` | Package build and distribution metadata |

## Troubleshooting

- **`ZWO_Error: ASI SDK library (...) not found`:** Set the `ZWO_ASI_LIB` environment variable to your SDK library file or folder, or pass it explicitly to `asi.init('/path/to/ASICamera2.dll')` (note that `import zwoasi` logs a warning first when the library is only supplied via a later `asi.init(...)` call, which can be ignored if that call succeeds). On 64-bit Python, ensure you use the `x64` (64-bit) SDK library rather than the `x86` (32-bit) build.
- **Matplotlib GUI backend issues:** If figure windows do not appear when running the demos, uncomment and adjust the `matplotlib.use(...)` line near the top of `demo_basic.py` or `demo_advanced.py` for your environment (e.g. `TkAgg` or `QtAgg`).
- For more details on SDK controls and behavior, see ZWO's official SDK documentation.

## License

MIT License. See `LICENSE` file.
