"""Generate the colormap gallery pages and figures for the documentation.

Runs automatically from ``conf.py`` (Sphinx ``builder-inited``) and can also be
run by hand::

    python docs/_ext/cmc_docgen.py          # writes docs/gallery
    python docs/_ext/cmc_docgen.py --readme # also refreshes docs/_static/readme_*.png
"""

from __future__ import annotations

import sys
import textwrap
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import colors as mcolors  # noqa: E402

DOCS = Path(__file__).resolve().parents[1]
OUT = DOCS / "gallery"
IMG = OUT / "img"
DPI = 110

warnings.filterwarnings("ignore", category=SyntaxWarning)

import cmclimate as cmc  # noqa: E402
from cmclimate import plots, units  # noqa: E402
from cmclimate.colormap import AnchoredColormap  # noqa: E402

# Classic NWS reflectivity table (5 dBZ steps, public domain), for comparison.
NWSREF = ["#04e9e7", "#019ff4", "#0300f4", "#02fd02", "#01c501", "#008e00", "#fdf802",
          "#e5bc00", "#fd9500", "#fd0000", "#d40000", "#bc0000", "#f800fd", "#9854c6",
          "#fdfdfd"]


# --------------------------------------------------------------------------- #
# synthetic fields
# --------------------------------------------------------------------------- #
def smooth_field(seed=0, shape=(220, 330)):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:1:shape[0] * 1j, 0:1.5:shape[1] * 1j]
    f = 0.9 * y + 0.12 * np.sin(5 * x + 1.3) * np.cos(4 * y)
    for _ in range(7):
        cx, cy = rng.uniform(0, 1.5), rng.uniform(0, 1)
        s = rng.uniform(0.004, 0.03)
        f += rng.uniform(-0.25, 0.3) * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / s)
    f = (f - f.min()) / (f.max() - f.min())
    return x, y, f


def _noise(x, y, rng, n=40, kmin=4, kmax=25):
    """Smooth random texture (sum of random plane waves), unit std."""
    f = np.zeros_like(x)
    for _ in range(n):
        k = rng.uniform(kmin, kmax)
        th = rng.uniform(0, 2 * np.pi)
        f += np.cos(k * (np.cos(th) * x + np.sin(th) * y) + rng.uniform(0, 2 * np.pi)) / k
    return f / f.std()


