"""
Bare minimum ZWO ASI camera demo (user-friendly syntax).

This demo uses the convenient set_exposure(), set_gain(), etc. methods
rather than the lower-level set_control_value(ASI_*, value) calls.
See demo_advanced.py for the original, more explicit syntax.

Locates the ZWO ASI SDK automatically via the ZWO_ASI_LIB environment variable,
standard system library paths, or common ZWO/ASIStudio installation directories.
"""

# import matplotlib
# matplotlib.use('QtAgg')  # Optional: uncomment to force a specific interactive GUI backend
import matplotlib.pyplot as plt
import zwoasi as asi

# Initialize SDK (searches ZWO_ASI_LIB, system paths, and common install locations)
asi.init()
# asi.init('/path/to/ASICamera2.dll')  # Or pass a library file or SDK directory path directly

# Connect to first available camera
cameras = asi.list_cameras()
if not cameras:
    raise RuntimeError('No ZWO ASI cameras found.')

camera = asi.Camera(0)
try:
    camera.set_image_type(asi.ASI_IMG_RAW16)

    # Capture baseline image
    image_baseline = camera.capture()

    # Change exposure, gain, and ROI using user-friendly convenience methods
    # (256x256 satisfies the 1024-pixel multiple required by ASI120 cameras)
    camera.set_exposure(1000)  # microseconds
    camera.set_gain(50)
    camera.set_roi(start_x=100, start_y=100, width=256, height=256)
    image_final = camera.capture()
finally:
    camera.close()

# Plot the baseline and final image side-by-side
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
im0 = ax[0].imshow(image_baseline, cmap='gray')
ax[0].set_title('Baseline Image')
plt.colorbar(im0, ax=ax[0])
im1 = ax[1].imshow(image_final, cmap='gray')
ax[1].set_title('Final Image')
plt.colorbar(im1, ax=ax[1])
fig.tight_layout()
plt.show()
