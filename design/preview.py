"""Quick-look helpers used while iterating on designs (not part of the package)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import cmc_design as d


def anchored_samples(stops, lo, hi, n=601):
    """stops: list of (value, color) with possible duplicate values for breaks.

    Returns values and RGB. Interpolation is linear in CAM02-UCS between stops.
    """
    vals = np.array([s[0] for s in stops], float)
    jab = np.array([d.to_jab(s[1]) for s in stops])
    x = np.linspace(lo, hi, n)
    out = np.empty((n, 3))
    for i, v in enumerate(x):
        # right-continuous at breaks
        k = np.searchsorted(vals, v, side="right") - 1
        k = np.clip(k, 0, len(vals) - 2)
        v0, v1 = vals[k], vals[k + 1]
        t = 0.0 if v1 == v0 else (v - v0) / (v1 - v0)
        out[i] = (1 - t) * jab[k] + t * jab[k + 1]
    return x, d.ucs_to_rgb(out)


def strip(ax, rgb, extent, label):
    ax.imshow(rgb[None, :, :], aspect="auto", extent=(extent[0], extent[1], 0, 1))
    ax.set_yticks([])
    ax.set_ylabel(label, rotation=0, ha="right", va="center", fontsize=8)


def preview(x, rgb, fname, title="", ref=None, ticks=None):
    rows = [("normal", rgb)]
    for t in d.CVD_TYPES:
        rows.append((t[:4], d.simulate(rgb, t)))
    n = len(rows) + (1 if ref is not None else 0) + 1
    fig, axs = plt.subplots(n, 1, figsize=(11, 0.55 * n + 2.2),
                            gridspec_kw=dict(height_ratios=[1] * (n - 1) + [4]))
    i = 0
    if ref is not None:
        strip(axs[0], ref[1], (ref[0][0], ref[0][-1]), "ref")
        axs[0].set_xlim(x[0], x[-1])
        i = 1
    for name, r in rows:
        strip(axs[i], r, (x[0], x[-1]), name)
        i += 1
    ax = axs[-1]
    V = d.views(rgb)
    ax.plot(x, V["normal"][:, 0], "k-", label="J' normal")
    ax.plot(x, V["deuteranomaly"][:, 0], "r--", lw=0.8, label="J' deut")
    ax.plot(x, V["deuteranomaly"][:, 2], "b-", lw=0.8, label="b' deut")
    ax.plot(x, V["normal"][:, 1], "g:", lw=0.8, label="a' normal")
    ax.set_xlim(x[0], x[-1])
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=4)
    if ticks is not None:
        for a in axs:
            a.set_xticks(ticks)
    for a in axs[:-1]:
        a.set_xticklabels([])
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(fname, dpi=80)
    plt.close(fig)


def report(x, rgb, min_sep, label=""):
    fc = d.far_confusion(x, rgb, min_sep)
    steps = d.step_stats(rgb) / np.diff(x)
    s = ", ".join(f"{k[:4]}={v[0]:.1f}({v[1]:g}|{v[2]:g})" for k, v in fc.items())
    print(f"{label} far(>= {min_sep}): {s}")
    print(f"   dE/unit: min={steps.min():.2f} p5={np.percentile(steps,5):.2f} "
          f"median={np.median(steps):.2f} max={steps.max():.2f}")
    return fc
