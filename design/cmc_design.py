"""Design-time helpers for cmclimate colormaps.

This module is *not* shipped with the package. It is used by ``design/build.py``
to turn colour specifications (control points in CAM02-UCS or hex colours) into
the dense colour tables stored in ``src/cmclimate/data`` and to check them for
perceptual uniformity and colour-vision-deficiency (CVD) robustness.

Conventions
-----------
* "UCS" means CAM02-UCS (J', a', b'), the space used by viscm and cmocean.
* Colours are given either as hex strings or as ``("jch", J, C, h)`` tuples,
  where C is chroma sqrt(a'^2 + b'^2) and h the hue angle in degrees.
"""

from __future__ import annotations

import warnings

import numpy as np

with warnings.catch_warnings():
    warnings.simplefilter("ignore", SyntaxWarning)
    from colorspacious import cspace_convert

UCS = "CAM02-UCS"
CVD_TYPES = ("deuteranomaly", "protanomaly", "tritanomaly")


# --------------------------------------------------------------------------- #
# Conversions
# --------------------------------------------------------------------------- #
def hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)])


def rgb_to_hex(rgb):
    rgb = np.clip(np.asarray(rgb, float), 0, 1)
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in rgb)


def rgb_to_ucs(rgb):
    return cspace_convert(np.asarray(rgb, float), "sRGB1", UCS)


def ucs_to_rgb_raw(jab):
    return cspace_convert(np.asarray(jab, float), UCS, "sRGB1")


def jch_to_jab(J, C, h):
    hr = np.deg2rad(h)
    return np.array([J, C * np.cos(hr), C * np.sin(hr)])


def jab_to_jch(jab):
    jab = np.asarray(jab, float)
    J = jab[..., 0]
    C = np.hypot(jab[..., 1], jab[..., 2])
    h = np.rad2deg(np.arctan2(jab[..., 2], jab[..., 1])) % 360
    return np.stack([J, C, h], axis=-1)


def in_gamut(rgb, tol=1e-4):
    rgb = np.asarray(rgb)
    return np.all((rgb >= -tol) & (rgb <= 1 + tol), axis=-1)


def ucs_to_rgb(jab):
    """CAM02-UCS -> sRGB with gamut mapping (chroma reduction at constant J', h)."""
    jab = np.atleast_2d(np.asarray(jab, float)).copy()
    out = np.empty_like(jab)
    for i, (J, a, b) in enumerate(jab):
        rgb = ucs_to_rgb_raw([J, a, b])
        if in_gamut(rgb):
            out[i] = rgb
            continue
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            if in_gamut(ucs_to_rgb_raw([J, a * mid, b * mid])):
                lo = mid
            else:
                hi = mid
        out[i] = ucs_to_rgb_raw([J, a * lo, b * lo])
    return np.clip(out, 0, 1)


def to_jab(color):
    """Accept a hex string, an RGB triple or a ('jch', J, C, h)/('jab', J, a, b) tuple."""
    if isinstance(color, str):
        return rgb_to_ucs(hex_to_rgb(color))
    if isinstance(color, tuple) and isinstance(color[0], str):
        kind, *vals = color
        if kind == "jch":
            return jch_to_jab(*vals)
        if kind == "jab":
            return np.array(vals, float)
        raise ValueError(kind)
    return rgb_to_ucs(np.asarray(color, float))


def max_chroma(J, h):
    """Largest in-gamut chroma at lightness J' and hue h (degrees)."""
    lo, hi = 0.0, 80.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if in_gamut(ucs_to_rgb_raw(jch_to_jab(J, mid, h))):
            lo = mid
        else:
            hi = mid
    return lo


# --------------------------------------------------------------------------- #
# Ramps
# --------------------------------------------------------------------------- #
def ramp(colors, n=256, positions=None, uniform=True, smooth=False):
    """Interpolate through control colours in CAM02-UCS.

    Parameters
    ----------
    colors : list
        Control colours (see :func:`to_jab`).
    n : int
        Number of output samples.
    positions : list of float, optional
        Positions in [0, 1] of the control colours (default evenly spaced).
        Ignored when ``uniform`` is True.
    uniform : bool
        Resample so that consecutive samples are equally far apart in
        CAM02-UCS (perceptual uniformity along the path).
    smooth : bool
        Use a smooth (PCHIP) path through the control points instead of
        straight line segments.
    """
    P = np.array([to_jab(c) for c in colors])
    m = len(P)
    if positions is None:
        positions = np.linspace(0, 1, m)
    positions = np.asarray(positions, float)
    fine = np.linspace(0, 1, 4000)
    if smooth and m > 2:
        from scipy.interpolate import PchipInterpolator

        path = PchipInterpolator(positions, P, axis=0)(fine)
    else:
        path = np.stack([np.interp(fine, positions, P[:, k]) for k in range(3)], axis=-1)
    if uniform:
        # Arc-length parametrisation in UCS of the *gamut-mapped* colours.
        rgb_fine = ucs_to_rgb(path[::8])
        jab_fine = rgb_to_ucs(rgb_fine)
        seg = np.linalg.norm(np.diff(jab_fine, axis=0), axis=1)
        s = np.concatenate([[0], np.cumsum(seg)])
        s /= s[-1]
        t_fine = fine[::8]
        t_new = np.interp(np.linspace(0, 1, n), s, t_fine)
    else:
        t_new = np.linspace(0, 1, n)
    jab = np.stack([np.interp(t_new, fine, path[:, k]) for k in range(3)], axis=-1)
    return ucs_to_rgb(jab)


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #
def simulate(rgb, cvd_type, severity=100):
    space = {"name": "sRGB1+CVD", "cvd_type": cvd_type, "severity": severity}
    return np.clip(cspace_convert(np.asarray(rgb, float), space, "sRGB1"), 0, 1)


def views(rgb, severity=100):
    """Return dict of UCS coordinates for normal vision and the three CVD types."""
    out = {"normal": rgb_to_ucs(rgb)}
    for t in CVD_TYPES:
        out[t] = rgb_to_ucs(simulate(rgb, t, severity))
    return out


def far_confusion(values, rgb, min_sep, severity=100):
    """Smallest UCS distance between any two samples whose values differ by
    at least ``min_sep`` -- per vision type.

    Returns dict ``{view: (dE, v_i, v_j)}``.
    """
    values = np.asarray(values, float)
    res = {}
    dv = np.abs(values[:, None] - values[None, :])
    far = dv >= min_sep
    for name, jab in views(rgb, severity).items():
        d = np.linalg.norm(jab[:, None, :] - jab[None, :, :], axis=-1)
        d = np.where(far, d, np.inf)
        k = np.unravel_index(np.argmin(d), d.shape)
        res[name] = (float(d[k]), float(values[k[0]]), float(values[k[1]]))
    return res


def step_stats(rgb):
    """Perceptual step sizes between consecutive samples (normal vision)."""
    jab = rgb_to_ucs(rgb)
    d = np.linalg.norm(np.diff(jab, axis=0), axis=1)
    return d


def lightness(rgb):
    return rgb_to_ucs(rgb)[:, 0]