def storm_field(seed=3, shape=(220, 330)):
    """Something radar-like: a stratiform band with embedded convective cells."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:1:shape[0] * 1j, 0:1.5:shape[1] * 1j]
    axis = 0.5 + 0.25 * np.sin(2.2 * x)
    band = np.exp(-((y - axis) ** 2) / 0.035)
    z = -8 + 40 * band + 5 * _noise(x, y, rng)
    for _ in range(9):
        cx = rng.uniform(0.15, 1.35)
        cy = 0.5 + 0.25 * np.sin(2.2 * cx) + rng.uniform(-0.12, 0.12)
        s = rng.uniform(0.0006, 0.004)
        z = np.maximum(z, rng.uniform(52, 76) * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / s))
    return x, y, np.ma.masked_less(z, 2.0)


def example_data(cmap: AnchoredColormap):
    lo, hi = cmap.display
    if cmap.name in ("reflectivity",):
        x, y, z = storm_field()
        return x, y, z
    if cmap.name == "rain_rate":
        x, y, z = storm_field()
        r = (10 ** (z / 10) / 200.0) ** (1 / 1.6)
        return x, y, np.ma.masked_less(r, 0.08)
    x, y, f = smooth_field(seed=abs(hash(cmap.name)) % 1000)
    if cmap.scale == "log":
        return x, y, 10 ** (np.log10(lo) + f * np.log10(hi / lo))
    return x, y, lo + (hi - lo) * f


# --------------------------------------------------------------------------- #
# figures
# --------------------------------------------------------------------------- #
def _save(fig, name):
    fig.savefig(IMG / name, dpi=DPI)
    plt.close(fig)


def fig_colorbar(cmap):
    fig, ax = plt.subplots(figsize=(8, 0.75), layout="constrained")
    plots.colorbar(cmap, ax=ax)
    _save(fig, f"{cmap.name}_colorbar.png")


def fig_cvd(cmap):
    fig = plots.cvd_strips(cmap, width=8)
    _save(fig, f"{cmap.name}_cvd.png")


def fig_lightness(cmap):
    fig, ax = plt.subplots(figsize=(8, 2.4), layout="constrained")
    plots.lightness_plot(cmap, ax=ax)
    _save(fig, f"{cmap.name}_lightness.png")


def fig_example(cmap):
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.4), layout="constrained")
    if isinstance(cmap, AnchoredColormap):
        x, y, z = example_data(cmap)
        cn = cmap.continuous()
        m = axs[0].pcolormesh(x, y, z, shading="auto", rasterized=True, **cn.kwargs)
        cb = fig.colorbar(m, ax=axs[0], extend="both")
        axs[0].set_title(f"cmc.cm.{cmap.name}.continuous()", fontsize="small",
                         family="monospace")
        cd = cmap.discrete()
        m = axs[1].contourf(x, y, z, levels=cd.levels, extend="both", **cd.kwargs)
        cb2 = fig.colorbar(m, ax=axs[1])
        if len(cd.levels) > 14:
            cb2.set_ticks(cd.levels[::2])
        from matplotlib import ticker as _t

        cb2.ax.yaxis.set_major_formatter(_t.FuncFormatter(lambda v, _: f"{v:g}"))
        axs[1].set_title(f"cmc.cm.{cmap.name}.discrete()", fontsize="small",
                         family="monospace")
        if cmap.scale == "log":
            from matplotlib import ticker

            for c in (cb,):
                c.ax.yaxis.set_major_locator(ticker.LogLocator(subs=(1.0, 2.0, 5.0)))
                c.ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:g}"))
                c.ax.minorticks_off()
        u = units.pretty(cmap.units)
        for c in (cb, cb2):
            c.set_label(u)
    else:
        x, y, f = smooth_field(seed=11)
        z = (f - 0.5) * 6
        lim = 3
        cn = cmap.continuous(-lim, lim)
        m = axs[0].pcolormesh(x, y, z, shading="auto", rasterized=True, **cn.kwargs)
        fig.colorbar(m, ax=axs[0], extend="both")
        axs[0].set_title(f"cmc.cm.{cmap.name}.continuous(-3, 3)", fontsize="small",
                         family="monospace")
        cd = cmap.discrete([-3, -2, -1.5, -1, -0.5, 0.5, 1, 1.5, 2, 3])
        m = axs[1].contourf(x, y, z, levels=cd.levels, extend="both", **cd.kwargs)
        fig.colorbar(m, ax=axs[1])
        axs[1].set_title(f"cmc.cm.{cmap.name}.discrete([...])", fontsize="small",
                         family="monospace")
    for ax in axs:
        ax.set_xticks([])
        ax.set_yticks([])
    _save(fig, f"{cmap.name}_example.png")


def fig_overview():
    fig = plots.show()
    _save(fig, "overview.png")


def _simulate_rgb(rgb, kind):
    import colorspacious as cs

    space = {"name": "sRGB1+CVD", "cvd_type": kind, "severity": 100}
    return np.clip(cs.cspace_convert(rgb, space, "sRGB1"), 0, 1)


def _image_rgb(cmap, norm, z):
    rgba = cmap(norm(z))
    rgba = np.asarray(rgba)
    mask = np.ma.getmaskarray(z)
    rgba[mask] = [1, 1, 1, 1]
    return rgba[..., :3]


def fig_compare_radar():
    x, y, z = storm_field()
    classic = mcolors.ListedColormap(NWSREF)
    cnorm = mcolors.BoundaryNorm(np.arange(5, 80, 5), classic.N, extend="max")
    classic = classic.with_extremes(under="white")
    cn = cmc.cm.reflectivity.continuous(5, 75)
    rows = [("Classic NWS reflectivity", classic, cnorm),
            ("cmclimate reflectivity", cn.cmap, cn.norm)]
    views = [("Normal vision", None), ("Deuteranopia", "deuteranomaly"),
             ("Protanopia", "protanomaly")]
    fig, axs = plt.subplots(2, 3, figsize=(12, 5.4), layout="constrained")
    for i, (rname, cm_, nm) in enumerate(rows):
        img = _image_rgb(cm_, nm, z)
        for j, (vname, kind) in enumerate(views):
            im = img if kind is None else _simulate_rgb(img.reshape(-1, 3), kind).reshape(img.shape)
            axs[i, j].imshow(im, origin="lower", extent=(0, 1.5, 0, 1), interpolation="nearest")
            axs[i, j].set_xticks([])
            axs[i, j].set_yticks([])
            if i == 0:
                axs[i, j].set_title(vname)
            if j == 0:
                axs[i, j].set_ylabel(rname)
    _save(fig, "compare_radar.png")


def fig_compare_temperature():
    x, y, f = smooth_field(seed=5)
    t = -20 + 62 * f
    jet = matplotlib.colormaps["jet"]
    jn = mcolors.Normalize(-25, 45)
    cn = cmc.cm.temperature.continuous(-25, 45)
    rows = [("matplotlib 'jet'", jet, jn), ("cmclimate temperature", cn.cmap, cn.norm)]
    views = [("Normal vision", None), ("Deuteranopia", "deuteranomaly"),
             ("Protanopia", "protanomaly")]
    fig, axs = plt.subplots(2, 3, figsize=(12, 5.4), layout="constrained")
    for i, (rname, cm_, nm) in enumerate(rows):
        img = _image_rgb(cm_, nm, t)
        for j, (vname, kind) in enumerate(views):
            im = img if kind is None else _simulate_rgb(img.reshape(-1, 3), kind).reshape(img.shape)
            axs[i, j].imshow(im, origin="lower", extent=(0, 1.5, 0, 1))
            axs[i, j].contour(x, y, t, levels=[0], colors="k", linewidths=0.6)
            axs[i, j].set_xticks([])
            axs[i, j].set_yticks([])
            if i == 0:
                axs[i, j].set_title(vname)
            if j == 0:
                axs[i, j].set_ylabel(rname)
    _save(fig, "compare_temperature.png")


def fig_hero():
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.7), layout="constrained")
    x, y, f = smooth_field(seed=5)
    t = -20 + 62 * f
    cn = cmc.cm.temperature.discrete(step=2, vmin=-20, vmax=40)
    m = axs[0].contourf(x, y, t, levels=cn.levels, extend="both", **cn.kwargs)
    cb = fig.colorbar(m, ax=axs[0])
    cb.set_ticks(cn.levels[::2])
    cb.set_label("°C")
    axs[0].set_title("temperature — blue|green break at exactly 0 °C", fontsize="medium")
    x, y, z = storm_field()
    cn = cmc.cm.reflectivity.continuous(-10, 75)
    m = axs[1].pcolormesh(x, y, z, shading="auto", rasterized=True, **cn.kwargs)
    cb = fig.colorbar(m, ax=axs[1], extend="max")
    cb.set_label("dBZ")
    axs[1].set_title("reflectivity — NWS-style, colour-blind friendly", fontsize="medium")
    for ax in axs:
        ax.set_xticks([])
        ax.set_yticks([])
    return fig


# --------------------------------------------------------------------------- #
# quality table
# --------------------------------------------------------------------------- #
def _far(values, rgb, min_sep):
    import colorspacious as cs

    out = {}
    dv = np.abs(values[:, None] - values[None, :]) >= min_sep
    for name, kind in [("normal", None), ("deuteranomaly", "deuteranomaly"),
                       ("protanomaly", "protanomaly"), ("tritanomaly", "tritanomaly")]:
        v = rgb if kind is None else _simulate_rgb(rgb, kind)
        jab = cs.cspace_convert(v, "sRGB1", "CAM02-UCS")
        d = np.linalg.norm(jab[:, None] - jab[None, :], axis=-1)
        out[name] = float(np.min(np.where(dv, d, np.inf)))
    return out


def quality_rows():
    rows = []
    for n in cmc.names:
        q = cmc.get(n).meta["quality"]
        rows.append((f":doc:`{n} </gallery/maps/{n}>`", q["min_delta_e"], q["min_sep"],
                     q["min_sep_units"]))
    # references
    v = np.linspace(5, 75, 351)
    classic = mcolors.ListedColormap(NWSREF)
    rgb = classic(mcolors.BoundaryNorm(np.arange(5, 80, 5), classic.N, extend="max")(v))[:, :3]
    rows.append(("*classic NWS reflectivity*", _far(v, rgb, 15.0), 15.0, "dBZ"))
    v = np.linspace(-25, 45, 351)
    rgb = matplotlib.colormaps["jet"]((v + 25) / 70)[:, :3]
    rows.append(("*jet, as temperature*", _far(v, rgb, 8.0), 8.0, "degC"))
    return rows


def _sep_text(sep, u):
    if u == "decades":
        return f"a factor {10 ** sep:.0f}"
    if u == "fraction":
        return f"{sep:g} of the map's length"
    pu = units.pretty(u)
    return f"{sep:g} {pu}".strip()


def write_quality_table():
    lines = [
        ".. list-table::",
        "   :header-rows: 1",
        "   :widths: 30 12 12 12 12 22",
        "",
        "   * - Colormap",
        "     - Normal",
        "     - Deutan",
        "     - Protan",
        "     - Tritan",
        "     - for values at least ... apart",
    ]
    for name, q, sep, u in quality_rows():
        lines += [f"   * - {name}"]
        for k in ("normal", "deuteranomaly", "protanomaly", "tritanomaly"):
            lines += [f"     - {q[k]:.1f}"]
        lines += [f"     - {_sep_text(sep, u)}"]
    (OUT / "quality_table.rst").write_text("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- #
# pages
# --------------------------------------------------------------------------- #
def _fmt_list(vals, n=40):
    vals = list(vals)
    s = ", ".join(f"{v:g}" for v in vals[:n])
    return s + (", ..." if len(vals) > n else "")


def _esc(text):
    """Escape RST markup characters in free text (keeps ``literals``)."""
    return text.replace("|", "\\|").replace("*", "\\*")


def write_map_page(cmap):
    n = cmap.name
    title = f"{n}"
    lines = [title, "=" * len(title), "", f"**{cmap.title}** — {_esc(cmap.description)}", ""]
    if cmap.meta.get("notes"):
        lines += [textwrap.fill(_esc(cmap.meta["notes"]), 88), ""]
    lines += [f".. image:: ../img/{n}_colorbar.png", f"   :alt: {n} colorbar", ""]
    lines += ["Usage", "-----", "", ".. code-block:: python", "", "   import cmclimate as cmc", ""]
    if isinstance(cmap, AnchoredColormap):
        lo, hi = cmap.display
        fam_units = units.known_units(cmap.quantity)
        lines += [
            f"   # smooth colours, anchored to physical values ({cmap.units})",
            f"   cmap, norm = cmc.cm.{n}.continuous({lo:g}, {hi:g})",
            "   ax.pcolormesh(x, y, data, cmap=cmap, norm=norm)",
            "",
            "   # stepped colours on the recommended levels",
            f"   cn = cmc.cm.{n}.discrete()",
            "   ax.contourf(x, y, data, levels=cn.levels, extend=\"both\", **cn.kwargs)",
        ]
        if len(fam_units) > 1:
            other = [u for u in fam_units if u != cmap.units][0]
            lines += ["", f"   # data in other units: {', '.join(fam_units)}",
                      f"   cmap, norm = cmc.cm.{n}.continuous(units={other!r})"]
        lines += [""]
        lines += ["Properties", "----------", "", ".. list-table::", "   :widths: 25 75", ""]
        brk = _fmt_list(cmap.breaks) if cmap.breaks else "none"
        lines += [
            "   * - Units", f"     - {cmap.units} (also: {', '.join(u for u in fam_units if u != cmap.units) or '—'})",
            "   * - Scale", f"     - {cmap.scale}",
            "   * - Defined on", f"     - {cmap.domain[0]:g} … {cmap.domain[1]:g}",
            "   * - Hard breaks", f"     - {brk}",
            "   * - Default display range", f"     - {cmap.display[0]:g} … {cmap.display[1]:g}",
            "   * - Default levels", f"     - {_fmt_list(cmap.levels)}",
            "   * - Registered as", f"     - ``\"cmc.{n}\"``, ``\"cmc.{n}_r\"``",
            "",
        ]
    else:
        lines += [
            f"   ax.pcolormesh(x, y, anomaly, cmap=cmc.cm.{n}, vmin=-3, vmax=3)",
            "",
            "   # symmetric around 0 whatever the data range",
            f"   cmap, norm = cmc.cm.{n}.continuous(data.min(), data.max())",
            "",
            "   # stepped",
            f"   cn = cmc.cm.{n}.discrete([-3, -2, -1, -0.5, 0.5, 1, 2, 3])",
            "",
            f"Registered as ``\"cmc.{n}\"`` and ``\"cmc.{n}_r\"``.",
            "",
        ]
    lines += ["Example", "-------", "", f".. image:: ../img/{n}_example.png",
              f"   :alt: {n} example", ""]
    q = cmap.meta["quality"]
    md = q["min_delta_e"]
    lines += [
        "Colour-vision deficiency", "------------------------", "",
        "How the map looks with the three kinds of dichromacy (simulated with the "
        "Machado et al., 2009 model at full severity):", "",
        f".. image:: ../img/{n}_cvd.png", f"   :alt: {n} CVD simulation", "",
        f"Smallest colour difference (CAM02-UCS ΔE) between any two values at least "
        f"{_sep_text(q['min_sep'], q['min_sep_units'])} apart "
        f"({q.get('evaluated_on', 'full map')}): "
        f"normal {md['normal']:.1f}, deuteranopia {md['deuteranomaly']:.1f}, "
        f"protanopia {md['protanomaly']:.1f}, tritanopia {md['tritanomaly']:.1f}. "
        "See :doc:`/design` for what these numbers mean.", "",
        "Lightness", "---------", "",
        f".. image:: ../img/{n}_lightness.png", f"   :alt: {n} lightness profile", "",
    ]
    (OUT / "maps" / f"{n}.rst").write_text("\n".join(lines))


def write_gallery_index():
    cats = {}
    for n in cmc.names:
        cats.setdefault(cmc.get(n).category, []).append(n)
    lines = [
        ".. This file is generated by docs/_ext/cmc_docgen.py -- do not edit.",
        "",
        "Colormap gallery",
        "================",
        "",
        "All colormaps in cmclimate, grouped by topic. Click a colorbar for usage, an "
        "example, CVD simulations and a lightness profile. Anchored maps are shown on "
        "their default display range, in their own units; every one of them can be "
        "used for any range and any compatible unit "
        "(see :doc:`/anchored`).",
        "",
    ]
    for cat, ns in cats.items():
        lines += [cat, "-" * len(cat), ""]
        for n in ns:
            c = cmc.get(n)
            kind = "anchored" if isinstance(c, AnchoredColormap) else c.kind
            lines += [f":doc:`{n} <maps/{n}>` ({kind}) — {_esc(c.description)}", "",
                      f".. image:: img/{n}_colorbar.png", f"   :target: maps/{n}.html",
                      f"   :alt: {n}", ""]
    lines += ["", ".. toctree::", "   :hidden:", ""]
    lines += [f"   maps/{n}" for n in cmc.names]
    (OUT / "index.rst").write_text("\n".join(lines) + "\n")


def generate(readme=False):
    (OUT / "maps").mkdir(parents=True, exist_ok=True)
    IMG.mkdir(parents=True, exist_ok=True)
    for n in cmc.names:
        c = cmc.get(n)
        fig_colorbar(c)
        fig_cvd(c)
        fig_lightness(c)
        fig_example(c)
        write_map_page(c)
    fig_overview()
    fig_compare_radar()
    fig_compare_temperature()
    fig = fig_hero()
    _save(fig, "hero.png")
    write_gallery_index()
    write_quality_table()
    if readme:
        static = DOCS / "_static"
        static.mkdir(exist_ok=True)
        import shutil

        for src, dst in [("hero.png", "readme_hero.png"), ("overview.png", "readme_overview.png"),
                         ("compare_radar.png", "readme_compare_radar.png")]:
            shutil.copy(IMG / src, static / dst)


if __name__ == "__main__":
    generate(readme="--readme" in sys.argv)
