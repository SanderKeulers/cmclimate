import copy
import json
import pickle
from importlib import resources

import matplotlib
import numpy as np
import pytest

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import colors as mcolors  # noqa: E402

import cmclimate as cmc  # noqa: E402
from cmclimate.colormap import AnchoredColormap, AnchoredNorm  # noqa: E402

ALL = cmc.names
ANCHORED = cmc.anchored_names
GENERIC = cmc.generic_names


# --------------------------------------------------------------------------- #
# Loading & registration
# --------------------------------------------------------------------------- #
def test_names_nonempty():
    assert "temperature" in ANCHORED
    assert "reflectivity" in ANCHORED
    assert "temp_anomaly" in GENERIC
    assert set(ANCHORED) | set(GENERIC) == set(ALL)


@pytest.mark.parametrize("name", ALL)
def test_attribute_and_registry(name):
    cmap = getattr(cmc.cm, name)
    assert isinstance(cmap, mcolors.Colormap)
    assert isinstance(getattr(cmc.cm, name + "_r"), mcolors.Colormap)
    assert f"cmc.{name}" in matplotlib.colormaps
    assert f"cmc.{name}_r" in matplotlib.colormaps
    assert cmc.get(name) is cmap
    assert cmc.get(f"cmc.{name}") is cmap


def test_unknown_name():
    with pytest.raises(ValueError, match="Unknown"):
        cmc.get("nope")


@pytest.mark.parametrize("name", ALL)
def test_data_files_consistent(name):
    spec = json.loads((resources.files("cmclimate") / "data" / f"{name}.json").read_text())
    segs = spec["segments"]
    for a, b in zip(segs[:-1], segs[1:]):
        assert a["range"][1] == pytest.approx(b["range"][0])
    for s in segs:
        assert s["range"][0] < s["range"][1]
        for h in s["colors"]:
            assert len(h) == 7 and h[0] == "#"
            int(h[1:], 16)


@pytest.mark.parametrize("name", ALL)
def test_cvd_quality_recorded(name):
    """Regression guard: no two clearly different values may look alike
    with red-green colour blindness (CAM02-UCS dE >= 7)."""
    q = cmc.get(name).meta["quality"]["min_delta_e"]
    assert q["normal"] >= 7
    assert q["deuteranomaly"] >= 7
    assert q["protanomaly"] >= 7


# --------------------------------------------------------------------------- #
# Anchoring
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("units,freeze", [("degC", 0.0), ("K", 273.15), ("degF", 32.0)])
def test_temperature_break_is_exact(units, freeze):
    T = cmc.cm.temperature
    rng = np.random.default_rng(42)
    for _ in range(100):
        lo = freeze - rng.uniform(0.01, 70)
        hi = freeze + rng.uniform(0.01, 70)
        cmap, norm = T.continuous(lo, hi, units=units)
        eps = (hi - lo) * 1e-7
        below, at, above = cmap(norm(np.array([freeze - eps, freeze, freeze + eps])))
        assert below[2] > below[1]  # blue
        assert at[1] > at[2] and above[1] > above[2]  # green


def test_colours_independent_of_range():
    T = cmc.cm.temperature
    v = np.array([-15.0, -3.0, 4.0, 12.5, 19.0, 27.0, 33.0])
    ref = T.colors_at(v)
    for lo, hi in [(-20, 35), (-40, 50), (-16, 34)]:
        cmap, norm = T.continuous(lo, hi)
        got = cmap(norm(v))
        assert np.allclose(got, ref, atol=0.02)


def test_units_conversion_same_colours():
    T = cmc.cm.temperature
    c = T.colors_at([10.0])
    assert np.allclose(T.colors_at([283.15], units="K"), c)
    assert np.allclose(T.colors_at([50.0], units="degF"), c)
    K = T.to_units("K")
    assert K.units == "K"
    assert K.breaks == pytest.approx((273.15,))
    assert np.allclose(K.colors_at([283.15]), c)


def test_full_map_with_plain_normalize():
    """The registered map + its native vmin/vmax also puts 0 degC exactly."""
    T = cmc.cm.temperature
    norm = mcolors.Normalize(T.vmin, T.vmax)
    below, above = T(norm(np.array([-1e-6, 0.0])))
    assert below[2] > below[1] and above[1] > above[2]


def test_under_over_are_anchored():
    cmap, norm = cmc.cm.temperature.continuous(0, 30)
    under = np.asarray(cmap.get_under())
    assert under[2] > under[1]  # blue: just below 0 degC
    cn = cmc.cm.temperature.discrete(step=5, vmin=0, vmax=30)
    under = np.asarray(cn.cmap.get_under())
    assert under[2] > under[1]


def test_discrete_snaps_breaks():
    cn = cmc.cm.temperature.discrete(step=3, vmin=-20, vmax=40)
    assert 0.0 in cn.levels
    cn = cmc.cm.temperature.discrete(step=3, vmin=-20, vmax=40, snap_breaks=False)
    assert 0.0 not in cn.levels
    assert isinstance(cn.norm, mcolors.BoundaryNorm)


def test_discrete_defaults_and_kwargs():
    cn = cmc.cm.reflectivity.discrete()
    assert np.allclose(cn.levels, np.arange(5, 80, 5))
    assert set(cn.kwargs) == {"cmap", "norm"}
    cmap, norm = cn  # unpacking
    assert cmap is cn.cmap


