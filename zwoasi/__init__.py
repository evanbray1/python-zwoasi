"""Interface to the ZWO ASI range of USB cameras.

Calls to the ``zwoasi`` module may raise ``TypeError`` or ``ValueError``
exceptions if an input argument is incorrect. Failure conditions from within
the module may raise exceptions of type ``ZWO_Error``. Errors originating from
the underlying C SDK library are indicated by ``ZWO_IOError``, and failed
``Camera.capture()`` exposures raise ``ZWO_CaptureError``.
"""

import ctypes as c
from ctypes.util import find_library
import logging
import numpy as np
import os
import sys
import time
import traceback
from astropy.io import fits

__author__ = 'Steve Marple'
__version__ = '0.2.0'
__license__ = 'MIT'


def get_num_cameras():
    """Retrieve the number of connected ZWO ASI cameras.

    Returns
    -------
    int
        Number of connected cameras.
    """
    return zwolib.ASIGetNumOfConnectedCameras()


def _get_camera_property(id_):
    prop = _ASI_CAMERA_INFO()
    r = zwolib.ASIGetCameraProperty(prop, id_)
    if r:
        raise zwo_errors[r]
    return prop.get_dict()


def _open_camera(id_):
    r = zwolib.ASIOpenCamera(id_)
    if r:
        raise zwo_errors[r]
    return


def _init_camera(id_):
    r = zwolib.ASIInitCamera(id_)
    if r:
        raise zwo_errors[r]
    return


def _close_camera(id_):
    r = zwolib.ASICloseCamera(id_)
    if r:
        raise zwo_errors[r]
    return


def _get_num_controls(id_):
    num = c.c_int()
    r = zwolib.ASIGetNumOfControls(id_, num)
    if r:
        raise zwo_errors[r]
    return num.value


def _get_control_caps(id_, control_index):
    caps = _ASI_CONTROL_CAPS()
    r = zwolib.ASIGetControlCaps(id_, control_index, caps)
    if r:
        raise zwo_errors[r]
    return caps.get_dict()


def _get_control_value(id_, control_type):
    value = c.c_long()
    auto = c.c_int()
    r = zwolib.ASIGetControlValue(id_, control_type, value, auto)
    if r:
        raise zwo_errors[r]
    return [value.value, bool(auto.value)]


def _set_control_value(id_, control_type, value, auto):
    r = zwolib.ASISetControlValue(id_, control_type, value, auto)
    if r:
        raise zwo_errors[r]
    return


def _get_roi_format(id_):
    roi_width = c.c_int()
    roi_height = c.c_int()
    bins = c.c_int()
    image_type = c.c_int()
    r = zwolib.ASIGetROIFormat(id_, roi_width, roi_height, bins, image_type)
    if r:
        raise zwo_errors[r]
    return [roi_width.value, roi_height.value, bins.value, image_type.value]


def _set_roi_format(id_, width, height, bins, image_type):
    cam_info = _get_camera_property(id_)

    if width < 8:
        raise ValueError('ROI width too small')
    elif width > int(cam_info['MaxWidth'] / bins):
        raise ValueError('ROI width larger than binned sensor width')
    elif width % 8 != 0:
        raise ValueError('ROI width must be multiple of 8')

    if height < 2:
        raise ValueError('ROI height too small')
    elif height > int(cam_info['MaxHeight'] / bins):
        raise ValueError('ROI width larger than binned sensor height')
    elif height % 2 != 0:
        raise ValueError('ROI height must be multiple of 2')

    if cam_info['Name'] in ['ZWO ASI120MM', 'ZWO ASI120MC'] and (width * height) % 1024 != 0:
        raise ValueError(
            'ROI width * height must be multiple of 1024 for ' + cam_info['Name']
        )
    r = zwolib.ASISetROIFormat(id_, width, height, bins, image_type)
    if r:
        raise zwo_errors[r]
    return


def _get_start_position(id_):
    start_x = c.c_int()
    start_y = c.c_int()
    r = zwolib.ASIGetStartPos(id_, start_x, start_y)
    if r:
        raise zwo_errors[r]
    return [start_x.value, start_y.value]


def _set_start_position(id_, start_x, start_y):
    if start_x < 0:
        raise ValueError('X start position too small')
    if start_y < 0:
        raise ValueError('Y start position too small')

    r = zwolib.ASISetStartPos(id_, start_x, start_y)
    if r:
        raise zwo_errors[r]
    return


def _get_dropped_frames(id_):
    dropped_frames = c.c_int()
    r = zwolib.ASIGetDroppedFrames(id_, dropped_frames)
    if r:
        raise zwo_errors[r]
    return dropped_frames.value


def _enable_dark_subtract(id_, filename):
    r = zwolib.ASIEnableDarkSubtract(id_, filename)
    if r:
        raise zwo_errors[r]
    return


def _disable_dark_subtract(id_):
    r = zwolib.ASIDisableDarkSubtract(id_)
    if r:
        raise zwo_errors[r]
    return


def _start_video_capture(id_):
    r = zwolib.ASIStartVideoCapture(id_)
    if r:
        raise zwo_errors[r]
    return


def _stop_video_capture(id_):
    r = zwolib.ASIStopVideoCapture(id_)
    if r:
        raise zwo_errors[r]
    return


def _get_video_data(id_, timeout, buffer_=None):
    if buffer_ is None:
        whbi = _get_roi_format(id_)
        sz = whbi[0] * whbi[1]
        if whbi[3] == ASI_IMG_RGB24:
            sz *= 3
        elif whbi[3] == ASI_IMG_RAW16:
            sz *= 2
        buffer_ = bytearray(sz)
    else:
        if not isinstance(buffer_, bytearray):
            raise TypeError('Supplied buffer must be a bytearray')
        sz = len(buffer_)

    cbuf_type = c.c_char * len(buffer_)
    cbuf = cbuf_type.from_buffer(buffer_)
    r = zwolib.ASIGetVideoData(id_, cbuf, sz, int(timeout))

    if r:
        raise zwo_errors[r]
    return buffer_


def _pulse_guide_on(id_, direction):
    r = zwolib.ASIPulseGuideOn(id_, direction)
    if r:
        raise zwo_errors[r]
    return


def _pulse_guide_off(id_, direction):
    r = zwolib.ASIPulseGuideOff(id_, direction)
    if r:
        raise zwo_errors[r]
    return


def _start_exposure(id_, is_dark):
    r = zwolib.ASIStartExposure(id_, is_dark)
    if r:
        raise zwo_errors[r]
    return


def _stop_exposure(id_):
    r = zwolib.ASIStopExposure(id_)
    if r:
        raise zwo_errors[r]
    return


def _get_exposure_status(id_):
    status = c.c_int()
    r = zwolib.ASIGetExpStatus(id_, status)
    if r:
        raise zwo_errors[r]
    return status.value


def _get_data_after_exposure(id_, buffer_=None):
    if buffer_ is None:
        whbi = _get_roi_format(id_)
        sz = whbi[0] * whbi[1]
        if whbi[3] == ASI_IMG_RGB24:
            sz *= 3
        elif whbi[3] == ASI_IMG_RAW16:
            sz *= 2
        buffer_ = bytearray(sz)
    else:
        if not isinstance(buffer_, bytearray):
            raise TypeError('Supplied buffer must be a bytearray')
        sz = len(buffer_)

    cbuf_type = c.c_char * len(buffer_)
    cbuf = cbuf_type.from_buffer(buffer_)
    r = zwolib.ASIGetDataAfterExp(id_, cbuf, sz)

    if r:
        raise zwo_errors[r]
    return buffer_


