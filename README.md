# cmclimate

**Colour-vision-friendly colormaps for weather and climate, anchored to physical values.**

[![CI](https://github.com/SanderKeulers/cmclimate/actions/workflows/ci.yml/badge.svg)](https://github.com/SanderKeulers/cmclimate/actions/workflows/ci.yml)
[![Documentation](https://readthedocs.org/projects/cmclimate/badge/?version=latest)](https://cmclimate.readthedocs.io)
[![PyPI](https://img.shields.io/pypi/v/cmclimate.svg)](https://pypi.org/project/cmclimate/)

[cmocean](https://matplotlib.org/cmocean/) gives oceanographers a great set of
perceptually sound colormaps. **cmclimate** does the same for meteorology and
climate science: temperature, radar reflectivity, rain rate, precipitation,
snow, relative humidity, dew point, precipitable water, potential vorticity,
CAPE, wind, cloud cover, UV index and anomalies.

![temperature and reflectivity](docs/_static/readme_hero.png)

## Why

* **Anchored colours.** Like operational weather maps, colours are tied to
  *values*: the blue|green break of `temperature` sits at exactly 0 °C
  (32 °F, 273.15 K) for any plotting range; 35 dBZ is always where
  `reflectivity` turns from green to yellow; the 2-PVU tropopause is a hard
  edge in `potential_vorticity`. Works in any unit, continuous or stepped.
* **Readable with colour blindness.** About 1 in 12 men has a red-green colour
  vision deficiency. Classic weather palettes (rainbow temperature scales, the
  NWS radar table) put greens and reds of equal lightness side by side. Every
  cmclimate map is designed in CAM02-UCS and checked automatically against
  simulated deuteranopia, protanopia and tritanopia.
* **Familiar.** The hue conventions forecasters and the public know are kept —
  just fixed where they fail.

![classic NWS reflectivity vs cmclimate under colour-vision deficiency](docs/_static/readme_compare_radar.png)

## Install

```bash
pip install cmclimate            # numpy + matplotlib only
pip install "cmclimate[tools]"   # + CVD simulation tools (colorspacious)
```

## Use

```python
import cmclimate as cmc

# Anchored maps: get a (cmap, norm) pair for your range and units
cmap, norm = cmc.cm.temperature.continuous(-10, 35)              # °C
cmap, norm = cmc.cm.temperature.continuous(260, 310, units="K")  # still blue|green at 273.15 K
ax.pcolormesh(lon, lat, t2m, cmap=cmap, norm=norm)

# Stepped, like a weather-service map (0 °C is always a level)
cn = cmc.cm.temperature.discrete(step=2, vmin=-20, vmax=40)
ax.contourf(lon, lat, t2m, levels=cn.levels, extend="both", **cn.kwargs)

# Radar & rain: same colours for dBZ and mm/h (Marshall–Palmer)
cmap, norm = cmc.cm.reflectivity.continuous(-10, 75)
cmap, norm = cmc.cm.rain_rate.continuous(0.1, 200)                 # log scale, 0 masked

# Wind in knots on Beaufort classes
cn = cmc.cm.wind_speed.discrete(cmc.levels.beaufort("kt"), units="kt")

# Generic maps work like any matplotlib colormap ("cmc.<name>" is registered)
ax.pcolormesh(lon, lat, anomaly, cmap="cmc.temp_anomaly", vmin=-4, vmax=4)
```

Works with xarray (`da.plot(**cn.kwargs)`), cartopy, and anything else that
takes `cmap=` and `norm=`. Export to GMT with `cmc.tools.to_cpt("temperature")`.

## The colormaps

![all colormaps](docs/_static/readme_overview.png)

| Anchored | Units | Notes |
|---|---|---|
| `temperature` | °C, K, °F | hard blue\|green break at 0 °C; hot end red → rose-grey → white |
| `reflectivity` | dBZ | NWS band structure, breaks at 5/20/35/50/65/75 dBZ |
| `rain_rate` | mm/h, in/h, … | `reflectivity` colours via Z = 200 R^1.6, log scale |
| `precipitation` | mm, in, … | totals 0.1–1000 mm, log scale |
| `snow_depth` | cm, in, … | 1–500 cm, log scale |
| `relative_humidity` | %, fraction | brown → cream → teal → blue |
| `dewpoint` | °C, K, °F | sand → green → teal → blue → purple |
| `precipitable_water` | mm, kg m⁻², in | atmospheric rivers in blue/purple |
| `potential_vorticity` | PVU | hard break at the 2-PVU tropopause |
| `cape` | J/kg | white → yellow → red → purple |
| `wind_speed` | m/s, kt, km/h, mph | hue families aligned with Beaufort |
| `cloud_cover` | %, okta, fraction | sky blue → white |
| `uv_index` | — | WHO categories as hard breaks |

| Generic (diverging) | |
|---|---|
| `temp_anomaly` | blue – white – red |
| `precip_anomaly` | brown – white – teal (dry/wet, SPI/SPEI) |
| `velocity` | sea-green – dark grey – orange (Doppler velocity) |

Full documentation, gallery, CVD simulations and design notes:
**https://cmclimate.readthedocs.io**

## Contributing

New quantities, better designs and feedback from colour-blind users are very
welcome. The colour tables are generated from `design/maps.py`; see the
[contributing guide](https://cmclimate.readthedocs.io/en/latest/contributing.html).

## Acknowledgements

The temperature scale is inspired by the classic Dutch/European weather-map
temperature scale and the NWS palette; `reflectivity` by the NWS radar table and
Sherman et al. (2024), *Effective Visualization of Radar Data for Users Impacted
by Color Vision Deficiency*, BAMS, doi:10.1175/BAMS-D-23-0056.1. The design
approach follows [cmocean](https://matplotlib.org/cmocean/) and
[viscm](https://github.com/matplotlib/viscm).

## License

MIT
