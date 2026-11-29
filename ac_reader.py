"""
ac_reader.py - read live telemetry from Assetto Corsa (the original game).

THE IDEA
While you drive, AC keeps its latest numbers (speed, rpm, pedals, lap count...)
in named blocks of memory that Windows lets other programs read. This is called
"shared memory". We open those blocks (read-only, so we can never disturb the
game) and turn the raw bytes into numbers Python understands.

Two blocks matter to us:
  physics  - car data, updated very fast: speed, pedals, gear, rpm, g-forces
  graphics - session data, updated more slowly: lap count, lap timer,
             position around the track

Windows only. The decoding half of this file has been tested with fake data.
The Windows half only runs for real once AC is open, so your first capture is
its real test - see README.md.
"""

import ctypes
import sys
from ctypes import c_float, c_int32, c_uint16

# Values of graphics.status
STATUS_OFF, STATUS_REPLAY, STATUS_LIVE, STATUS_PAUSE = 0, 1, 2, 3


# AC's header file packs its data on 4-byte boundaries. _pack_ = 4 makes ctypes
# lay the fields out the same way, so each one lands at the byte offset AC uses.
# The ORDER of the fields below must match AC's exactly - never reorder them.
class Physics(ctypes.Structure):
    """Start of AC's physics block. AC's block continues past 'abs'; we only
    read the part we might use."""

    _pack_ = 4
    _fields_ = [
        ("packetId", c_int32),
        ("gas", c_float),  # throttle, 0 to 1
        ("brake", c_float),  # brake, 0 to 1
        ("fuel", c_float),
        ("gear", c_int32),
        ("rpms", c_int32),
        ("steerAngle", c_float),
        ("speedKmh", c_float),
        ("velocity", c_float * 3),
        ("accG", c_float * 3),  # acceleration in g, three axes
        ("wheelSlip", c_float * 4),
        ("wheelLoad", c_float * 4),
        ("wheelsPressure", c_float * 4),
        ("wheelAngularSpeed", c_float * 4),
        ("tyreWear", c_float * 4),
        ("tyreDirtyLevel", c_float * 4),
        ("tyreCoreTemperature", c_float * 4),
        ("camberRAD", c_float * 4),
        ("suspensionTravel", c_float * 4),
        ("drs", c_float),
        ("tc", c_float),
        ("heading", c_float),
        ("pitch", c_float),
        ("roll", c_float),
        ("cgHeight", c_float),
        ("carDamage", c_float * 5),
        ("numberOfTyresOut", c_int32),
        ("pitLimiterOn", c_int32),
        ("abs", c_float),
    ]


class Graphics(ctypes.Structure):
    """Start of AC's graphics block. Text fields are 16-bit characters, so we
    declare them as arrays of 16-bit numbers; we don't need to read them."""

    _pack_ = 4
    _fields_ = [
        ("packetId", c_int32),
        ("status", c_int32),  # see STATUS_* above
        ("session", c_int32),
        ("currentTime", c_uint16 * 15),  # text, unused
        ("lastTime", c_uint16 * 15),  # text, unused
        ("bestTime", c_uint16 * 15),  # text, unused
        ("split", c_uint16 * 15),  # text, unused
        ("completedLaps", c_int32),
        ("position", c_int32),
        ("iCurrentTime", c_int32),  # current lap time, milliseconds
        ("iLastTime", c_int32),
        ("iBestTime", c_int32),
        ("sessionTimeLeft", c_float),
        ("distanceTraveled", c_float),
        ("isInPit", c_int32),
        ("currentSectorIndex", c_int32),
        ("lastSectorTime", c_int32),
        ("numberOfLaps", c_int32),
        ("tyreCompound", c_uint16 * 33),  # text, unused
        ("replayTimeMultiplier", c_float),
        ("normalizedCarPosition", c_float),  # 0 to 1 around the lap
    ]


class GameNotRunning(RuntimeError):
    """AC's shared memory could not be opened (game not running, or not Windows)."""


class _Block:
    """One named shared-memory block, opened read-only."""

    FILE_MAP_READ = 0x0004

    def __init__(self, name, struct_type):
        if sys.platform != "win32":
            raise GameNotRunning("Capture only works on Windows.")

        from ctypes import wintypes  # only needed on Windows

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenFileMappingW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        k32.OpenFileMappingW.restype = wintypes.HANDLE
        # restype c_void_p matters: without it Python truncates 64-bit addresses.
        k32.MapViewOfFile.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t,
        ]
        k32.MapViewOfFile.restype = ctypes.c_void_p
        k32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]

        self._k32 = k32
        self._type = struct_type
        self._size = ctypes.sizeof(struct_type)

        # OPEN an existing block only. (Python's built-in mmap would quietly
        # CREATE an empty one if AC isn't running, and that can confuse AC.)
        handle = None
        for tag in (name, "Local\\" + name):
            handle = k32.OpenFileMappingW(self.FILE_MAP_READ, False, tag)
            if handle:
                break
        if not handle:
            raise GameNotRunning(
                f"Could not open '{name}'. Is Assetto Corsa running with a car on track?"
            )

        view = k32.MapViewOfFile(handle, self.FILE_MAP_READ, 0, 0, self._size)
        if not view:
            k32.CloseHandle(handle)
            raise GameNotRunning(f"Found '{name}' but could not map it into memory.")

        self._handle = handle
        self._view = view

    def read(self):
        """Copy the block's current bytes and decode them into a structure."""
        raw = ctypes.string_at(self._view, self._size)
        return self._type.from_buffer_copy(raw)

    def close(self):
        if self._view:
            self._k32.UnmapViewOfFile(self._view)
            self._view = None
        if self._handle:
            self._k32.CloseHandle(self._handle)
            self._handle = None


class ACReader:
    """Use as:  with ACReader() as reader:  physics, graphics = reader.read()"""

    def __init__(self):
        self._physics = _Block("acpmf_physics", Physics)
        try:
            self._graphics = _Block("acpmf_graphics", Graphics)
        except GameNotRunning:
            self._physics.close()
            raise

    def read(self):
        return self._physics.read(), self._graphics.read()

    def close(self):
        self._physics.close()
        self._graphics.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.close()