def _get_id(id_):
    id2 = _ASI_ID()
    r = zwolib.ASIGetID(id_, id2)
    if r:
        raise zwo_errors[r]
    return id2.get_id()


def _set_id(id_, new_id):
    id2 = _ASI_ID(new_id.encode())
    r = zwolib.ASISetID(id_, id2)
    if r:
        raise zwo_errors[r]


def _get_gain_offset(id_):
    offset_highest_DR = c.c_int()
    offset_unity_gain = c.c_int()
    gain_lowest_RN = c.c_int()
    offset_lowest_RN = c.c_int()
    r = zwolib.ASIGetGainOffset(id_, offset_highest_DR, offset_unity_gain,
                                gain_lowest_RN, offset_lowest_RN)
    if r:
        raise zwo_errors[r]
    return [offset_highest_DR.value, offset_unity_gain.value,
            gain_lowest_RN.value, offset_lowest_RN.value]


def _get_trigger_output_io_conf(id_, pin):
    bPinHigh = c.c_int()
    lDelay = c.c_long()
    lDuration = c.c_long()
    r = zwolib.ASIGetTriggerOutputIOConf(id_, pin, bPinHigh, lDelay, lDuration)

    if r:
        raise zwo_errors[r]
    return [bPinHigh.value, lDelay.value, lDuration.value]


def _set_trigger_output_io_conf(id_, pin, bPinHigh, lDelay, lDuration):
    r = zwolib.ASISetTriggerOutputIOConf(id_, pin, bPinHigh, lDelay, lDuration)

    if r:
        raise zwo_errors[r]
    return


def _get_camera_support_mode(id_):
    mode = _ASI_SUPPORTED_MODE()

    r = zwolib.ASIGetCameraSupportMode(id_, mode)
    if r:
        raise zwo_errors[r]
    return mode.get_dict()


def _get_camera_mode(id_):
    mode = c.c_int()
    r = zwolib.ASIGetCameraMode(id_, mode)
    if r:
        raise zwo_errors[r]
    return mode.value


def _set_camera_mode(id_, mode):
    r = zwolib.ASISetCameraMode(id_, mode)
    if r:
        raise zwo_errors[r]
    return


def _send_soft_trigger(id_, bStart):
    r = zwolib.ASISendSoftTrigger(id_, bStart)
    if r:
        raise zwo_errors[r]
    return


def _save_fits(filename, img):
    try:
        from astropy.io import fits
    except ImportError as exc:
        raise ImportError(
            'astropy is required to save images as FITS files (pip install astropy).'
        ) from exc
    fits.writeto(filename, img, overwrite=True)
    logger.debug('wrote %s', filename)


def list_cameras():
    """Retrieve the model names of all connected ZWO ASI cameras.

    Returns
    -------
    list of str
        Model names of connected cameras, ordered by camera index.
    """
    r = []
    for id_ in range(get_num_cameras()):
        r.append(_get_camera_property(id_)['Name'])
    return r


class ZWO_Error(Exception):
    """Base exception class for errors raised by the ``zwoasi`` module.

    Parameters
    ----------
    message : str
        Human-readable error description.
    """
    def __init__(self, message):
        Exception.__init__(self, message)


class ZWO_IOError(ZWO_Error):
    """Exception class for errors returned from the ASI SDK library.

    Parameters
    ----------
    message : str
        Human-readable error description.
    error_code : int or None, optional
        Integer error code returned by the ASI SDK C library.

    Attributes
    ----------
    error_code : int or None
        Integer error code returned by the ASI SDK C library.
    """
    def __init__(self, message, error_code=None):
        ZWO_Error.__init__(self, message)
        self.error_code = error_code


class ZWO_CaptureError(ZWO_Error):
    """Exception class raised when ``Camera.capture()`` fails.

    Parameters
    ----------
    message : str
        Human-readable error description.
    exposure_status : int or None, optional
        SDK exposure status constant (``ASI_EXP_*``).

    Attributes
    ----------
    exposure_status : int or None
        SDK exposure status constant (``ASI_EXP_*``).
    """
    def __init__(self, message, exposure_status=None):
        ZWO_Error.__init__(self, message)
        self.exposure_status = exposure_status


