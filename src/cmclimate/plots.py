"""Quick-look figures of the colormaps (used for the documentation)."""

from __future__ import annotations

from typing import Optional, Sequence

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import cm as mcm

from .cm import get, names as _all_names
from .colormap import AnchoredColormap
from . import units as _units

__all__ = ["colorbar", "show", "cvd_strips", "lightness_plot"]


def colorbar(name, ax=None, *, units: Optional[str] = None, vmin=None, vmax=None,
             discrete: bool = False, orientation: str = "horizontal", label=None,
             extend: Optional[str] = None):
    """Draw a stand-alone colorbar of a cmclimate colormap.

    Anchored maps are drawn on their :attr:`~AnchoredColormap.display`
    range (or ``vmin``/``vmax``) in physical units; generic maps on 0-1
    (diverging: -1..1).
    """
    cmap = get(name) if isinstance(name, str) else name
    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 0.6) if orientation == "horizontal" else (0.8, 5),
                               layout="constrained")
    fig = ax.figure
    if isinstance(cmap, AnchoredColormap):
        if discrete:
            kw = {} if vmin is None and vmax is None else dict(vmin=vmin, vmax=vmax)
            cn = cmap.discrete(units=units, **kw)
        else:
            cn = cmap.continuous(vmin, vmax, units=units)
        if label is None:
            u = _units.pretty(units or cmap.units)
            label = f"{cmap.title} [{u}]" if u else cmap.title
        ext = extend or "both"
    else:
        lo, hi = (-1, 1) if cmap.kind == "diverging" else (0, 1)
        lo = lo if vmin is None else vmin
        hi = hi if vmax is None else vmax
        cn = cmap.continuous(lo, hi)
        if label is None:
            label = cmap.title
        ext = extend or "neither"
    sm = mcm.ScalarMappable(norm=cn.norm, cmap=cn.cmap)
    cb = fig.colorbar(sm, cax=ax, orientation=orientation, extend=ext)
    if discrete and cn.levels is not None:
        from matplotlib import ticker

        cb.set_ticks(cn.levels)
        fmt = ticker.FuncFormatter(lambda v, _: f"{v:g}")
        (cb.ax.xaxis if orientation == "horizontal" else cb.ax.yaxis).set_major_formatter(fmt)
        if len(cn.levels) > 16:
            for lbl in cb.ax.get_xticklabels() + cb.ax.get_yticklabels():
                lbl.set_fontsize("x-small")
    if isinstance(cmap, AnchoredColormap) and cmap.scale == "log":
        from matplotlib import ticker

        loc = ticker.LogLocator(subs=(1.0, 2.0, 5.0))
        cb.ax.xaxis.set_major_locator(loc) if orientation == "horizontal" else \
            cb.ax.yaxis.set_major_locator(loc)
        fmt = ticker.FuncFormatter(lambda v, _: f"{v:g}")
        cb.ax.xaxis.set_major_formatter(fmt) if orientation == "horizontal" else \
            cb.ax.yaxis.set_major_formatter(fmt)
        cb.ax.minorticks_off()
    cb.set_label(label)
    return cb


def show(names: Optional[Sequence[str]] = None, *, width: float = 8.0):
    """Figure with one colorbar per colormap (all maps by default)."""
    names = list(names or _all_names)
    fig, axs = plt.subplots(len(names), 1, figsize=(width, 0.95 * len(names) + 0.3),
                            layout="constrained")
    axs = np.atleast_1d(axs)
    for ax, n in zip(axs, names):
        colorbar(n, ax=ax)
    return fig


def cvd_strips(name, *, width: float = 8.0, units: Optional[str] = None):
    """Colormap as seen with normal vision and three colour-vision deficiencies."""
    from .tools import simulate_cvd

    cmap = get(name) if isinstance(name, str) else name
    if isinstance(cmap, AnchoredColormap):
        cn = cmap.continuous(units=units)
        base = cn.cmap
        extent = (cn.norm.vmin, cn.norm.vmax)
    else:
        base = cmap
        extent = (0, 1)
    rows = [("Normal vision", base),
            ("Deuteranopia", simulate_cvd(base, "deuteranomaly")),
            ("Protanopia", simulate_cvd(base, "protanomaly")),
            ("Tritanopia", simulate_cvd(base, "tritanomaly"))]
    fig, axs = plt.subplots(len(rows), 1, figsize=(width, 0.42 * len(rows) + 0.5),
                            layout="constrained", sharex=True)
    grad = np.linspace(0, 1, 512)[None, :]
    for ax, (label, cm_) in zip(axs, rows):
        if isinstance(cmap, AnchoredColormap) and cmap.scale == "log":
            ax.set_xscale("log")
            x = np.geomspace(*extent, 513)
        else:
            x = np.linspace(*extent, 513)
        ax.pcolormesh(x, [0, 1], grad, cmap=cm_, shading="flat", rasterized=True)
        ax.set_yticks([])
        ax.set_ylabel(label, rotation=0, ha="right", va="center", fontsize="small")
        ax.set_xlim(*extent)
        for s in ax.spines.values():
            s.set_visible(False)
    if isinstance(cmap, AnchoredColormap) and cmap.scale == "log":
        from matplotlib import ticker

        axs[-1].xaxis.set_major_locator(ticker.LogLocator(subs=(1.0, 2.0, 5.0)))
        axs[-1].xaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:g}"))
        axs[-1].minorticks_off()
    return fig


def lightness_plot(name, ax=None, *, units: Optional[str] = None):
    """Plot CAM02-UCS lightness J' along the colormap, dots in the map's colours."""
    from .tools import lightness

    cmap = get(name) if isinstance(name, str) else name
    if ax is None:
        fig, ax = plt.subplots(figsize=(8, 2.6), layout="constrained")
    if isinstance(cmap, AnchoredColormap):
        cn = cmap.continuous(units=units)
        base = cn.cmap
        lo, hi = cn.norm.vmin, cn.norm.vmax
        if cmap.scale == "log":
            x = np.geomspace(lo, hi, 400)
            ax.set_xscale("log")
        else:
            x = np.linspace(lo, hi, 400)
        f = cn.norm(x)
        cols = base(f)
        J = lightness(base, N=base.N)[np.clip((np.asarray(f) * base.N).astype(int), 0, base.N - 1)]
        u = _units.pretty(base.units)
        ax.set_xlabel(f"{cmap.title} [{u}]" if u else cmap.title)
    else:
        x = np.linspace(0, 1, 400)
        cols = cmap(x)
        J = lightness(cmap, N=400)
        ax.set_xlabel("position along colormap")
    ax.scatter(x, J, c=cols, s=12, linewidths=0)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Lightness J'")
    ax.grid(alpha=0.3)
    return ax
