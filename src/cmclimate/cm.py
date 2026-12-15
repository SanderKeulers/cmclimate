"""All cmclimate colormaps.

Every colormap is available

* as an attribute of this module: ``cmclimate.cm.temperature``,
  ``cmclimate.cm.temperature_r`` (reversed);
* by name: ``cmclimate.get("temperature")``;
* in matplotlib's registry with a ``cmc.`` prefix:
  ``plt.pcolormesh(..., cmap="cmc.temperature")``.

``cmap_d`` maps names to colormap objects and ``names`` lists them.
"""

from __future__ import annotations

import json
from importlib import resources

import matplotlib
import numpy as np

from .colormap import AnchoredColormap, ClimateColormap

__all__ = ["cmap_d", "names", "anchored_names", "generic_names", "get", "register"]

PREFIX = "cmc."


def _hex_to_rgb(colors):
    out = np.empty((len(colors), 3))
    for i, h in enumerate(colors):
        h = h.lstrip("#")
        out[i] = [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)]
    return out / 255.0


def _load():
    data_dir = resources.files(__package__) / "data"
    order = json.loads((data_dir / "index.json").read_text())
    maps = {}
    for name in order:
        spec = json.loads((data_dir / f"{name}.json").read_text())
        meta = {k: spec[k] for k in ("title", "description", "notes", "category",
                                      "quality") if k in spec}
        if spec["kind"] == "anchored":
            segs = [(s["range"][0], s["range"][1], _hex_to_rgb(s["colors"]))
                    for s in spec["segments"]]
            cmap = AnchoredColormap(
                name, segs, units=spec["units"], quantity=spec["quantity"],
                scale=spec["scale"], levels=spec.get("levels"),
                display=spec.get("display"),
                snap_breaks=spec.get("snap_breaks", True), meta=meta)
        else:
            rgb = _hex_to_rgb(spec["segments"][0]["colors"])
            cmap = ClimateColormap(rgb, name, kind=spec["kind"], meta=meta)
        maps[name] = cmap
    return maps


_base = _load()
cmap_d: dict = {}
for _name, _cmap in _base.items():
    cmap_d[_name] = _cmap
    cmap_d[_name + "_r"] = _cmap.reversed()

names = list(_base)
"""Names of all colormaps (without ``_r`` variants)."""

anchored_names = [n for n, c in _base.items() if isinstance(c, AnchoredColormap)]
"""Names of the colormaps anchored to physical values."""

generic_names = [n for n in names if n not in anchored_names]
"""Names of the generic (not anchored) colormaps."""

globals().update(cmap_d)


def get(name: str):
    """Return a colormap by name (``"temperature"``, ``"cmc.temperature_r"``, ...)."""
    key = name[len(PREFIX):] if name.startswith(PREFIX) else name
    try:
        return cmap_d[key]
    except KeyError:
        raise ValueError(
            f"Unknown cmclimate colormap {name!r}. Available: {', '.join(names)}"
        ) from None


def register(prefix: str = PREFIX) -> None:
    """Register all colormaps with matplotlib as ``<prefix><name>``.

    Called automatically on import; safe to call again.
    """
    for key, cmap in cmap_d.items():
        full = prefix + key
        if full in matplotlib.colormaps:
            continue
        matplotlib.colormaps.register(cmap, name=full)


register()