class Camera(object):
    """Representation of a ZWO ASI camera.

    Opens and initializes the specified camera on construction, and
    automatically closes the camera in its destructor if still open.

    Parameters
    ----------
    id_ : int or str
        Camera index (from ``0`` to ``get_num_cameras() - 1``) or camera model
        name (with or without a leading ``'ZWO '`` prefix).

    Raises
    ------
    IndexError
        If ``id_`` is an integer outside ``[0, get_num_cameras() - 1]``.
    ValueError
        If ``id_`` is a string and no connected camera matches that model name.
    TypeError
        If ``id_`` is neither ``int`` nor ``str``.
    ZWO_IOError
        If opening or initializing the camera fails in the SDK.
    """
    def __init__(self, id_):
        if isinstance(id_, int):
            if id_ >= get_num_cameras() or id_ < 0:
                raise IndexError('Invalid id')
        elif isinstance(id_, str):
            # Find first matching camera model
            found = False
            for n in range(get_num_cameras()):
                model = _get_camera_property(n)['Name']
                if model in (id_, 'ZWO ' + id_):
                    found = True
                    id_ = n
                    break
            if not found:
                raise ValueError('Could not find camera model %s' % id_)

        else:
            raise TypeError('Unknown type for id')

        self.id = id_
        self.default_timeout = -1
        try:
            _open_camera(id_)
            self.closed = False

            _init_camera(id_)
        except Exception:
            self.closed = True
            _close_camera(id_)
            logger.error('could not open camera ' + str(id_))
            logger.debug(traceback.format_exc())
            raise

    # ------------------------------------------------------------------
    # Convenience methods for common controls
    # ------------------------------------------------------------------

    def set_exposure(self, value_us):
        """Set the exposure time.

        Parameters
        ----------
        value_us : int
            Exposure time in microseconds.
        """
        self.set_control_value(ASI_EXPOSURE, int(value_us))

    def get_exposure(self):
        """Return the current exposure time in microseconds.

        Returns
        -------
        int
            Exposure time in microseconds.
        """
        return self.get_control_value(ASI_EXPOSURE)[0]

    def set_gain(self, value):
        """Set the camera gain.

        Parameters
        ----------
        value : int
            Gain value (valid range is camera-dependent).
        """
        self.set_control_value(ASI_GAIN, int(value))

    def get_gain(self):
        """Return the current gain value.

        Returns
        -------
        int
            Current gain setting.
        """
        return self.get_control_value(ASI_GAIN)[0]

    def set_brightness(self, value):
        """Set the brightness (offset) value.

        Parameters
        ----------
        value : int
            Brightness value (valid range is camera-dependent).
        """
        self.set_control_value(ASI_BRIGHTNESS, int(value))

    def get_brightness(self):
        """Return the current brightness (offset) value.

        Returns
        -------
        int
            Current brightness setting.
        """
        return self.get_control_value(ASI_BRIGHTNESS)[0]

    def get_temperature(self):
        """Return the sensor temperature in degrees Celsius.

        The ZWO SDK reports temperature as 10 * degrees C; this method
        converts to Celsius automatically.

        Returns
        -------
        float
            Sensor temperature in °C.
        """
        return self.get_control_value(ASI_TEMPERATURE)[0] / 10.0

    def set_cooler(self, enabled, target_temp=None):
        """Enable or disable the TEC cooler.

        Parameters
        ----------
        enabled : bool
            True to turn the cooler on, False to turn it off.
        target_temp : int or None, optional
            Target sensor temperature in °C.  Applied only when
            ``enabled=True`` and a value is provided.
        """
        self.set_control_value(ASI_COOLER_ON, int(bool(enabled)))
        if enabled and target_temp is not None:
            self.set_control_value(ASI_TARGET_TEMP, int(target_temp))

    def get_cooler(self):
        """Return whether the cooler is on and the target temperature.

        Returns
        -------
        dict
            ``{'enabled': bool, 'target_temp': int}``
        """
        return {
            'enabled': bool(self.get_control_value(ASI_COOLER_ON)[0]),
            'target_temp': self.get_control_value(ASI_TARGET_TEMP)[0],
        }

    # ------------------------------------------------------------------
    # Original, more explicit methods for all controls and settings
    # ------------------------------------------------------------------

    def __del__(self):
        self.close()

    def get_serial_number(self, id_):
        """Retrieve the factory-assigned 16-character hexadecimal serial number.

        Unlike other ``Camera`` methods, ``id_`` must be passed explicitly
        (e.g. ``camera.get_serial_number(camera.id)``). Distinct from the
        user-programmable ID string accessed via ``get_id()``.

        Parameters
        ----------
        id_ : int
            Camera index (pass ``camera.id`` for this camera instance).

        Returns
        -------
        str
            16-character hexadecimal serial number string.
        """
        serial = _ASI_SN()
        r = zwolib.ASIGetSerialNumber(id_, serial)
        if r:
            raise zwo_errors[r]
        return serial.get_serial_number()

    def get_camera_property(self):
        """Retrieve static properties and capabilities of the camera.

        Includes sensor dimensions (``'MaxWidth'``, ``'MaxHeight'``), pixel
        size in micrometres (``'PixelSize'``), ``'BitDepth'``, ``'ElecPerADU'``,
        ``'BayerPattern'``, ``'SupportedBins'``, ``'SupportedVideoFormat'``,
        boolean capability flags (``'IsColorCam'``, ``'MechanicalShutter'``,
        ``'IsCoolerCam'``, ``'IsUSB3Host'``, ``'IsUSB3Camera'``), and integer
        (``0``/``1``) capability fields (``'IsTriggerCam'``, ``'ST4Port'``).

        Returns
        -------
        dict
            Dictionary of camera properties and capability flags.
        """
        return _get_camera_property(self.id)

    def get_num_controls(self):
        """Retrieve the number of configurable controls supported by the camera.

        Returns
        -------
        int
            Number of supported controls.
        """
        return _get_num_controls(self.id)

    def get_controls(self):
        """Retrieve capability descriptors for all controls supported by the camera.

        Returns
        -------
        dict
            Dictionary keyed by control name (e.g. ``'Exposure'``, ``'Gain'``).
            Each value is a ``dict`` containing ``'Name'``, ``'Description'``,
            ``'MinValue'``, ``'MaxValue'``, ``'DefaultValue'``,
            ``'IsAutoSupported'``, ``'IsWritable'``, and ``'ControlType'`` (the
            corresponding ``ASI_*`` constant).
        """
        r = {}
        for i in range(self.get_num_controls()):
            d = _get_control_caps(self.id, i)
            r[d['Name']] = d
        return r

    def set_controls(self):
        """Unimplemented placeholder method (no-op).

        Use ``set_control_value()`` or convenience methods such as
        ``set_exposure()`` and ``set_gain()`` instead.
        """
        pass

    def get_roi_format(self):
        """Retrieve the current region of interest (ROI) format.

        Returns
        -------
        list
            ``[width, height, bins, image_type]``, where ``width`` and
            ``height`` are in binned pixels, ``bins`` is the integer pixel
            binning factor, and ``image_type`` is an ``ASI_IMG_*`` constant.
        """
        return _get_roi_format(self.id)

    def set_roi_format(self, width, height, bins, image_type):
        """Set the region of interest (ROI) dimensions, pixel binning, and image format.

        ``width`` must be a multiple of 8 and ``height`` must be a multiple of 2
        (in binned pixels); for ``ZWO ASI120MM`` and ``ZWO ASI120MC`` cameras,
        ``width * height`` must also be a multiple of 1024. See ``set_roi()``
        for a higher-level helper that also centers or updates the ROI start
        position.

        Parameters
        ----------
        width : int
            ROI width in binned pixels.
        height : int
            ROI height in binned pixels.
        bins : int
            Pixel binning factor (e.g. ``1``, ``2``).
        image_type : int
            Image format constant (``ASI_IMG_RAW8``, ``ASI_IMG_RGB24``,
            ``ASI_IMG_RAW16``, or ``ASI_IMG_Y8``).

        Raises
        ------
        ValueError
            If ``width`` or ``height`` violates sensor bounds or alignment
            constraints.
        """
        _set_roi_format(self.id, width, height, bins, image_type)

    def get_roi_start_position(self):
        """Retrieve the top-left origin of the ROI in binned sensor coordinates.

        Returns
        -------
        list of int
            ``[start_x, start_y]``.
        """
        return _get_start_position(self.id)

    def set_roi_start_position(self, start_x, start_y):
        """Set the top-left origin of the ROI in binned sensor coordinates.

        Parameters
        ----------
        start_x : int
            Horizontal start coordinate (``>= 0``).
        start_y : int
            Vertical start coordinate (``>= 0``).

        Raises
        ------
        ValueError
            If ``start_x`` or ``start_y`` is negative.
        """
        _set_start_position(self.id, start_x, start_y)

    def get_dropped_frames(self):
        """Retrieve the number of frames dropped so far during video capture.

        Returns
        -------
        int
            Number of dropped frames.
        """
        return _get_dropped_frames(self.id)

    def get_camera_support_mode(self):
        """Retrieve the operating and trigger modes supported by the camera.

        Returns
        -------
        dict
            Dictionary with key ``'SupportedCameraMode'`` mapping to a
            16-element ``list`` of ``ASI_MODE_*`` integer constants, where valid
            modes are terminated by ``ASI_MODE_END`` (``-1``).
        """
        return _get_camera_support_mode(self.id)

    def get_camera_mode(self):
        """Retrieve the camera's active operating mode.

        Returns
        -------
        int
            Active operating mode constant (``ASI_MODE_*``).
        """
        return _get_camera_mode(self.id)

    def set_camera_mode(self, mode):
        """Set the camera's operating or trigger mode.

        Parameters
        ----------
        mode : int
            Operating mode constant (e.g. ``ASI_MODE_NORMAL`` or
            ``ASI_MODE_TRIG_*``).
        """
        _set_camera_mode(self.id, mode)

    def send_soft_trigger(self, bStart):
        """Send a software trigger signal when in a software trigger mode.

        Parameters
        ----------
        bStart : int
            Non-zero (``1``) to start exposure, or ``0`` to stop exposure in
            level-trigger mode.
        """
        _send_soft_trigger(self.id, bStart)

    def set_trigger_output_io_conf(self, pin, bPinHigh, iDelay, iDuration):
        """Configure an external trigger output I/O pin.

        Parameters
        ----------
        pin : int
            Output pin constant (``ASI_TRIG_OUTPUT_PINA`` or
            ``ASI_TRIG_OUTPUT_PINB``).
        bPinHigh : int
            Non-zero (``1``) for an active-high output signal, or ``0`` for
            active-low.
        iDelay : int
            Delay between trigger event and output pulse in microseconds.
        iDuration : int
            Output pulse duration in microseconds (``<= 0`` disables trigger
            output on ``pin``).
        """
        _set_trigger_output_io_conf(self.id, pin, bPinHigh, iDelay, iDuration)

    def get_trigger_output_io_conf(self, pin):
        """Retrieve the trigger output I/O configuration for ``pin``.

        Parameters
        ----------
        pin : int
            Output pin constant (``ASI_TRIG_OUTPUT_PINA`` or
            ``ASI_TRIG_OUTPUT_PINB``).

        Returns
        -------
        list of int
            ``[bPinHigh, lDelay, lDuration]``, where ``lDelay`` and
            ``lDuration`` are in microseconds.
        """
        return _get_trigger_output_io_conf(self.id, pin)

    def close(self):
        """Close the camera in the ASI library.

        The destructor will automatically close the camera if it has not
        already been closed.
        """
        try:
            _close_camera(self.id)
        finally:
            self.closed = True

    def get_roi(self):
        """Retrieve the current region of interest (ROI).

        Returns
        -------
        list of int
            ``[start_x, start_y, width, height]`` in binned sensor coordinates.
        """
        xywh = self.get_roi_start_position()
        whbi = self.get_roi_format()
        xywh.extend(whbi[0:2])
        return xywh

    def set_roi(self, start_x=None, start_y=None, width=None, height=None, bins=None, image_type=None):
        """Set the region of interest (ROI).

        If ``bins`` is not given then the current pixel binning value will be
        used. ROI coordinates are considered after binning has been taken into
        account (e.g. if ``bins=2``, the maximum possible width and height are
        reduced by a factor of two).

        If ``width=None`` or ``height=None`` then the maximum respective binned
        dimension will be used. The ASI SDK requires that ``width`` is a
        multiple of 8 and ``height`` is a multiple of 2; a ``ValueError`` is
        raised otherwise.

        If ``start_x=None`` then the ROI will be horizontally centered. If
        ``start_y=None`` then the ROI will be vertically centered.

        Parameters
        ----------
        start_x : int or None, optional
            Horizontal start coordinate in binned pixels, or ``None`` to center.
        start_y : int or None, optional
            Vertical start coordinate in binned pixels, or ``None`` to center.
        width : int or None, optional
            ROI width in binned pixels (multiple of 8), or ``None`` for maximum.
        height : int or None, optional
            ROI height in binned pixels (multiple of 2), or ``None`` for maximum.
        bins : int or None, optional
            Pixel binning factor, or ``None`` to preserve current binning.
        image_type : int or None, optional
            Image format constant (``ASI_IMG_*``), or ``None`` to preserve
            current image format.

        Raises
        ------
        ValueError
            If ``bins``, dimensions, or start coordinates violate camera bounds
            or alignment constraints.
        """
        cam_info = self.get_camera_property()
        whbi = self.get_roi_format()

        if bins is None:
            bins = whbi[2]
        elif 'SupportedBins' in cam_info and bins not in cam_info['SupportedBins']:
            raise ValueError('Illegal value for bins')

        if image_type is None:
            image_type = whbi[3]

        if width is None:
            width = int(cam_info['MaxWidth'] / bins)
            width -= width % 8  # Must be a multiple of 8

        if height is None:
            height = int(cam_info['MaxHeight'] / bins)
            height -= height % 2  # Must be a multiple of 2

        if start_x is None:
            start_x = int((int(cam_info['MaxWidth'] / bins) - width) / 2)
        if start_x + width > int(cam_info['MaxWidth'] / bins):
            raise ValueError('ROI and start position larger than binned sensor width')
        if start_y is None:
            start_y = int((int(cam_info['MaxHeight'] / bins) - height) / 2)
        if start_y + height > int(cam_info['MaxHeight'] / bins):
            raise ValueError('ROI and start position larger than binned sensor height')

        self.set_roi_format(width, height, bins, image_type)
        self.set_roi_start_position(start_x, start_y)

    def get_control_value(self, control_type):
        """Retrieve the current value and auto-mode flag for a camera control.

        Note that ``ASI_EXPOSURE`` is reported in microseconds and
        ``ASI_TEMPERATURE`` is reported in tenths of a degree Celsius (see
        ``get_exposure()`` and ``get_temperature()`` for convenience wrappers).

        Parameters
        ----------
        control_type : int
            Control type constant (e.g. ``ASI_EXPOSURE``, ``ASI_GAIN``).

        Returns
        -------
        list
            ``[value, auto]``, where ``value`` is an ``int`` and ``auto`` is a
            ``bool``.
        """
        return _get_control_value(self.id, control_type)

    def set_control_value(self, control_type, value, auto=False):
        """Set the value and optional automatic-adjustment mode for a control.

        Automatic exposure, gain, and white-balance adjustments require video
        capture mode (``start_video_capture()``) to be active.

        Parameters
        ----------
        control_type : int
            Control type constant (e.g. ``ASI_EXPOSURE``, ``ASI_GAIN``).
        value : int
            Control value to set (e.g. exposure in microseconds for
            ``ASI_EXPOSURE``).
        auto : bool, optional
            ``True`` to enable automatic adjustment if supported by the control.
        """
        _set_control_value(self.id, control_type, value, auto)

    def get_bin(self):
        """Retrieve the active pixel binning factor.

        A pixel binning of ``1`` means no binning is active; ``2`` indicates
        two pixels horizontally and two pixels vertically are binned.

        Returns
        -------
        int
            Active pixel binning factor.
        """
        return self.get_roi_format()[2]

    def start_exposure(self, is_dark=False):
        """Start an asynchronous single-frame exposure.

        Low-level method; poll ``get_exposure_status()`` until it is no longer
        ``ASI_EXP_WORKING`` and read the resulting frame with
        ``get_data_after_exposure()``, or use ``capture()`` for synchronous
        still capture.

        Parameters
        ----------
        is_dark : bool, optional
            ``True`` to capture a dark frame (closes mechanical shutter if
            present).
        """
        _start_exposure(self.id, is_dark)

    def stop_exposure(self):
        """Abort an in-progress single-frame exposure started with ``start_exposure()``."""
        _stop_exposure(self.id)

    def get_exposure_status(self):
        """Retrieve the current single-frame exposure status.

        Returns
        -------
        int
            One of ``ASI_EXP_IDLE``, ``ASI_EXP_WORKING``, ``ASI_EXP_SUCCESS``,
            or ``ASI_EXP_FAILED``.
        """
        return _get_exposure_status(self.id)

    def get_data_after_exposure(self, buffer_=None):
        """Retrieve raw image bytes after a completed single-frame exposure.

        Low-level method; see ``capture()`` for a higher-level helper that
        returns a shaped ``numpy.ndarray``.

        Parameters
        ----------
        buffer_ : bytearray or None, optional
            Optional pre-allocated ``bytearray`` to receive the raw frame bytes.

        Returns
        -------
        bytearray
            Raw frame bytes.

        Raises
        ------
        TypeError
            If ``buffer_`` is provided and is not a ``bytearray``.
        """
        return _get_data_after_exposure(self.id, buffer_)

    def enable_dark_subtract(self, filename):
        """Enable SDK dark-frame subtraction from a BMP dark-frame file.

        Parameters
        ----------
        filename : bytes
            Path to the BMP dark-frame file encoded as ``bytes``.
        """
        _enable_dark_subtract(self.id, filename)

    def disable_dark_subtract(self):
        """Disable SDK dark-frame subtraction."""
        _disable_dark_subtract(self.id)

    def start_video_capture(self):
        """Enable continuous video capture mode.

        Retrieve video frames with ``capture_video_frame()``.
        """
        return _start_video_capture(self.id)

    def stop_video_capture(self):
        """Leave continuous video capture mode."""
        return _stop_video_capture(self.id)

    def get_video_data(self, timeout=None, buffer_=None):
        """Retrieve raw bytes for a single video frame.

        Low-level method; see ``capture_video_frame()`` for a higher-level
        helper that returns a shaped ``numpy.ndarray`` and optionally saves a
        FITS file.

        Parameters
        ----------
        timeout : int or None, optional
            Timeout in milliseconds, or ``None`` to use ``self.default_timeout``
            (``-1`` waits indefinitely).
        buffer_ : bytearray or None, optional
            Optional pre-allocated ``bytearray`` to receive the raw frame bytes.

        Returns
        -------
        bytearray
            Raw video frame bytes.

        Raises
        ------
        TypeError
            If ``buffer_`` is provided and is not a ``bytearray``.
        """
        if timeout is None:
            timeout = self.default_timeout
        return _get_video_data(self.id, timeout, buffer_)

    def pulse_guide_on(self, direction):
        """Enable ST4 pulse guiding in the specified direction.

        Parameters
        ----------
        direction : int
            Guide direction constant (``ASI_GUIDE_NORTH``, ``ASI_GUIDE_SOUTH``,
            ``ASI_GUIDE_EAST``, or ``ASI_GUIDE_WEST``).
        """
        _pulse_guide_on(self.id, direction)
        return

    def pulse_guide_off(self, direction):
        """Disable ST4 pulse guiding in the specified direction.

        Parameters
        ----------
        direction : int
            Guide direction constant (``ASI_GUIDE_NORTH``, ``ASI_GUIDE_SOUTH``,
            ``ASI_GUIDE_EAST``, or ``ASI_GUIDE_WEST``).
        """
        _pulse_guide_off(self.id, direction)
        return

    def get_id(self):
        """Retrieve the user-programmable camera ID string from flash memory.

        Returns
        -------
        str
            Camera ID string stored in camera flash memory.
        """
        return _get_id(self.id)

    def set_id(self, new_id):
        """Write a custom camera ID string (up to 8 ASCII bytes) to flash memory.

        Parameters
        ----------
        new_id : str
            New camera ID string (up to 8 ASCII characters).
        """
        _set_id(self.id, new_id)

    # Helper functions
    def get_image_type(self):
        """Retrieve the active image format constant.

        Returns
        -------
        int
            One of ``ASI_IMG_RAW8``, ``ASI_IMG_RGB24``, ``ASI_IMG_RAW16``, or
            ``ASI_IMG_Y8``.
        """
        return self.get_roi_format()[3]

    def set_image_type(self, image_type):
        """Set the active image format while preserving ROI dimensions and binning.

        Parameters
        ----------
        image_type : int
            Image format constant (``ASI_IMG_RAW8``, ``ASI_IMG_RGB24``,
            ``ASI_IMG_RAW16``, or ``ASI_IMG_Y8``).
        """
        whbi = self.get_roi_format()
        whbi[3] = image_type
        self.set_roi_format(*whbi)

    def capture(self, initial_sleep=0.01, poll=0.01, buffer_=None,
                filename=None):
        """Capture a single still image.

        Starts a single exposure, polls until completion, and returns the
        reshaped image array. A new buffer is allocated unless a ``bytearray``
        is supplied via ``buffer_``. If ``filename`` is provided, the image is
        written as a FITS file using ``astropy.io.fits.writeto()`` (overwriting
        any existing file).

        Parameters
        ----------
        initial_sleep : float, optional
            Initial delay in seconds before polling exposure status.
        poll : float, optional
            Polling interval in seconds while exposure status is
            ``ASI_EXP_WORKING``.
        buffer_ : bytearray or None, optional
            Optional pre-allocated ``bytearray`` for raw image bytes.
        filename : str or None, optional
            Optional output FITS file path saved via ``astropy.io.fits``.

        Returns
        -------
        numpy.ndarray
            Captured 2D (mono/raw) or 3D (RGB24) image array.

        Raises
        ------
        ZWO_CaptureError
            If the exposure finishes with a status other than
            ``ASI_EXP_SUCCESS``.
        ValueError
            If the active image type is unsupported.
        ImportError
            If ``filename`` is given and ``astropy`` is not installed.
        """
        self.start_exposure()
        if initial_sleep:
            time.sleep(initial_sleep)
        while self.get_exposure_status() == ASI_EXP_WORKING:
            if poll:
                time.sleep(poll)
            pass

        status = self.get_exposure_status()
        if status != ASI_EXP_SUCCESS:
            raise ZWO_CaptureError('Could not capture image', status)

        data = self.get_data_after_exposure(buffer_)
        whbi = self.get_roi_format()
        shape = [whbi[1], whbi[0]]
        if whbi[3] == ASI_IMG_RAW8 or whbi[3] == ASI_IMG_Y8:
            img = np.frombuffer(data, dtype=np.uint8)
        elif whbi[3] == ASI_IMG_RAW16:
            img = np.frombuffer(data, dtype=np.uint16)
        elif whbi[3] == ASI_IMG_RGB24:
            img = np.frombuffer(data, dtype=np.uint8)
            shape.append(3)
        else:
            raise ValueError('Unsupported image type')
        img = img.reshape(shape)

        if filename is not None:
            _save_fits(filename, img)
        return img

    def capture_video_frame(self, buffer_=None, filename=None, timeout=None):
        """Capture a single frame from active video capture mode.

        Video mode must have been started previously with
        ``start_video_capture()``, otherwise a ``ZWO_Error`` will be raised. A
        new buffer will be allocated unless a ``bytearray`` is supplied via
        ``buffer_``. If ``filename`` is provided, the frame is written as a FITS
        file using ``astropy.io.fits.writeto()`` (overwriting any existing
        file). Waits indefinitely unless ``timeout`` (or
        ``self.default_timeout``) is set; the ZWO SDK recommends a timeout in
        milliseconds of twice the exposure time plus 500 ms.

        Parameters
        ----------
        buffer_ : bytearray or None, optional
            Optional pre-allocated ``bytearray`` for raw frame bytes.
        filename : str or None, optional
            Optional output FITS file path saved via ``astropy.io.fits``.
        timeout : int or None, optional
            Timeout in milliseconds, or ``None`` to use
            ``self.default_timeout``.

        Returns
        -------
        numpy.ndarray
            Captured 2D (mono/raw) or 3D (RGB24) video frame array.

        Raises
        ------
        ZWO_IOError
            If video capture is not active or times out.
        ValueError
            If the active image type is unsupported.
        ImportError
            If ``filename`` is given and ``astropy`` is not installed.
        """
        data = self.get_video_data(buffer_=buffer_, timeout=timeout)
        whbi = self.get_roi_format()
        shape = [whbi[1], whbi[0]]
        if whbi[3] == ASI_IMG_RAW8 or whbi[3] == ASI_IMG_Y8:
            img = np.frombuffer(data, dtype=np.uint8)
        elif whbi[3] == ASI_IMG_RAW16:
            img = np.frombuffer(data, dtype=np.uint16)
        elif whbi[3] == ASI_IMG_RGB24:
            img = np.frombuffer(data, dtype=np.uint8)
            shape.append(3)
        else:
            raise ValueError('Unsupported image type')
        img = img.reshape(shape)

        if filename is not None:
            _save_fits(filename, img)

        return img

    def get_control_values(self):
        """Retrieve current integer values for all controls supported by the camera.

        Returns
        -------
        dict
            Dictionary mapping each supported control name (``str``) to its
            current integer value.
        """
        controls = self.get_controls()
        r = {}
        for k in controls:
            r[k] = self.get_control_value(controls[k]['ControlType'])[0]
        return r

    def auto_exposure(self, auto=('Exposure', 'Gain')):
        """Enable automatic adjustment for the specified exposure/gain controls.

        Resets each supported control in ``auto`` (ignoring ``'BandWidth'``) to
        its default value with ``auto=True``. Video capture mode
        (``start_video_capture()``) must be active for the SDK to update
        automatic controls.

        Parameters
        ----------
        auto : tuple or list of str, optional
            Control names to switch to automatic mode.

        Returns
        -------
        list of str
            Names of controls for which automatic mode was enabled.
        """
        controls = self.get_controls()
        r = []
        for ctrl in auto:
            if ctrl == 'BandWidth':
                continue  # auto setting is supported but is not an exposure setting
            if ctrl in controls and controls[ctrl]['IsAutoSupported']:
                self.set_control_value(controls[ctrl]['ControlType'],
                                       controls[ctrl]['DefaultValue'],
                                       auto=True)
                r.append(ctrl)
        return r

    def auto_wb(self, wb=('WB_B', 'WB_R')):
        """Enable automatic white balance for the specified white-balance controls.

        Video capture mode (``start_video_capture()``) must be active for the
        SDK to update automatic white balance.

        Parameters
        ----------
        wb : tuple or list of str, optional
            White-balance control names to switch to automatic mode.

        Returns
        -------
        list of str
            Names of white-balance controls for which automatic mode was
            enabled.
        """
        return self.auto_exposure(auto=wb)


