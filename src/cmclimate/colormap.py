"""Colormap and normalisation classes.

Two kinds of colormaps live in cmclimate:

:class:`ClimateColormap`
    An ordinary (generic) matplotlib :class:`~matplotlib.colors.ListedColormap`
    with some metadata -- use it like any cmocean or viridis map.

:class:`AnchoredColormap`
    A colormap whose colours are tied to *physical values*: 0 degC is always
    the blue|green break of ``temperature``, 35 dBZ always the green|yellow
    break of ``reflectivity``.  Use :meth:`AnchoredColormap.continuous` or
    :meth:`AnchoredColormap.discrete` to get a ``(cmap, norm)`` pair for any
    plotting range and unit.
"""

from __future__ import annotations

import warnings
from typing import NamedTuple, Optional, Sequence

import numpy as np
from matplotlib import colors as mcolors
from matplotlib import ticker as mticker

from . import units as _units

__all__ = ["ClimateColormap", "AnchoredColormap", "AnchoredNorm", "ColormapNorm"]

_TRANSPARENT = (0.0, 0.0, 0.0, 0.0)


# --------------------------------------------------------------------------- #
# Return type
# --------------------------------------------------------------------------- #
class ColormapNorm(NamedTuple):
    """A ``(cmap, norm)`` pair.

    Unpack it (``cmap, norm = ...``) or splat it into a plotting call with
    :attr:`kwargs`::

        cn = cmc.cm.temperature.discrete(step=2, vmin=-10, vmax=30)
        ax.pcolormesh(x, y, t, **cn.kwargs)
        fig.colorbar(mappable)
    """

    cmap: mcolors.Colormap
    norm: mcolors.Normalize

    @property
    def kwargs(self) -> dict:
        """``{"cmap": cmap, "norm": norm}`` -- for ``**`` unpacking."""
        return {"cmap": self.cmap, "norm": self.norm}

    @property
    def levels(self) -> Optional[np.ndarray]:
        """Level boundaries for discrete maps (``None`` for continuous ones)."""
        b = getattr(self.norm, "boundaries", None)
        return None if b is None else np.asarray(b)

    def colorizer(self):
        """Return a :class:`matplotlib.colorizer.Colorizer` (matplotlib >= 3.10)."""
        from matplotlib.colorizer import Colorizer

        return Colorizer(self.cmap, self.norm)


