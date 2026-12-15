"""Minimal unit handling for anchored colormaps.

Only *linear* conversions (``y = scale * x + offset``) between common
meteorological units are supported -- enough to plot temperature in K or degF,
wind in knots, or rain in inches per hour with the same anchored colours.
No external units library is required.

Examples
--------
>>> from cmclimate import units
>>> units.convert(0, "degC", "degF")
32.0
>>> units.convert(10, "m/s", "kt")  # doctest: +ELLIPSIS
19.438...
"""

from __future__ import annotations

import numpy as np

__all__ = ["convert", "canonical", "family", "known_units", "same_family", "pretty"]

# family -> {canonical unit name: (scale, offset)} relative to the family base
# value_in_unit = value_in_base * scale + offset
_FAMILIES: dict[str, dict[str, tuple[float, float]]] = {
    "temperature": {"degC": (1.0, 0.0), "K": (1.0, 273.15), "degF": (1.8, 32.0)},
    "precipitation_rate": {
        "mm/h": (1.0, 0.0),
        "mm/day": (24.0, 0.0),
        "in/h": (1 / 25.4, 0.0),
        "kg m-2 s-1": (1 / 3600.0, 0.0),
    },
    "precipitation_amount": {
        "mm": (1.0, 0.0),
        "cm": (0.1, 0.0),
        "m": (0.001, 0.0),
        "in": (1 / 25.4, 0.0),
        "kg m-2": (1.0, 0.0),
    },
    "speed": {
        "m/s": (1.0, 0.0),
        "km/h": (3.6, 0.0),
        "kt": (1 / 0.514444, 0.0),
        "mph": (1 / 0.44704, 0.0),
    },
    "fraction_percent": {"%": (1.0, 0.0), "1": (0.01, 0.0), "okta": (0.08, 0.0)},
    "potential_vorticity": {"PVU": (1.0, 0.0), "K m2 kg-1 s-1": (1e-6, 0.0)},
    "specific_energy": {"J/kg": (1.0, 0.0)},
    "reflectivity": {"dBZ": (1.0, 0.0)},
    "dimensionless": {"1": (1.0, 0.0)},
}

# alias (normalised) -> canonical name
_ALIASES: dict[str, str] = {}


def _norm_key(u: str) -> str:
    u = str(u).strip().replace("**", "").replace("^", "").replace("·", " ")
    u = " ".join(u.split())
    return u.lower()


def _alias(canonical_name: str, *aliases: str) -> None:
    for a in (canonical_name, *aliases):
        _ALIASES[_norm_key(a)] = canonical_name


_alias("degC", "C", "°C", "deg_C", "deg C", "celsius", "degree_Celsius",
       "degrees_Celsius", "degrees Celsius", "degree Celsius", "℃")
_alias("K", "kelvin", "degK", "deg_K")
_alias("degF", "F", "°F", "deg_F", "deg F", "fahrenheit", "degree_Fahrenheit",
       "degrees_Fahrenheit", "℉")
_alias("mm/h", "mm/hr", "mm h-1", "mm hr-1", "mm/hour", "mmh-1", "mm per hour")
_alias("mm/day", "mm/d", "mm day-1", "mm d-1", "mm per day")
_alias("in/h", "in/hr", "in h-1", "inch/h", "inches/h", "inch/hr", "inches per hour")
_alias("kg m-2 s-1", "kg/m2/s", "kg m-2s-1", "mm/s", "mm s-1")
_alias("mm", "millimeter", "millimetre", "millimeters", "millimetres")
_alias("cm", "centimeter", "centimetre", "centimeters", "centimetres")
_alias("m", "meter", "metre", "meters", "metres")
_alias("in", "inch", "inches", '"')
_alias("kg m-2", "kg/m2", "kg/m^2", "kg m-2 ")
_alias("m/s", "m s-1", "ms-1", "m/sec", "meter/second", "meters per second", "mps")
_alias("km/h", "kmh", "kph", "km h-1", "km/hr", "kmph")
_alias("kt", "kts", "knot", "knots", "kn")
_alias("mph", "mi/h", "miles per hour")
_alias("%", "percent", "pct")
_alias("okta", "oktas", "octa", "octas")
_alias("PVU", "pvu")
_alias("K m2 kg-1 s-1", "K m2/kg/s", "K m^2 kg^-1 s^-1")
_alias("J/kg", "J kg-1", "m2/s2", "m2 s-2", "J/Kg")
_alias("dBZ", "dbz", "dBz")
_alias("1", "", "fraction", "dimensionless", "-", "unitless")