class _ASI_CAMERA_INFO(c.Structure):
    _fields_ = [
        ('Name', c.c_char * 64),
        ('CameraID', c.c_int),
        ('MaxHeight', c.c_long),
        ('MaxWidth', c.c_long),
        ('IsColorCam', c.c_int),
        ('BayerPattern', c.c_int),
        ('SupportedBins', c.c_int * 16),
        ('SupportedVideoFormat', c.c_int * 8),
        ('PixelSize', c.c_double),  # in um
        ('MechanicalShutter', c.c_int),
        ('ST4Port', c.c_int),
        ('IsCoolerCam', c.c_int),
        ('IsUSB3Host', c.c_int),
        ('IsUSB3Camera', c.c_int),
        ('ElecPerADU', c.c_float),
        ('BitDepth', c.c_int),
        ('IsTriggerCam', c.c_int),

        ('Unused', c.c_char * 16)
    ]

    def get_dict(self):
        r = {}
        for k, _ in self._fields_:
            v = getattr(self, k)
            if sys.version_info[0] >= 3 and isinstance(v, bytes):
                v = v.decode()
            r[k] = v
        del r['Unused']

        r['SupportedBins'] = []
        for i in range(len(self.SupportedBins)):
            if self.SupportedBins[i]:
                r['SupportedBins'].append(self.SupportedBins[i])
            else:
                break
        r['SupportedVideoFormat'] = []
        for i in range(len(self.SupportedVideoFormat)):
            if self.SupportedVideoFormat[i] == ASI_IMG_END:
                break
            r['SupportedVideoFormat'].append(self.SupportedVideoFormat[i])

        for k in ('IsColorCam', 'MechanicalShutter', 'IsCoolerCam',
                  'IsUSB3Host', 'IsUSB3Camera'):
            r[k] = bool(getattr(self, k))
        return r


