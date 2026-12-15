import numpy as np
import pytest

import cmclimate as cmc
from cmclimate import levels, units


@pytest.mark.parametrize(
    "value,src,dst,expected",
    [
        (0, "degC", "K", 273.15),
        (0, "°C", "°F", 32.0),
        (100, "celsius", "fahrenheit", 212.0),
        (273.15, "K", "degC", 0.0),
        (10, "m/s", "km/h", 36.0),
        (1, "kt", "m/s", 0.514444),
        (25.4, "mm/h", "in/h", 1.0),
        (1, "kg m-2 s-1", "mm/h", 3600.0),
        (10, "mm", "cm", 1.0),
        (50, "%", "1", 0.5),
        (8, "okta", "%", 100.0),
        (2, "PVU", "K m2 kg-1 s-1", 2e-6),
    ],
)
def test_convert(value, src, dst, expected):
    assert units.convert(value, src, dst) == pytest.approx(expected, rel=1e-5)


def test_convert_array_and_errors():
    out = units.convert(np.array([0.0, 100.0]), "degC", "degF")
    assert np.allclose(out, [32, 212])
    with pytest.raises(ValueError):
        units.convert(1, "degC", "m/s")
    with pytest.raises(ValueError):
        units.canonical("furlongs/fortnight")


def test_pretty():
    assert units.pretty("degC") == "°C"
    assert units.pretty("1") == ""
    assert units.pretty("dBZ") == "dBZ"


def test_levels():
    b = levels.beaufort()
    assert b[0] == 0 and b[-1] == pytest.approx(32.7)
    assert np.all(np.diff(b) > 0)
    assert levels.beaufort("kt")[-1] == pytest.approx(63.6, abs=0.1)
    assert levels.saffir_simpson("kt")[0] == 64
    assert len(levels.BEAUFORT_NAMES) == 13
    assert list(levels.spi()) == [-2, -1.5, -1, 1, 1.5, 2]
    assert levels.rain_intensity()[1] == 2.5


def test_to_cpt(tmp_path):
    from cmclimate import tools

    txt = tools.to_cpt("temperature", tmp_path / "t.cpt", vmin=-10, vmax=10)
    assert (tmp_path / "t.cpt").read_text() == txt
    rows = [r.split("\t") for r in txt.splitlines() if r and r[0] not in "#BFN"]
    # one interval must end exactly at 0 and the next start exactly at 0
    ends = [float(r[2]) for r in rows]
    starts = [float(r[0]) for r in rows]
    assert 0.0 in ends and 0.0 in starts
    i = ends.index(0.0)
    blue = [int(x) for x in rows[i][3].split("/")]
    green = [int(x) for x in rows[i + 1][1].split("/")]
    assert blue[2] > blue[1] and green[1] > green[2]
    txtK = tools.to_cpt("temperature", units="K", vmin=263.15, vmax=283.15)
    assert "273.15" in txtK
    assert tools.to_cpt("temp_anomaly").count("\n") > 256


def test_to_hex():
    from cmclimate import tools

    hx = tools.to_hex("cmc.cape", 5)
    assert len(hx) == 5 and all(h.startswith("#") for h in hx)


def test_cvd_tools():
    pytest.importorskip("colorspacious")
    from cmclimate import tools

    sim = tools.simulate_cvd("temperature", "deuteranomaly", N=64)
    assert sim.N == 64
    J = tools.lightness("cape")
    assert J[0] > J[-1]  # monotonically darker overall
    rep = tools.cvd_report("temp_anomaly", min_sep=0.3)
    assert set(rep) == {"normal", "deuteranomaly", "protanomaly", "tritanomaly"}
    assert rep["deuteranomaly"] > 10
    with pytest.raises(ValueError):
        tools.simulate_cvd("temperature", "achromatopsia")


def test_version():
    assert isinstance(cmc.__version__, str)
