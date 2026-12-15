"""Standard class boundaries used in meteorology and climatology.

These return plain numpy arrays that you can pass as ``levels=`` to
:meth:`cmclimate.AnchoredColormap.discrete`, ``contourf`` or ``colorbar``.
"""

from __future__ import annotations

import numpy as np

from . import units as _units

__all__ = ["beaufort", "saffir_simpson", "spi", "rain_intensity", "BEAUFORT_NAMES"]

#: Names of the Beaufort classes 0-12.
BEAUFORT_NAMES = [
    "calm", "light air", "light breeze", "gentle breeze", "moderate breeze",
    "fresh breeze", "strong breeze", "near gale", "gale", "strong gale",
    "storm", "violent storm", "hurricane force",
]

# lower bounds (m/s) of Beaufort forces 1..12 (WMO)
_BFT_MS = [0.5, 1.6, 3.4, 5.5, 8.0, 10.8, 13.9, 17.2, 20.8, 24.5, 28.5, 32.7]


def beaufort(units: str = "m/s", include_zero: bool = True) -> np.ndarray:
    """Lower bounds of Beaufort forces 1-12 (WMO), in ``units``.

    >>> beaufort("m/s")[:4]
    array([0. , 0.5, 1.6, 3.4])
    """
    lv = np.array(([0.0] if include_zero else []) + _BFT_MS)
    return _units.convert(lv, "m/s", units, "speed")


def saffir_simpson(units: str = "kt") -> np.ndarray:
    """Lower bounds of Saffir-Simpson categories 1-5 (1-minute sustained wind).

    Defined in knots (64, 83, 96, 113, 137 kt) and converted to ``units``.
    """
    return _units.convert(np.array([64.0, 83, 96, 113, 137]), "kt", units, "speed")


def spi() -> np.ndarray:
    """Class boundaries of the Standardized Precipitation Index (McKee et al., 1993).

    Extremely dry (<= -2), severely dry, moderately dry, near normal
    (-1 < SPI < 1), moderately wet, very wet, extremely wet (>= 2).
    Works for SPEI too. Use with ``extend="both"``.
    """
    return np.array([-2.0, -1.5, -1.0, 1.0, 1.5, 2.0])


def rain_intensity(units: str = "mm/h") -> np.ndarray:
    """Boundaries of light / moderate / heavy / violent rain (AMS/WMO-style).

    0.1 (trace), 2.5, 7.6, 50 mm/h, converted to ``units``.
    """
    return _units.convert(np.array([0.1, 2.5, 7.6, 50.0]), "mm/h", units,
                          "precipitation_rate")