class _ASI_CONTROL_CAPS(c.Structure):
    _fields_ = [
        ('Name', c.c_char * 64),
        ('Description', c.c_char * 128),
        ('MaxValue', c.c_long),
        ('MinValue', c.c_long),
        ('DefaultValue', c.c_long),
        ('IsAutoSupported', c.c_int),
        ('IsWritable', c.c_int),
        ('ControlType', c.c_int),
        ('Unused', c.c_char * 32),
    ]

    def get_dict(self):
        r = {}
        for k, _ in self._fields_:
            v = getattr(self, k)
            if sys.version_info[0] >= 3 and isinstance(v, bytes):
                v = v.decode()
            r[k] = v
        del r['Unused']
        for k in ('IsAutoSupported', 'IsWritable'):
            r[k] = bool(getattr(self, k))
        return r


class _ASI_ID(c.Structure):
    _fields_ = [('id', c.c_char * 8)]

    def get_id(self):
        # return self.id
        v = self.id
        if sys.version_info[0] >= 3 and isinstance(v, bytes):
            v = v.decode()
        return v

class _ASI_SN(c.Structure):
    _fields_ = [('sn', c.c_ubyte * 8)]

    def get_serial_number(self):
        return '{:016x}'.format(int.from_bytes(self.sn, byteorder='big'))


