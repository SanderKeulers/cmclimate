"""Build the colour tables shipped with cmclimate.

Usage::

    python design/build.py            # writes src/cmclimate/data/*.json
    python design/build.py --preview  # also writes design/_preview/*.png
    python design/build.py --check    # verify the committed tables (used in CI)

Every map in ``maps.MAPS`` is sampled densely (in CAM02-UCS), gamut-mapped to
sRGB, checked for colour-vision-deficiency robustness and written as JSON.
The package itself only needs numpy + matplotlib to read these tables.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cmc_design as d  # noqa: E402
from maps import MAPS  # noqa: E402

DATA = HERE.parent / "src" / "cmclimate" / "data"
SAMPLES_TOTAL = 1024  # approximate number of samples across an anchored domain


# --------------------------------------------------------------------------- #
# Anchored maps
# --------------------------------------------------------------------------- #
def _fwd(scale, v):
    v = np.asarray(v, float)
    return np.log10(v) if scale == "log" else v


def _inv(scale, t):
    t = np.asarray(t, float)
    return 10.0**t if scale == "log" else t


class StopEvaluator:
    """Piecewise-linear (in CAM02-UCS) evaluation of a stop list with breaks."""

    def __init__(self, stops, scale):
        self.t = _fwd(scale, [s[0] for s in stops])
        self.jab = np.array([d.to_jab(s[1]) for s in stops])
        self.scale = scale
        if np.any(np.diff(self.t) < 0):
            raise ValueError("stops must be sorted")
        breaks = []
        for i in range(len(self.t) - 1):
            if self.t[i] == self.t[i + 1]:
                breaks.append(float(self.t[i]))
        self.breaks_t = breaks

    def __call__(self, t, side="right"):
        t = np.atleast_1d(np.asarray(t, float))
        out = np.empty((t.size, 3))
        T = self.t
        n = len(T)
        for i, ti in enumerate(t):
            if side == "right":  # interval [k, k+1] with T[k] <= t < T[k+1]
                k = int(np.searchsorted(T, ti, side="right")) - 1
                k = min(max(k, 0), n - 2)
            else:  # interval [k, k+1] with T[k] < t <= T[k+1]
                k = int(np.searchsorted(T, ti, side="left")) - 1
                k = min(max(k, 0), n - 2)
            t0, t1 = T[k], T[k + 1]
            f = 0.0 if t1 == t0 else np.clip((ti - t0) / (t1 - t0), 0, 1)
            out[i] = (1 - f) * self.jab[k] + f * self.jab[k + 1]
        return out


def sample_segments(evaluate, lo_t, hi_t, breaks_t):
    """Return list of (lo_t, hi_t, jab_samples) segments."""
    edges = [lo_t] + [b for b in breaks_t if lo_t < b < hi_t] + [hi_t]
    segs = []
    for a, b in zip(edges[:-1], edges[1:]):
        n = int(np.clip(math.ceil((b - a) / (hi_t - lo_t) * SAMPLES_TOTAL) + 1, 17, 1025))
        tt = np.linspace(a, b, n)
        jab = np.vstack([
            evaluate(tt[:1], "right"),
            evaluate(tt[1:-1], "right") if n > 2 else np.empty((0, 3)),
            evaluate(tt[-1:], "left"),
        ])
        segs.append((a, b, jab))
    return segs


def build_anchored(name, spec):
    scale = spec.get("scale", "linear")
    if "derived_from" in spec:
        src = MAPS[spec["derived_from"]["name"]]
        a, b = spec["derived_from"]["a"], spec["derived_from"]["b"]
        ev_src = StopEvaluator(src["stops"], "linear")

        # dBZ = 10 log10(a) + 10 b log10(R)   (linear in log10 R)
        def to_dbz(logR):
            return 10 * np.log10(a) + 10 * b * np.asarray(logR)

        def from_dbz(dbz):
            return (np.asarray(dbz) - 10 * np.log10(a)) / (10 * b)

        def evaluate(t, side="right"):
            return ev_src(to_dbz(t), side)

        breaks_t = [float(from_dbz(x)) for x in ev_src.breaks_t]
        lo, hi = spec["domain"]
    else:
        ev = StopEvaluator(spec["stops"], scale)
        evaluate = ev.__call__
        breaks_t = ev.breaks_t
        lo, hi = spec.get("domain", (spec["stops"][0][0], spec["stops"][-1][0]))
    lo_t, hi_t = float(_fwd(scale, lo)), float(_fwd(scale, hi))
    segs = sample_segments(evaluate, lo_t, hi_t, breaks_t)

    out_segments, all_t, all_rgb = [], [], []
    for a, b, jab in segs:
        rgb = d.ucs_to_rgb(jab)
        out_segments.append({
            "range": [float(_inv(scale, a)), float(_inv(scale, b))],
            "colors": [d.rgb_to_hex(c) for c in rgb],
        })
        all_t.append(np.linspace(a, b, len(rgb)))
        all_rgb.append(rgb)
    breaks = [float(_inv(scale, x)) for x in breaks_t if lo_t < x < hi_t]
    return out_segments, breaks, (lo, hi), np.concatenate(all_t), np.vstack(all_rgb)


# --------------------------------------------------------------------------- #
# Generic maps
# --------------------------------------------------------------------------- #
def build_generic(name, spec):
    stops = spec["stops"]
    pos = np.array([s[0] for s in stops])
    cols = [s[1] for s in stops]
    if spec["kind"] == "diverging":
        left = [i for i, p in enumerate(pos) if p <= 0.5]
        right = [i for i, p in enumerate(pos) if p >= 0.5]
        rl = d.ramp([cols[i] for i in left], n=128,
                    positions=pos[left] / 0.5, uniform=True, smooth=True)
        rr = d.ramp([cols[i] for i in right], n=128,
                    positions=(pos[right] - 0.5) / 0.5, uniform=True, smooth=True)
        rgb = np.vstack([rl, rr])
    else:
        rgb = d.ramp(cols, n=256, positions=pos, uniform=True, smooth=True)
    seg = [{"range": [0.0, 1.0], "colors": [d.rgb_to_hex(c) for c in rgb]}]
    return seg, [], (0.0, 1.0), np.linspace(0, 1, len(rgb)), rgb


# --------------------------------------------------------------------------- #
def cvd_metrics(t, rgb, min_sep):
    fc = d.far_confusion(t, rgb, min_sep)
    return {k: round(v[0], 2) for k, v in fc.items()}, fc


def build(preview=False, outdir=None):
    outdir = Path(outdir) if outdir is not None else DATA
    outdir.mkdir(parents=True, exist_ok=True)
    index = []
    results = {}
    for name, spec in MAPS.items():
        kind = spec["kind"]
        if kind == "anchored":
            segs, breaks, dom, t, rgb = build_anchored(name, spec)
        else:
            segs, breaks, dom, t, rgb = build_generic(name, spec)
        # evaluate CVD robustness on ~400 samples (in transformed units),
        # over the recommended display range for anchored maps
        tq, rq = t, rgb
        if kind == "anchored":
            lo_d, hi_d = (_fwd(spec.get("scale", "linear"), x) for x in spec["display"])
            m = (t >= lo_d - 1e-9) & (t <= hi_d + 1e-9)
            tq, rq = t[m], rgb[m]
        sel = np.unique(np.linspace(0, len(tq) - 1, 400).astype(int))
        min_sep = spec["min_sep"]
        metrics, raw = cvd_metrics(tq[sel], rq[sel], min_sep)
        jl = d.lightness(rgb)
        out = {
            "name": name,
            "kind": kind,
            "category": spec["category"],
            "title": spec["title"],
            "description": spec["description"],
            "notes": spec.get("notes", ""),
            "domain": [float(dom[0]), float(dom[1])],
            "segments": segs,
        }
        if kind == "anchored":
            out.update({
                "quantity": spec["quantity"],
                "units": spec["units"],
                "scale": spec.get("scale", "linear"),
                "breaks": breaks,
                "levels": [float(x) for x in spec["levels"]],
                "display": [float(x) for x in spec["display"]],
                "snap_breaks": bool(spec.get("snap_breaks", True)),
            })
        out["quality"] = {
            "min_sep": min_sep,
            "min_sep_units": ("decades" if spec.get("scale") == "log" else
                              (spec.get("units") if kind == "anchored" else "fraction")),
            "min_delta_e": metrics,
            "lightness_range": [round(float(jl.min()), 1), round(float(jl.max()), 1)],
            "evaluated_on": "display range" if kind == "anchored" else "full map",
        }
        (outdir / f"{name}.json").write_text(json.dumps(out, indent=1))
        index.append(name)
        results[name] = (t, rgb, raw, spec)
        m = ", ".join(f"{k[:4]}={v:5.1f}" for k, v in metrics.items())
        print(f"{name:20s} {kind:9s} segs={len(segs):2d}  far(>={min_sep:g}): {m}")
    (outdir / "index.json").write_text(json.dumps(index, indent=1))
    if preview:
        make_preview(results)
    return results


def make_preview(results):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    outdir = HERE / "_preview"
    outdir.mkdir(exist_ok=True)
    n = len(results)
    fig, axs = plt.subplots(n, 4, figsize=(14, 0.62 * n + 0.6))
    for i, (name, (_t, rgb, _raw, _spec)) in enumerate(results.items()):
        views = [rgb] + [d.simulate(rgb, k) for k in d.CVD_TYPES]
        for j, v in enumerate(views):
            ax = axs[i, j]
            ax.imshow(v[None], aspect="auto")
            ax.set_xticks([])
            ax.set_yticks([])
            if j == 0:
                ax.set_ylabel(name, rotation=0, ha="right", va="center", fontsize=8)
            if i == 0:
                ax.set_title(["normal", "deutan", "protan", "tritan"][j], fontsize=9)
    fig.tight_layout()
    fig.savefig(outdir / "all.png", dpi=70)
    plt.close(fig)


def check(tol=1):
    """Rebuild into a temporary directory and compare with the committed tables.

    Colours may differ by ``tol`` (of 255) per channel to allow for
    floating-point differences between platforms.
    """
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        build(outdir=tmp)
        tmp = Path(tmp)
        problems = []
        if json.loads((tmp / "index.json").read_text()) != json.loads(
                (DATA / "index.json").read_text()):
            problems.append("index.json differs")
        for name in MAPS:
            new = json.loads((tmp / f"{name}.json").read_text())
            try:
                old = json.loads((DATA / f"{name}.json").read_text())
            except FileNotFoundError:
                problems.append(f"{name}: missing")
                continue
            for key in set(new) | set(old):
                if key in ("segments", "quality"):
                    continue
                if new.get(key) != old.get(key):
                    problems.append(f"{name}: '{key}' differs")
            if len(new["segments"]) != len(old["segments"]):
                problems.append(f"{name}: number of segments differs")
                continue
            for sn, so in zip(new["segments"], old["segments"]):
                if not np.allclose(sn["range"], so["range"]) or len(sn["colors"]) != len(so["colors"]):
                    problems.append(f"{name}: segment layout differs")
                    break
                a = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in sn["colors"]])
                b = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in so["colors"]])
                if np.abs(a - b).max() > tol:
                    problems.append(f"{name}: colours differ by up to {np.abs(a - b).max()}/255")
                    break
    if problems:
        print("Colour tables are out of date -- run `python design/build.py`:")
        for p in problems:
            print("  -", p)
        return 1
    print("Colour tables are up to date.")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if args.check:
        sys.exit(check())
    build(preview=args.preview)