# --------------------------------------------------------------------------- #
# Norm
# --------------------------------------------------------------------------- #
class AnchoredNorm(mcolors.Normalize):
    """Piecewise-linear normalisation that puts colour breaks on exact values.

    It behaves like :class:`~matplotlib.colors.Normalize` (or
    :class:`~matplotlib.colors.LogNorm` for ``scale="log"``), except that each
    value in ``breaks`` is mapped *exactly* onto an edge of one of the ``N``
    colormap bins.  The distortion this introduces elsewhere is at most half a
    bin (0.05 % of the range for ``N=1024``) -- invisible -- but it guarantees
    that e.g. -0.01 degC is drawn blue and +0.00 degC green, whatever ``vmin``
    and ``vmax`` are.

    Parameters
    ----------
    vmin, vmax : float
        Data range mapped onto the colormap.
    breaks : sequence of float
        Values that must fall exactly on a bin edge.
    scale : {"linear", "log"}
        Spacing of the colours. With ``"log"`` non-positive values are masked.
    N : int
        Number of colours of the colormap this norm is used with.
    clip : bool
        As for :class:`~matplotlib.colors.Normalize`.
    """

    def __init__(self, vmin=None, vmax=None, breaks: Sequence[float] = (), *,
                 scale: str = "linear", N: int = 1024, clip: bool = False):
        super().__init__(vmin=vmin, vmax=vmax, clip=clip)
        if scale not in ("linear", "log"):
            raise ValueError("scale must be 'linear' or 'log'")
        self._breaks = tuple(sorted(float(b) for b in breaks))
        self._log = scale == "log"
        self._N = int(N)
        # Tells Colorbar which axis scale to use.
        self._scale = scale

    @property
    def breaks(self) -> tuple:
        return self._breaks

    @property
    def scale(self) -> str:
        return "log" if self._log else "linear"

    # -- transforms -------------------------------------------------------- #
    def _t(self, v):
        v = np.asarray(v, dtype=float)
        if self._log:
            with np.errstate(divide="ignore", invalid="ignore"):
                return np.where(v > 0, np.log10(np.where(v > 0, v, 1.0)), np.nan)
        return v

    def _tinv(self, t):
        t = np.asarray(t, dtype=float)
        return 10.0 ** t if self._log else t

    def _knots(self):
        t0 = float(self._t(self.vmin))
        t1 = float(self._t(self.vmax))
        xs, fs = [t0], [0.0]
        span = t1 - t0
        N = self._N
        k_prev = 0
        for b in self._breaks:
            tb = float(self._t(b))
            if not (t0 < tb < t1):
                continue
            k = int(round((tb - t0) / span * N))
            k = min(max(k, k_prev + 1), N - 1)
            if k <= k_prev:  # more breaks than bins -- give up on this one
                continue
            k_prev = k
            xs.append(tb)
            # A hair above the bin edge, so that ``int(f * N) == k`` survives
            # floating-point rounding (error ~1e-6 of a bin, i.e. nothing).
            fs.append((k + 1e-6) / N)
        xs.append(t1)
        fs.append(1.0)
        return np.asarray(xs), np.asarray(fs)

    @staticmethod
    def _pw(x, xp, fp):
        """Piecewise-linear interpolation with linear extrapolation."""
        y = np.interp(x, xp, fp)
        lo = x < xp[0]
        hi = x > xp[-1]
        if np.any(lo):
            y[lo] = fp[0] + (x[lo] - xp[0]) * (fp[1] - fp[0]) / (xp[1] - xp[0])
        if np.any(hi):
            y[hi] = fp[-1] + (x[hi] - xp[-1]) * (fp[-1] - fp[-2]) / (xp[-1] - xp[-2])
        return y

    # -- Normalize API ----------------------------------------------------- #
    def __call__(self, value, clip=None):
        if clip is None:
            clip = self.clip
        result, is_scalar = self.process_value(value)
        if self._log:
            result = np.ma.masked_less_equal(result, 0, copy=False)
        self.autoscale_None(result)
        vmin, vmax = self.vmin, self.vmax
        if vmin is None or vmax is None:
            raise ValueError("vmin and vmax must be set")
        if vmin > vmax:
            raise ValueError("vmin must be less than or equal to vmax")
        if self._log and vmin <= 0:
            raise ValueError("vmin must be positive for a log-scaled AnchoredNorm")
        mask = np.ma.getmaskarray(result)
        data = np.array(np.ma.getdata(result), dtype=float)
        if vmin == vmax:
            out = np.zeros_like(data)
        else:
            if clip:
                data = np.clip(data, vmin, vmax)
            xs, fs = self._knots()
            flat = data.ravel()
            out = self._pw(self._t(flat), xs, fs).reshape(data.shape)
        out = np.ma.array(out, mask=mask | ~np.isfinite(out))
        if is_scalar:
            return out[0]
        return out

    def inverse(self, value):
        if not self.scaled():
            raise ValueError("Not invertible until both vmin and vmax are set")
        is_scalar = np.isscalar(value)
        f = np.ma.asarray(value)
        mask = np.ma.getmaskarray(f)
        data = np.atleast_1d(np.array(np.ma.getdata(f), dtype=float))
        xs, fs = self._knots()
        t = self._pw(data.ravel(), fs, xs).reshape(data.shape)
        v = self._tinv(t)
        if is_scalar:
            return float(v.ravel()[0])
        return np.ma.array(v, mask=np.broadcast_to(mask, v.shape)) if mask.any() else v

    def autoscale(self, A):
        if self._log:
            A = np.ma.masked_less_equal(A, 0, copy=False)
        super().autoscale(A)

    def autoscale_None(self, A):
        if self._log:
            A = np.ma.masked_less_equal(A, 0, copy=False)
        super().autoscale_None(A)