class _ASI_SUPPORTED_MODE(c.Structure):
    _fields_ = [('SupportedCameraMode', c.c_int * 16)]

    def get_dict(self):
        base_dict = {k: getattr(self, k) for k, _ in self._fields_}
        base_dict['SupportedCameraMode'] = [int(x) for x in base_dict['SupportedCameraMode']]
        return base_dict


def _sdk_library_filename():
    if sys.platform.startswith('win'):
        return 'ASICamera2.dll'
    elif sys.platform == 'darwin':
        return 'libASICamera2.dylib'
    return 'libASICamera2.so'


def _resolve_library_path(path):
    if not path:
        return None
    expanded = os.path.expanduser(os.path.expandvars(path.strip()))
    if os.path.isfile(expanded):
        return expanded
    if os.path.isdir(expanded):
        lib_name = _sdk_library_filename()
        if sys.platform == 'darwin':
            subdirs = ('', 'mac', os.path.join('lib', 'mac'), 'lib')
        else:
            arch_dir = 'x64' if sys.maxsize > 2**32 else 'x86'
            subdirs = ('', arch_dir, os.path.join('lib', arch_dir), 'lib')
        for sub in subdirs:
            candidate = os.path.join(expanded, sub, lib_name) if sub else os.path.join(expanded, lib_name)
            if os.path.isfile(candidate):
                return candidate
    return None