# unit -> family (a unit may appear in several families, e.g. "1")
_UNIT_FAMILIES: dict[str, list[str]] = {}
for _fam, _units in _FAMILIES.items():
    for _u in _units:
        _UNIT_FAMILIES.setdefault(_u, []).append(_fam)


def canonical(u: str) -> str:
    """Return the canonical spelling of a unit string (e.g. ``"°C" -> "degC"``)."""
    key = _norm_key(u)
    if key not in _ALIASES:
        raise ValueError(
            f"Unknown unit {u!r}. Known units: {', '.join(sorted(_UNIT_FAMILIES))}"
        )
    return _ALIASES[key]


def family(u: str, prefer: str | None = None) -> str:
    """Return the quantity family of a unit (e.g. ``"kt" -> "speed"``)."""
    c = canonical(u)
    fams = _UNIT_FAMILIES[c]
    if prefer in fams:
        return prefer
    return fams[0]


def same_family(u1: str, u2: str) -> bool:
    f1 = set(_UNIT_FAMILIES[canonical(u1)])
    f2 = set(_UNIT_FAMILIES[canonical(u2)])
    return bool(f1 & f2)


def known_units(family_name: str | None = None) -> list[str]:
    """List canonical unit names, optionally for one family."""
    if family_name is None:
        return sorted(_UNIT_FAMILIES)
    return list(_FAMILIES[family_name])


def _coeffs(u: str, fam: str) -> tuple[float, float]:
    c = canonical(u)
    if c not in _FAMILIES[fam]:
        raise ValueError(f"Unit {u!r} is not a {fam.replace('_', ' ')} unit "
                         f"(expected one of {list(_FAMILIES[fam])}).")
    return _FAMILIES[fam][c]


def linear_coeffs(from_units: str, to_units: str, family_name: str | None = None):
    """Return ``(scale, offset)`` such that ``to = scale * from + offset``."""
    if family_name is None:
        fams = set(_UNIT_FAMILIES[canonical(from_units)]) & set(
            _UNIT_FAMILIES[canonical(to_units)])
        if not fams:
            raise ValueError(f"Cannot convert {from_units!r} to {to_units!r}.")
        family_name = sorted(fams)[0]
    s1, o1 = _coeffs(from_units, family_name)
    s2, o2 = _coeffs(to_units, family_name)
    # base = (x - o1) / s1 ; y = base * s2 + o2
    scale = s2 / s1
    offset = o2 - o1 * scale
    return scale, offset


def convert(value, from_units: str, to_units: str, family_name: str | None = None):
    """Convert ``value`` between two units of the same family.

    Works on scalars and arrays (returns the same kind of object for scalars).
    """
    scale, offset = linear_coeffs(from_units, to_units, family_name)
    if np.isscalar(value):
        return float(value) * scale + offset
    return np.asarray(value, dtype=float) * scale + offset


_PRETTY = {"degC": "°C", "degF": "°F", "1": "", "m/s": "m s⁻¹", "km/h": "km h⁻¹",
           "mm/h": "mm h⁻¹", "mm/day": "mm day⁻¹", "in/h": "in h⁻¹",
           "kg m-2 s-1": "kg m⁻² s⁻¹", "kg m-2": "kg m⁻²", "J/kg": "J kg⁻¹",
           "K m2 kg-1 s-1": "K m² kg⁻¹ s⁻¹"}


def pretty(u: str) -> str:
    """Typeset a unit for axis labels (``"degC" -> "°C"``, ``"1" -> ""``)."""
    try:
        c = canonical(u)
    except ValueError:
        return str(u)
    return _PRETTY.get(c, c)