# --------------------------------------------------------------------------- #
# Generic colormap
# --------------------------------------------------------------------------- #
class ClimateColormap(mcolors.ListedColormap):
    """A :class:`~matplotlib.colors.ListedColormap` with cmclimate metadata.

    Behaves exactly like any matplotlib colormap.  The extra methods
    :meth:`continuous` and :meth:`discrete` return ready-to-use
    ``(cmap, norm)`` pairs (symmetric around ``center`` for diverging maps).
    """

    kind = "sequential"

    def __init__(self, colors, name: str, *, kind: str = "sequential",
                 meta: Optional[dict] = None):
        super().__init__(colors, name=name)
        self.kind = kind
        self.meta = dict(meta or {})

    # metadata helpers
    @property
    def title(self) -> str:
        return self.meta.get("title", self.name)

    @property
    def description(self) -> str:
        return self.meta.get("description", "")

    @property
    def category(self) -> str:
        return self.meta.get("category", "")

    def _norm_for(self, vmin, vmax, center):
        if self.kind == "diverging":
            if center is None:
                center = 0.0
            half = max(abs(center - vmin), abs(vmax - center))
            return mcolors.Normalize(center - half, center + half)
        return mcolors.Normalize(vmin, vmax)

    def continuous(self, vmin: float, vmax: float, *,
                   center: Optional[float] = None) -> ColormapNorm:
        """Colormap + norm for ``[vmin, vmax]``.

        For diverging maps the norm is made symmetric around ``center``
        (default 0) so that the neutral colour sits exactly at ``center`` and
        equal deviations get equally strong colours.
        """
        return ColormapNorm(self, self._norm_for(vmin, vmax, center))

    def discrete(self, levels: Sequence[float], *, center: Optional[float] = None,
                 extend: str = "both") -> ColormapNorm:
        """Stepped colormap with one colour per interval between ``levels``.

        Colours are taken at the interval mid-points (symmetric around
        ``center`` for diverging maps).
        """
        levels = _clean_levels(levels)
        norm = self._norm_for(levels[0], levels[-1], center)
        mids = 0.5 * (levels[1:] + levels[:-1])
        cols = self(np.clip(norm(mids), 0, 1))
        under = self(np.clip(norm(levels[0] - 0.5 * (levels[1] - levels[0])), 0, 1))
        over = self(np.clip(norm(levels[-1] + 0.5 * (levels[-1] - levels[-2])), 0, 1))
        return _from_levels(levels, cols, under, over, extend,
                            name=f"{self.name}_discrete", bad=self.get_bad())