def _default_sdk_search_dirs():
    dirs = []
    is_64bit = sys.maxsize > 2**32
    if sys.platform.startswith('win'):
        env_roots = []
        if is_64bit:
            for var in ('ProgramW6432', 'ProgramFiles'):
                val = os.environ.get(var)
                if val and val not in env_roots:
                    env_roots.append(val)
            local_appdata = os.environ.get('LOCALAPPDATA')
            if local_appdata:
                dirs.append(os.path.join(local_appdata, 'Programs', 'ASIStudio'))
                dirs.append(os.path.join(local_appdata, 'ASIStudio'))
        else:
            for var in ('ProgramFiles(x86)', 'ProgramFiles'):
                val = os.environ.get(var)
                if val and val not in env_roots:
                    env_roots.append(val)
        for root in env_roots:
            dirs.append(os.path.join(root, 'ASIStudio'))
            dirs.append(os.path.join(root, 'ZWO', 'ASIStudio'))
            dirs.append(os.path.join(root, 'ZWO', 'ASI_SDK'))
            dirs.append(os.path.join(root, 'ZWO'))
    elif sys.platform == 'darwin':
        dirs.extend([
            '/Applications/ASIStudio.app/Contents/Frameworks',
            '/Applications/ASIStudio.app/Contents/MacOS',
            '/opt/homebrew/lib',
            '/usr/local/lib',
        ])
    else:
        dirs.append('/usr/local/lib')
        if is_64bit:
            dirs.append('/usr/local/lib64')
        dirs.append('/usr/lib')
    return dirs


def init(library_file=None):
    """Initialize the ``zwoasi`` module by loading the ZWO ASI SDK shared library.

    When ``library_file`` is ``None``, ``init()`` searches for the platform SDK
    library (``ASICamera2.dll``, ``libASICamera2.so``, or
    ``libASICamera2.dylib``) in the following order:

    1. The ``ZWO_ASI_LIB`` environment variable (file or directory path).
    2. Standard system library paths via ``ctypes.util.find_library('ASICamera2')``.
    3. Common ZWO installation directories (such as ZWO ``ASIStudio``).

    Both ``library_file`` and ``ZWO_ASI_LIB`` may point either directly to the
    shared library file or to an SDK/application directory (including SDK roots
    containing ``x64``/``x86`` or ``lib/x64``/``lib/x86`` subdirectories).

    ``zwoasi`` calls ``init()`` automatically on import; if the SDK library is
    only supplied later via ``init('/path/to/ASICamera2.dll')``, call ``init()``
    explicitly before invoking camera functions. Once initialized, subsequent
    calls to ``init()`` do nothing.

    Parameters
    ----------
    library_file : str or None, optional
        Path to the ZWO ASI SDK shared library file or directory, or ``None``
        to search ``ZWO_ASI_LIB``, system paths, and common install locations.

    Raises
    ------
    ZWO_Error
        If the ASI SDK shared library cannot be found or loaded.
    """
    global zwolib

    if zwolib is not None:
        # Library already initialized. do nothing
        return

    if library_file is not None:
        resolved = _resolve_library_path(library_file)
        if resolved is not None:
            candidates = [resolved]
        elif os.path.isdir(os.path.expanduser(os.path.expandvars(library_file.strip()))):
            raise ZWO_Error(
                'ASI SDK library (%s) not found in directory: %s'
                % (_sdk_library_filename(), library_file)
            )
        else:
            candidates = [os.path.expanduser(os.path.expandvars(library_file.strip()))]
    else:
        candidates = []
        env_lib = os.getenv('ZWO_ASI_LIB')
        if env_lib and env_lib.strip():
            resolved_env = _resolve_library_path(env_lib)
            if resolved_env is not None:
                candidates.append(resolved_env)
            else:
                logger.warning(
                    'ASI SDK library not found at ZWO_ASI_LIB=%r; falling back to system search',
                    env_lib,
                )

        sys_lib = find_library('ASICamera2')
        if sys_lib and sys_lib not in candidates:
            candidates.append(sys_lib)

        for search_dir in _default_sdk_search_dirs():
            resolved_dir = _resolve_library_path(search_dir)
            if resolved_dir and resolved_dir not in candidates:
                candidates.append(resolved_dir)

    if not candidates:
        raise ZWO_Error(
            'ASI SDK library (%s) not found. Set the ZWO_ASI_LIB environment '
            'variable or pass the library path to zwoasi.init().'
            % _sdk_library_filename()
        )

    loaded_lib = None
    last_error = None
    for candidate in candidates:
        try:
            loaded_lib = c.cdll.LoadLibrary(candidate)
            break
        except OSError as e:
            last_error = (candidate, e)
            logger.debug('Could not load ASI SDK candidate %r: %s', candidate, e)

    if loaded_lib is None:
        raise ZWO_Error(
            'Could not load ASI SDK library %r: %s' % (last_error[0], last_error[1])
        )

    zwolib = loaded_lib

    zwolib.ASIGetSerialNumber.argtypes = [c.c_int, c.POINTER(_ASI_SN)]
    zwolib.ASIGetSerialNumber.restype = c.c_int

    zwolib.ASIGetNumOfConnectedCameras.argtypes = []
    zwolib.ASIGetNumOfConnectedCameras.restype = c.c_int

    zwolib.ASIGetCameraProperty.argtypes = [c.POINTER(_ASI_CAMERA_INFO), c.c_int]
    zwolib.ASIGetCameraProperty.restype = c.c_int

    zwolib.ASIOpenCamera.argtypes = [c.c_int]
    zwolib.ASIOpenCamera.restype = c.c_int

    zwolib.ASIInitCamera.argtypes = [c.c_int]
    zwolib.ASIInitCamera.restype = c.c_int

    zwolib.ASICloseCamera.argtypes = [c.c_int]
    zwolib.ASICloseCamera.restype = c.c_int

    zwolib.ASIGetNumOfControls.argtypes = [c.c_int, c.POINTER(c.c_int)]
    zwolib.ASIGetNumOfControls.restype = c.c_int

    zwolib.ASIGetControlCaps.argtypes = [c.c_int, c.c_int,
                                         c.POINTER(_ASI_CONTROL_CAPS)]
    zwolib.ASIGetControlCaps.restype = c.c_int

    zwolib.ASIGetControlValue.argtypes = [c.c_int,
                                          c.c_int,
                                          c.POINTER(c.c_long),
                                          c.POINTER(c.c_int)]
    zwolib.ASIGetControlValue.restype = c.c_int

    zwolib.ASISetControlValue.argtypes = [c.c_int, c.c_int, c.c_long, c.c_int]
    zwolib.ASISetControlValue.restype = c.c_int

    zwolib.ASIGetROIFormat.argtypes = [c.c_int,
                                       c.POINTER(c.c_int),
                                       c.POINTER(c.c_int),
                                       c.POINTER(c.c_int),
                                       c.POINTER(c.c_int)]
    zwolib.ASIGetROIFormat.restype = c.c_int

    zwolib.ASISetROIFormat.argtypes = [c.c_int, c.c_int, c.c_int, c.c_int, c.c_int]
    zwolib.ASISetROIFormat.restype = c.c_int

    zwolib.ASIGetStartPos.argtypes = [c.c_int,
                                      c.POINTER(c.c_int),
                                      c.POINTER(c.c_int)]
    zwolib.ASIGetStartPos.restype = c.c_int

    zwolib.ASISetStartPos.argtypes = [c.c_int, c.c_int, c.c_int]
    zwolib.ASISetStartPos.restype = c.c_int

    zwolib.ASIGetDroppedFrames.argtypes = [c.c_int, c.POINTER(c.c_int)]
    zwolib.ASIGetDroppedFrames.restype = c.c_int

    zwolib.ASIEnableDarkSubtract.argtypes = [c.c_int, c.POINTER(c.c_char)]
    zwolib.ASIEnableDarkSubtract.restype = c.c_int

    zwolib.ASIDisableDarkSubtract.argtypes = [c.c_int]
    zwolib.ASIDisableDarkSubtract.restype = c.c_int

    zwolib.ASIStartVideoCapture.argtypes = [c.c_int]
    zwolib.ASIStartVideoCapture.restype = c.c_int

    zwolib.ASIStopVideoCapture.argtypes = [c.c_int]
    zwolib.ASIStopVideoCapture.restype = c.c_int

    zwolib.ASIGetVideoData.argtypes = [c.c_int,
                                       c.POINTER(c.c_char),
                                       c.c_long,
                                       c.c_int]
    zwolib.ASIGetVideoData.restype = c.c_int

    zwolib.ASIPulseGuideOn.argtypes = [c.c_int, c.c_int]
    zwolib.ASIPulseGuideOn.restype = c.c_int

    zwolib.ASIPulseGuideOff.argtypes = [c.c_int, c.c_int]
    zwolib.ASIPulseGuideOff.restype = c.c_int

    zwolib.ASIStartExposure.argtypes = [c.c_int, c.c_int]
    zwolib.ASIStartExposure.restype = c.c_int

    zwolib.ASIStopExposure.argtypes = [c.c_int]
    zwolib.ASIStopExposure.restype = c.c_int

    zwolib.ASIGetExpStatus.argtypes = [c.c_int, c.POINTER(c.c_int)]
    zwolib.ASIGetExpStatus.restype = c.c_int

    zwolib.ASIGetDataAfterExp.argtypes = [c.c_int, c.POINTER(c.c_char), c.c_long]
    zwolib.ASIGetDataAfterExp.restype = c.c_int

    zwolib.ASIGetID.argtypes = [c.c_int, c.POINTER(_ASI_ID)]
    zwolib.ASIGetID.restype = c.c_int

    zwolib.ASISetID.argtypes = [c.c_int, _ASI_ID]
    zwolib.ASISetID.restype = c.c_int

    zwolib.ASIGetGainOffset.argtypes = [c.c_int,
                                        c.POINTER(c.c_int),
                                        c.POINTER(c.c_int),
                                        c.POINTER(c.c_int),
                                        c.POINTER(c.c_int)]
    zwolib.ASIGetGainOffset.restype = c.c_int

    zwolib.ASISetCameraMode.argtypes = [c.c_int, c.c_int]
    zwolib.ASISetCameraMode.restype = c.c_int

    zwolib.ASIGetCameraMode.argtypes = [c.c_int, c.POINTER(c.c_int)]
    zwolib.ASIGetCameraMode.restype = c.c_int

    zwolib.ASIGetCameraSupportMode.argtypes = [c.c_int, c.POINTER(_ASI_SUPPORTED_MODE)]
    zwolib.ASIGetCameraSupportMode.restype = c.c_int

    zwolib.ASISendSoftTrigger.argtypes = [c.c_int, c.c_int]
    zwolib.ASISendSoftTrigger.restype = c.c_int

    zwolib.ASISetTriggerOutputIOConf.argtypes = [c.c_int,
                                                 c.c_int,
                                                 c.c_int,
                                                 c.c_long,
                                                 c.c_long]
    zwolib.ASISetTriggerOutputIOConf.restype = c.c_int

    zwolib.ASIGetTriggerOutputIOConf.argtypes = [c.c_int,
                                                 c.c_int,
                                                 c.POINTER(c.c_int),
                                                 c.POINTER(c.c_long),
                                                 c.POINTER(c.c_long)]
    zwolib.ASIGetTriggerOutputIOConf.restype = c.c_int


