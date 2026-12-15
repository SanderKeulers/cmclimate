"""cmclimate: colour-vision-friendly colormaps for weather and climate.

Quick start::

    import cmclimate as cmc

    # generic use, like any matplotlib colormap
    ax.pcolormesh(x, y, anomaly, cmap=cmc.cm.temp_anomaly, vmin=-5, vmax=5)

    # anchored use: colours tied to physical values (0 degC = blue|green)
    cmap, norm = cmc.cm.temperature.continuous(-10, 35)           # degC
    cmap, norm = cmc.cm.temperature.continuous(260, 310, units="K")
    cmap, norm = cmc.cm.temperature.discrete(step=2, vmin=-20, vmax=40)
    ax.pcolormesh(x, y, t2m, cmap=cmap, norm=norm)

All maps are also registered with matplotlib as ``"cmc.<name>"``.
"""

from ._version import __version__
from . import units, levels
from .colormap import AnchoredColormap, AnchoredNorm, ClimateColormap, ColormapNorm
from . import cm
from .cm import get, names, anchored_names, generic_names

__all__ = [
    "__version__",
    "cm",
    "get",
    "names",
    "anchored_names",
    "generic_names",
    "AnchoredColormap",
    "AnchoredNorm",
    "ClimateColormap",
    "ColormapNorm",
    "units",
    "levels",
    "tools",
    "plots",
]


def __getattr__(name):  # lazy sub-modules that import pyplot / colorspacious
    if name in ("tools", "plots"):
        import importlib

        mod = importlib.import_module(f".{name}", __name__)
        globals()[name] = mod
        return mod
    raise AttributeError(f"module 'cmclimate' has no attribute {name!r}")