# --------------------------------------------------------------------------- #
# Anchored colormap
# --------------------------------------------------------------------------- #
class AnchoredColormap(ClimateColormap):
    """A colormap whose colours are tied to physical values.

    The object *is* a matplotlib colormap spanning ``[vmin, vmax]`` in
    ``units`` (by default the full range on which the palette is defined),
    so ``cmap=cmc.cm.temperature`` works anywhere a colormap is accepted --
    but then you must also pass the matching norm, ``norm=cmap.norm()``, or
    the colours will float with your data range.  Usually you want one of:

    * :meth:`continuous` -- smooth colours for any ``vmin``/``vmax``/units;
    * :meth:`discrete` -- stepped colours on chosen levels (like most
      weather-service maps).

    Both return a :class:`ColormapNorm` with the colours anchored to the
    same physical values.
    """

    kind = "anchored"

    def __init__(self, name: str, segments, *, units: str, quantity: str,
                 scale: str = "linear", vmin: Optional[float] = None,
                 vmax: Optional[float] = None, levels: Optional[Sequence[float]] = None,
                 display: Optional[Sequence[float]] = None, snap_breaks: bool = True,
                 N: Optional[int] = None, meta: Optional[dict] = None,
                 native_units: Optional[str] = None):
        self._segments = [(float(lo), float(hi), np.asarray(rgb, dtype=float))
                          for lo, hi, rgb in segments]
        if any(s[0] >= s[1] for s in self._segments):
            raise ValueError("segment ranges must be increasing")
        self._units = _units.canonical(units)
        self._native_units = native_units or self._units
        self._quantity = quantity
        self._scale = scale
        self._snap_breaks = bool(snap_breaks)
        lo_dom, hi_dom = self._segments[0][0], self._segments[-1][1]
        self._domain = (lo_dom, hi_dom)
        self._vmin = float(lo_dom if vmin is None else vmin)
        self._vmax = float(hi_dom if vmax is None else vmax)
        if not self._vmin < self._vmax:
            raise ValueError("vmin must be smaller than vmax")
        if scale == "log" and self._vmin <= 0:
            raise ValueError("vmin must be positive for log-scaled maps")
        self._levels = None if levels is None else np.asarray(levels, dtype=float)
        self._display = tuple(display) if display is not None else self._domain
        breaks = [s[0] for s in self._segments[1:]]
        self._all_breaks = tuple(breaks)
        t0, t1 = self._t(self._vmin), self._t(self._vmax)
        if N is None:
            N = _choose_N(t0, t1, [self._t(b) for b in breaks if self._vmin < b < self._vmax])
        self._lut_N = int(N)
        norm = self.norm()
        f = (np.arange(self._lut_N) + 0.5) / self._lut_N
        colors = self._eval(norm.inverse(f))
        super().__init__(colors, name, kind="anchored", meta=meta)
        _set_extremes(self, bad=_TRANSPARENT,
                      under=self._eval(norm.inverse(-0.5 / self._lut_N)),
                      over=self._eval(norm.inverse(1 + 0.5 / self._lut_N)))

    # -- properties -------------------------------------------------------- #
    @property
    def units(self) -> str:
        """Units of the values this colormap is anchored to."""
        return self._units

    @property
    def quantity(self) -> str:
        """Quantity family (``temperature``, ``speed``, ...); see :mod:`cmclimate.units`."""
        return self._quantity

    @property
    def scale(self) -> str:
        """``"linear"`` or ``"log"`` spacing of the colours."""
        return self._scale

    @property
    def vmin(self) -> float:
        """Lower end of the range covered by this colormap object."""
        return self._vmin

    @property
    def vmax(self) -> float:
        """Upper end of the range covered by this colormap object."""
        return self._vmax

    @property
    def domain(self) -> tuple:
        """Full range on which the palette is defined (in :attr:`units`)."""
        return self._domain

    @property
    def breaks(self) -> tuple:
        """Values (in :attr:`units`) where the palette has hard colour breaks."""
        return tuple(b for b in self._all_breaks)

    @property
    def display(self) -> tuple:
        """Suggested default plotting range (in :attr:`units`)."""
        return self._display

    @property
    def levels(self) -> Optional[np.ndarray]:
        """Default levels used by :meth:`discrete` (in :attr:`units`)."""
        return None if self._levels is None else self._levels.copy()

    # -- evaluation -------------------------------------------------------- #
    def _t(self, v):
        v = np.asarray(v, dtype=float)
        if self._scale == "log":
            with np.errstate(divide="ignore", invalid="ignore"):
                return np.log10(v)
        return v

    def _eval(self, v):
        """RGBA for values ``v`` (in :attr:`units`); clamps outside the domain."""
        v = np.asarray(v, dtype=float)
        shape = v.shape
        v = v.ravel()
        out = np.zeros((v.size, 4))
        t = self._t(v)
        t0s = np.array([self._t(s[0]) for s in self._segments])
        t1_last = float(self._t(self._segments[-1][1]))
        finite = np.isfinite(t)
        tc = np.clip(np.where(finite, t, t0s[0]), t0s[0], t1_last)
        idx = np.clip(np.searchsorted(t0s, tc, side="right") - 1, 0, len(t0s) - 1)
        # values <= 0 on a log map: clamp to the lowest colour
        if self._scale == "log":
            tc = np.where(np.isneginf(t), t0s[0], tc)
            idx = np.where(np.isneginf(t), 0, idx)
            finite = finite | np.isneginf(t)
        for k, (lo, hi, rgb) in enumerate(self._segments):
            m = idx == k
            if not np.any(m):
                continue
            a, b = self._t(lo), self._t(hi)
            u = np.clip((tc[m] - a) / (b - a), 0, 1) * (len(rgb) - 1)
            i0 = np.floor(u).astype(int)
            i1 = np.minimum(i0 + 1, len(rgb) - 1)
            w = (u - i0)[:, None]
            out[m, :3] = rgb[i0] * (1 - w) + rgb[i1] * w
            out[m, 3] = 1.0
        out[~finite] = _TRANSPARENT
        return out.reshape(shape + (4,))

    def colors_at(self, values, units: Optional[str] = None) -> np.ndarray:
        """Exact RGBA colours for ``values`` (bypassing the lookup table).

        Values outside :attr:`domain` get the end colours.
        """
        if units is not None:
            values = _units.convert(values, units, self._units, self._quantity)
        return self._eval(values)

    # -- norms & derived maps ---------------------------------------------- #
    def norm(self, clip: bool = False) -> AnchoredNorm:
        """The norm that matches this colormap object (``vmin``..``vmax``)."""
        brk = [b for b in self._all_breaks if self._vmin < b < self._vmax]
        return AnchoredNorm(self._vmin, self._vmax, brk, scale=self._scale,
                            N=getattr(self, "_lut_N", 1024), clip=clip)

    def to_units(self, units: str) -> "AnchoredColormap":
        """The same palette expressed in other units (e.g. ``"K"`` or ``"degF"``)."""
        target = _units.canonical(units)
        if target == self._units:
            return self
        scale, offset = _units.linear_coeffs(self._units, target, self._quantity)
        if self._scale == "log" and offset != 0:
            raise ValueError("offset conversions are not possible on log-scaled maps")

        def cv(x):
            return float(x) * scale + offset

        segs = [(cv(lo), cv(hi), rgb) for lo, hi, rgb in self._segments]
        disp = tuple(cv(x) for x in self._display)
        levels = _nice_levels(disp[0], disp[1], self._scale,
                              n=len(self._levels) if self._levels is not None else 20)
        return AnchoredColormap(
            self.name, segs, units=target, quantity=self._quantity, scale=self._scale,
            vmin=cv(self._vmin), vmax=cv(self._vmax), levels=levels, display=disp,
            snap_breaks=self._snap_breaks, N=self._lut_N, meta=self.meta,
            native_units=self._native_units)

    def continuous(self, vmin: Optional[float] = None, vmax: Optional[float] = None,
                   units: Optional[str] = None, *, N: Optional[int] = None,
                   center=None) -> ColormapNorm:
        """Smooth colormap + norm for any range, with colours anchored.

        Parameters
        ----------
        vmin, vmax : float, optional
            Plotting range in ``units``. Defaults to :attr:`display`.
        units : str, optional
            Units of your data (default: the map's own units). Any unit of
            the same quantity works, e.g. ``"K"`` or ``"degF"`` for
            temperature, ``"kt"`` for wind.
        N : int, optional
            Number of colours in the lookup table (default ~1024-2048).

        Returns
        -------
        ColormapNorm
            ``(cmap, norm)``; values beyond ``vmin``/``vmax`` get the
            anchored colour just outside the range as under/over colour.
        """
        if center is not None:
            raise TypeError("anchored colormaps have fixed colours; 'center' is not supported")
        cm = self.to_units(units) if units is not None else self
        lo = cm.display[0] if vmin is None else float(vmin)
        hi = cm.display[1] if vmax is None else float(vmax)
        sub = AnchoredColormap(
            cm.name, cm._segments, units=cm.units, quantity=cm.quantity,
            scale=cm.scale, vmin=lo, vmax=hi, levels=cm._levels, display=(lo, hi),
            snap_breaks=cm._snap_breaks, N=N, meta=cm.meta,
            native_units=cm._native_units)
        return ColormapNorm(sub, sub.norm())

    def discrete(self, levels: Optional[Sequence[float]] = None, *,
                 step: Optional[float] = None, vmin: Optional[float] = None,
                 vmax: Optional[float] = None, units: Optional[str] = None,
                 extend: str = "both", snap_breaks: Optional[bool] = None,
                 center=None) -> ColormapNorm:
        """Stepped colormap + :class:`~matplotlib.colors.BoundaryNorm`.

        Parameters
        ----------
        levels : sequence of float, optional
            Explicit level boundaries (in ``units``).
        step, vmin, vmax : float, optional
            Alternatively, regularly spaced levels from ``vmin`` to ``vmax``.
            Missing values default to :attr:`display` (linear maps only).
        units : str, optional
            Units of your data (default: the map's own units).
        extend : {"both", "min", "max", "neither"}
            Add under/over colours (as for ``colorbar(extend=...)``).
        snap_breaks : bool, optional
            Insert the palette's hard breaks (e.g. 0 degC) into the levels if
            missing, so that no interval straddles a break. Default: per map
            (True for most maps).

        If neither ``levels`` nor ``step``/``vmin``/``vmax`` are given, the
        map's recommended levels are used.

        Each interval is coloured with the anchored colour at its mid-point
        (geometric mid-point for log-scaled maps).
        """
        if center is not None:
            raise TypeError("anchored colormaps have fixed colours; 'center' is not supported")
        cm = self.to_units(units) if units is not None else self
        if levels is None:
            if step is None and vmin is None and vmax is None:
                levels = cm._levels
            else:
                lo = cm.display[0] if vmin is None else float(vmin)
                hi = cm.display[1] if vmax is None else float(vmax)
                if step is None:
                    levels = _nice_levels(lo, hi, cm.scale)
                else:
                    if cm.scale == "log":
                        raise ValueError("use explicit 'levels' for log-scaled maps")
                    n = int(np.floor((hi - lo) / step + 1e-9))
                    levels = lo + step * np.arange(n + 1)
                    if levels[-1] < hi - 1e-9 * step:
                        levels = np.append(levels, levels[-1] + step)
        levels = _clean_levels(levels)
        if snap_breaks is None:
            snap_breaks = cm._snap_breaks
        if snap_breaks:
            span = levels[-1] - levels[0]
            extra = [b for b in cm.breaks if levels[0] < b < levels[-1]
                     and np.min(np.abs(levels - b)) > 1e-9 * span]
            if extra:
                levels = np.unique(np.concatenate([levels, extra]))
        if cm.scale == "log":
            if levels[0] <= 0:
                raise ValueError("levels must be positive for log-scaled maps")
            mids = np.sqrt(levels[1:] * levels[:-1])
            under_v = levels[0] / np.sqrt(levels[1] / levels[0])
            over_v = levels[-1] * np.sqrt(levels[-1] / levels[-2])
        else:
            mids = 0.5 * (levels[1:] + levels[:-1])
            under_v = levels[0] - 0.5 * (levels[1] - levels[0])
            over_v = levels[-1] + 0.5 * (levels[-1] - levels[-2])
        # the under colour is the anchored colour *just below* the first level
        under_v = min(under_v, np.nextafter(levels[0], -np.inf))
        cols = cm._eval(mids)
        under = cm._eval([under_v])[0]
        over = cm._eval([over_v])[0]
        return _from_levels(levels, cols, under, over, extend,
                            name=f"{cm.name}_discrete", bad=_TRANSPARENT)

    def describe(self) -> str:
        """Human-readable summary of the palette."""
        brk = ", ".join(f"{b:g}" for b in self.breaks) or "none"
        return (f"{self.name}: {self.title}\n"
                f"  units   : {self.units} ({self.quantity}, {self.scale} scale)\n"
                f"  domain  : {self.domain[0]:g} .. {self.domain[1]:g}\n"
                f"  breaks  : {brk}\n"
                f"  {self.description}")

    def __repr__(self):
        return (f"<AnchoredColormap {self.name!r} {self.vmin:g}..{self.vmax:g} "
                f"{self.units}, {self.N} colours>")


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _choose_N(t0, t1, breaks_t, lo=1024, hi=2048):
    """Pick a LUT size that puts every break on a bin edge, if possible."""
    if not breaks_t:
        return lo
    fr = (np.asarray(breaks_t, float) - t0) / (t1 - t0)
    Ns = np.arange(lo, hi + 1)
    err = np.max(np.abs(fr[None, :] * Ns[:, None] - np.round(fr[None, :] * Ns[:, None])), axis=1)
    i = int(np.argmax(err < 1e-6)) if np.any(err < 1e-6) else int(np.argmin(err))
    return int(Ns[i])