logger = logging.getLogger(__name__)

# ASI_BAYER_PATTERN
ASI_BAYER_RG = 0
ASI_BAYER_BG = 1
ASI_BAYER_GR = 2
ASI_BAYER_RB = 3

# ASI_IMGTYPE
ASI_IMG_RAW8 = 0
ASI_IMG_RGB24 = 1
ASI_IMG_RAW16 = 2
ASI_IMG_Y8 = 3
ASI_IMG_END = -1

# ASI_GUIDE_DIRECTION
ASI_GUIDE_NORTH = 0
ASI_GUIDE_SOUTH = 1
ASI_GUIDE_EAST = 2
ASI_GUIDE_WEST = 3

ASI_GAIN = 0
ASI_EXPOSURE = 1
ASI_GAMMA = 2
ASI_WB_R = 3
ASI_WB_B = 4
ASI_BRIGHTNESS = 5
ASI_OFFSET = 5
ASI_BANDWIDTHOVERLOAD = 6
ASI_OVERCLOCK = 7
ASI_TEMPERATURE = 8  # return 10*temperature
ASI_FLIP = 9
ASI_AUTO_MAX_GAIN = 10
ASI_AUTO_MAX_EXP = 11
ASI_AUTO_MAX_BRIGHTNESS = 12
ASI_HARDWARE_BIN = 13
ASI_HIGH_SPEED_MODE = 14
ASI_COOLER_POWER_PERC = 15
ASI_TARGET_TEMP = 16  # not need *10
ASI_COOLER_ON = 17
ASI_MONO_BIN = 18  # lead to less grid at software bin mode for color camera
ASI_FAN_ON = 19
ASI_PATTERN_ADJUST = 20

# ASI_CAMERA_MODE
ASI_MODE_NORMAL = 0 
ASI_MODE_TRIG_SOFT_EDGE = 1
ASI_MODE_TRIG_RISE_EDGE = 2
ASI_MODE_TRIG_FALL_EDGE = 3
ASI_MODE_TRIG_SOFT_LEVEL = 4
ASI_MODE_TRIG_HIGH_LEVEL = 5
ASI_MODE_TRIG_LOW_LEVEL = 6
ASI_MODE_END = -1

# ASI_TRIG_OUTPUT
ASI_TRIG_OUTPUT_PINA = 0
ASI_TRIG_OUTPUT_PINB = 1
ASI_TRIG_OUTPUT_NONE = -1


# ASI_EXPOSURE_STATUS
ASI_EXP_IDLE = 0
ASI_EXP_WORKING = 1
ASI_EXP_SUCCESS = 2
ASI_EXP_FAILED = 3


# Mapping of error numbers to exceptions. Zero is used for success.
zwo_errors = [None,
              ZWO_IOError('Invalid index', 1),
              ZWO_IOError('Invalid ID', 2),
              ZWO_IOError('Invalid control type', 3),
              ZWO_IOError('Camera closed', 4),
              ZWO_IOError('Camera removed', 5),
              ZWO_IOError('Invalid path', 6),
              ZWO_IOError('Invalid file format', 7),
              ZWO_IOError('Invalid size', 8),
              ZWO_IOError('Invalid image type', 9),
              ZWO_IOError('Outside of boundary', 10),
              ZWO_IOError('Timeout', 11),
              ZWO_IOError('Invalid sequence', 12),
              ZWO_IOError('Buffer too small', 13),
              ZWO_IOError('Video mode active', 14),
              ZWO_IOError('Exposure in progress', 15),
              ZWO_IOError('General error', 16),
              ZWO_IOError('Invalid mode', 17)
              ]

zwolib = None
try:
    init()  # Initialize library on import, will only run once.
except ZWO_Error as e:
    logging.warning(str(e))