def test_discrete_other_units():
    cn = cmc.cm.wind_speed.discrete(units="kt")
    assert cn.levels[0] >= 0
    cn = cmc.cm.wind_speed.discrete(cmc.levels.beaufort("kt"), units="kt")
    assert len(cn.levels) == 13


def test_log_norm_masks_nonpositive():
    cmap, norm = cmc.cm.rain_rate.continuous(0.1, 100)
    out = norm(np.array([0.0, -1.0, 0.05, 0.1, 100.0, 1000.0]))
    assert out.mask[0] and out.mask[1]
    assert out[2] < 0 and out[3] == pytest.approx(0) and out[4] == pytest.approx(1)
    assert out[5] > 1


def test_rain_rate_matches_reflectivity():
    R = np.array([0.2, 1.0, 3.0, 10.0, 30.0, 100.0])
    dbz = 10 * np.log10(200.0 * R**1.6)
    assert np.allclose(cmc.cm.rain_rate.colors_at(R),
                       cmc.cm.reflectivity.colors_at(dbz), atol=0.01)


def test_norm_inverse_roundtrip():
    n = AnchoredNorm(-22, 42, breaks=[0], N=1024)
    v = np.linspace(-30, 50, 41)
    assert np.allclose(n.inverse(n(v)), v)
    n = AnchoredNorm(0.1, 500, breaks=[0.65, 5.6], scale="log", N=2000)
    v = np.geomspace(0.05, 900, 30)
    assert np.allclose(n.inverse(n(v)), v)
    assert isinstance(n(1.0), float) or np.ndim(n(1.0)) == 0
    assert isinstance(n.inverse(0.5), float)


def test_norm_clip_and_masked():
    n = AnchoredNorm(0, 10, clip=True)
    assert n(20) == pytest.approx(1)
    a = np.ma.masked_array([1.0, 2.0, 3.0], mask=[False, True, False])
    out = n(a)
    assert out.mask[1] and not out.mask[0]


@pytest.mark.parametrize("name", ANCHORED)
def test_anchored_api(name):
    cmap = cmc.get(name)
    assert isinstance(cmap, AnchoredColormap)
    assert cmap.vmin < cmap.vmax
    cn = cmap.continuous()
    assert cn.norm.vmin == pytest.approx(cmap.display[0])
    cn2 = cmap.discrete()
    assert cn2.levels is not None
    assert cmap.describe().startswith(name)
    rgba = cmap.colors_at(np.linspace(*cmap.display, 7))
    assert rgba.shape == (7, 4) and np.all(rgba[:, 3] == 1)


def test_bad_arguments():
    T = cmc.cm.temperature
    with pytest.raises(ValueError):
        T.discrete(levels=[1])
    with pytest.raises(ValueError):
        T.to_units("m/s")
    with pytest.raises(TypeError):
        T.continuous(center=0)
    with pytest.raises(ValueError):
        cmc.cm.rain_rate.discrete(step=1, vmin=1, vmax=10)


# --------------------------------------------------------------------------- #
# Generic maps
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("name", ["temp_anomaly", "precip_anomaly"])
def test_diverging_centre_is_light(name):
    cmap = cmc.get(name)
    mid = np.asarray(cmap(0.5)[:3])
    assert mid.min() > 0.9
    cmap2, norm = cmap.continuous(-2, 5)
    assert norm(0) == pytest.approx(0.5)
    cn = cmap.discrete([-3, -2, -1, 1, 2, 3])
    assert cn.cmap.N == 5  # one colour per bin; under/over set separately
    assert cn.cmap.colorbar_extend == "both"


# --------------------------------------------------------------------------- #
# Matplotlib integration
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("name", ["temperature", "rain_rate", "reflectivity", "temp_anomaly"])
def test_plot_and_colorbar(name):
    cmap = cmc.get(name)
    fig, axs = plt.subplots(1, 3)
    data = np.random.default_rng(0).uniform(0.1, 30, (10, 10))
    if isinstance(cmap, AnchoredColormap):
        cn = cmap.continuous()
        m = axs[0].pcolormesh(data, **cn.kwargs)
        fig.colorbar(m, ax=axs[0], extend="both")
        cd = cmap.discrete()
        m = axs[1].contourf(data, levels=cd.levels, **cd.kwargs)
        fig.colorbar(m, ax=axs[1])
        m = axs[2].imshow(data, cmap=f"cmc.{name}", norm=cmap.norm())
        fig.colorbar(m, ax=axs[2])
    else:
        m = axs[0].pcolormesh(data, cmap=cmap)
        fig.colorbar(m, ax=axs[0])
    fig.canvas.draw()
    plt.close(fig)


def test_copy_and_pickle():
    T = cmc.cm.temperature
    for c in (copy.copy(T), copy.deepcopy(T), pickle.loads(pickle.dumps(T))):
        assert isinstance(c, AnchoredColormap)
        assert np.allclose(c(np.linspace(0, 1, 50)), T(np.linspace(0, 1, 50)))
        assert c.breaks == T.breaks
    cn = T.continuous(-10, 30)
    cn2 = pickle.loads(pickle.dumps(cn))
    assert cn2.norm(0.0) == pytest.approx(cn.norm(0.0))


def test_with_extremes_keeps_class():
    T = cmc.cm.temperature.with_extremes(bad="grey")
    assert isinstance(T, AnchoredColormap)


def test_plots_module_smoke():
    fig = cmc.plots.show(["temperature", "rain_rate", "velocity"])
    plt.close(fig)
    cb = cmc.plots.colorbar("temperature", discrete=True, units="degF")
    plt.close(cb.ax.figure)