def _clean_levels(levels) -> np.ndarray:
    levels = np.unique(np.asarray(levels, dtype=float))
    levels = levels[np.isfinite(levels)]
    if levels.size < 2:
        raise ValueError("need at least two distinct levels")
    return levels


def _nice_levels(lo, hi, scale="linear", n=20):
    if scale == "log":
        lo_e, hi_e = int(np.floor(np.log10(lo))), int(np.ceil(np.log10(hi)))
        cand = np.array([m * 10.0 ** e for e in range(lo_e, hi_e + 1) for m in (1, 2, 5)])
        return cand[(cand >= lo * (1 - 1e-9)) & (cand <= hi * (1 + 1e-9))]
    loc = mticker.MaxNLocator(nbins=max(n - 1, 2), steps=[1, 2, 2.5, 5, 10])
    lv = loc.tick_values(lo, hi)
    return lv[(lv >= lo - 1e-9 * (hi - lo)) & (lv <= hi + 1e-9 * (hi - lo))]


def _from_levels(levels, cols, under, over, extend, name, bad):
    if extend not in ("both", "min", "max", "neither"):
        raise ValueError("extend must be 'both', 'min', 'max' or 'neither'")
    cols = [tuple(c) for c in np.asarray(cols)]
    if extend in ("both", "min"):
        cols = [tuple(under)] + cols
    if extend in ("both", "max"):
        cols = cols + [tuple(over)]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        cmap, norm = mcolors.from_levels_and_colors(np.asarray(levels), cols, extend=extend)
    cmap.name = name
    _set_extremes(cmap, bad=bad,
                  under=tuple(under) if extend in ("neither", "max") else None,
                  over=tuple(over) if extend in ("neither", "min") else None)
    return ColormapNorm(cmap, norm)


def _set_extremes(cmap, under=None, over=None, bad=None):
    """Set under/over/bad colours *in place* on a freshly created colormap.

    ``Colormap.set_under`` & co. are pending deprecation in matplotlib 3.11;
    this helper works with old and new versions without warnings.
    """
    vals = {"under": under, "over": over, "bad": bad}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", PendingDeprecationWarning)
        warnings.simplefilter("ignore", DeprecationWarning)
        for key, col in vals.items():
            if col is None:
                continue
            setter = getattr(cmap, f"set_{key}", None)
            if setter is not None:
                setter(tuple(np.asarray(col, dtype=float)))
            else:  # pragma: no cover - future matplotlib without setters
                setattr(cmap, f"_rgba_{key}", mcolors.to_rgba(tuple(col)))
                if getattr(cmap, "_isinit", False):
                    cmap._set_extremes()
