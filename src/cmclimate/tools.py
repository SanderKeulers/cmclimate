"""Utilities: CVD simulation, lightness profiles and export to other tools.

Functions that need perceptual colour spaces (:func:`simulate_cvd`,
:func:`lightness`, :func:`cvd_report`) use the optional dependency
`colorspacious <https://colorspacious.readthedocs.io>`_::

    pip install "cmclimate[tools]"
"""

from __future__ import annotations

import warnings
from typing import Optional, Union

import numpy as np
from matplotlib import colors as mcolors

from .colormap import AnchoredColormap

__all__ = [
    "CVD_TYPES",
    "simulate_cvd",
    "lightness",
    "cvd_report",
    "to_hex",
    "to_cpt",
]

#: CVD types understood by :func:`simulate_cvd` (Machado et al., 2009 model).
CVD_TYPES = ("deuteranomaly", "protanomaly", "tritanomaly")


def _colorspacious():
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            import colorspacious
    except ImportError as err:  # pragma: no cover
        raise ImportError(
            "This function needs 'colorspacious': pip install 'cmclimate[tools]'"
        ) from err
    return colorspacious


def _as_cmap(cmap) -> mcolors.Colormap:
    if isinstance(cmap, str):
        from .cm import get

        try:
            return get(cmap)
        except ValueError:
            import matplotlib

            return matplotlib.colormaps[cmap]
    return cmap


def _rgb(cmap, N=256) -> np.ndarray:
    cmap = _as_cmap(cmap)
    return cmap(np.linspace(0, 1, N))[:, :3]


def simulate_cvd(cmap: Union[str, mcolors.Colormap],
                 cvd_type: str = "deuteranomaly", severity: float = 100,
                 N: Optional[int] = None) -> mcolors.ListedColormap:
    """Return how ``cmap`` looks with a colour-vision deficiency.

    Parameters
    ----------
    cmap : str or Colormap
    cvd_type : {"deuteranomaly", "protanomaly", "tritanomaly"}
        Red-green (deutan, protan) or blue-yellow (tritan) deficiency.
    severity : float
        0 (normal vision) to 100 (dichromacy: deuteranopia, protanopia,
        tritanopia).
    N : int, optional
        Number of colours (default: the colormap's own ``N``).
    """
    cs = _colorspacious()
    if cvd_type not in CVD_TYPES:
        raise ValueError(f"cvd_type must be one of {CVD_TYPES}")
    cmap = _as_cmap(cmap)
    N = N or cmap.N
    rgb = cmap(np.linspace(0, 1, N))[:, :3]
    space = {"name": "sRGB1+CVD", "cvd_type": cvd_type, "severity": severity}
    sim = np.clip(cs.cspace_convert(rgb, space, "sRGB1"), 0, 1)
    return mcolors.ListedColormap(sim, name=f"{cmap.name}_{cvd_type[:4]}")


def lightness(cmap: Union[str, mcolors.Colormap], N: int = 256) -> np.ndarray:
    """CAM02-UCS lightness J' (0-100) along the colormap."""
    cs = _colorspacious()
    return cs.cspace_convert(_rgb(cmap, N), "sRGB1", "CAM02-UCS")[:, 0]


def cvd_report(cmap: Union[str, mcolors.Colormap], min_sep: float = 0.2,
               N: int = 256, severity: float = 100) -> dict:
    """Worst-case distinguishability of colours that should look different.

    For every pair of colours that are at least ``min_sep`` apart along the
    colormap (as a fraction of its length), compute the CAM02-UCS colour
    difference as seen with normal vision and with each CVD type, and return
    the smallest one per vision type.  Values below ~5 mean two quite
    different data values can be mistaken for each other; above ~10 they
    are clearly distinct.

    For anchored maps, the numbers stored by the build process (along the
    full palette, with a physically meaningful ``min_sep``) are in
    ``cmap.meta["quality"]``.
    """
    cs = _colorspacious()
    rgb = _rgb(cmap, N)
    x = np.linspace(0, 1, N)
    far = np.abs(x[:, None] - x[None, :]) >= min_sep
    out = {}
    views = {"normal": rgb}
    for t in CVD_TYPES:
        space = {"name": "sRGB1+CVD", "cvd_type": t, "severity": severity}
        views[t] = np.clip(cs.cspace_convert(rgb, space, "sRGB1"), 0, 1)
    for name, v in views.items():
        jab = cs.cspace_convert(v, "sRGB1", "CAM02-UCS")
        d = np.linalg.norm(jab[:, None] - jab[None, :], axis=-1)
        out[name] = float(np.min(np.where(far, d, np.inf)))
    return out


def to_hex(cmap: Union[str, mcolors.Colormap], N: int = 256) -> list:
    """List of ``N`` hex colours sampled evenly along ``cmap``."""
    return [mcolors.to_hex(c) for c in _rgb(cmap, N)]


def to_cpt(cmap: Union[str, mcolors.Colormap], path=None, *,
           units: Optional[str] = None, vmin: Optional[float] = None,
           vmax: Optional[float] = None, n_per_segment: int = 32) -> str:
    """Export a colormap as a GMT/PyGMT ``.cpt`` colour palette table.

    Anchored maps are written in physical units (``units`` to convert),
    with their hard breaks preserved exactly, so the file works directly
    with ``gmt grdimage -C file.cpt``.  Generic maps are written on 0-1
    (rescale them in GMT with ``makecpt -T``).

    Returns the text and, if ``path`` is given, also writes it there.
    """
    cmap = _as_cmap(cmap)
    lines = [f"# cmclimate colour palette: {cmap.name}", "# COLOR_MODEL = RGB"]

    def rgb255(c):
        r, g, b = (int(round(255 * float(x))) for x in c[:3])
        return f"{r}/{g}/{b}"

    if isinstance(cmap, AnchoredColormap):
        cm = cmap.to_units(units) if units is not None else cmap
        lo = cm.domain[0] if vmin is None else vmin
        hi = cm.domain[1] if vmax is None else vmax
        edges = [lo] + [b for b in cm.breaks if lo < b < hi] + [hi]
        for a, b in zip(edges[:-1], edges[1:]):
            if cm.scale == "log":
                z = np.geomspace(a, b, n_per_segment + 1)
            else:
                z = np.linspace(a, b, n_per_segment + 1)
            cols = cm.colors_at(z)
            # colour exactly at the right end of a segment = left limit
            cols[-1] = cm.colors_at([np.nextafter(b, -np.inf)])[0] if b != hi else cols[-1]
            for i in range(n_per_segment):
                lines.append(f"{z[i]:.6g}\t{rgb255(cols[i])}\t{z[i + 1]:.6g}\t"
                             f"{rgb255(cols[i + 1])}")
        lines.append(f"B\t{rgb255(cm.get_under())}")
        lines.append(f"F\t{rgb255(cm.get_over())}")
    else:
        n = 256
        z = np.linspace(0, 1, n + 1)
        cols = cmap(z)
        for i in range(n):
            lines.append(f"{z[i]:.6g}\t{rgb255(cols[i])}\t{z[i + 1]:.6g}\t"
                         f"{rgb255(cols[i + 1])}")
        lines.append(f"B\t{rgb255(cmap.get_under())}")
        lines.append(f"F\t{rgb255(cmap.get_over())}")
    lines.append("N\t128/128/128")
    text = "\n".join(lines) + "\n"
    if path is not None:
        with open(path, "w") as fh:
            fh.write(text)
    return text
