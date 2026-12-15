"""Colour specifications for every cmclimate colormap.

This file is the single source of truth.  ``python design/build.py`` turns it
into the JSON tables in ``src/cmclimate/data``.

Colours are written as ``J(J', C', h)``: lightness, chroma and hue angle in
CAM02-UCS.  Writing them this way makes it easy to reason about the two things
that matter most for colour-vision deficiency (CVD):

* lightness J' (survives every kind of CVD), and
* the blue-yellow axis b' = C' sin(h) (survives red-green CVD, the common
  kinds).  Hues between ~30 deg (red) and ~135 deg (lime) all collapse to the
  same "yellow-ish" for deuteranopes, so greens that must be told apart from
  oranges/reds are kept at h >= 150 (emerald/sea-green), and purples/magentas
  are kept clearly darker or lighter than blues they could be mistaken for.

Anchored maps
-------------
``stops`` is a list of ``(value, colour)`` in physical units.  A value that
appears twice marks a *hard break*: the first colour is used just below the
value, the second from the value upwards (e.g. 0 °C in ``temperature``).
Colours are interpolated linearly in CAM02-UCS between stops (in log10 space
for ``scale="log"``).

Generic maps
------------
``stops`` positions are in [0, 1]; the path is resampled to be perceptually
uniform (each half separately for diverging maps).
"""



def J(j, c, h):
    return ("jch", float(j), float(c), float(h))


MAPS = {}


def _add(name, **spec):
    spec.setdefault("notes", "")
    MAPS[name] = spec


# --------------------------------------------------------------------------- #
# Temperature
# --------------------------------------------------------------------------- #
_add(
    "temperature",
    kind="anchored",
    category="Temperature",
    title="Air temperature",
    quantity="temperature",
    units="degC",
    scale="linear",
    description=(
        "Weather-map temperature scale with a hard blue|green break at exactly "
        "0 °C (32 °F, 273.15 K). Hot extremes go red → maroon → rose-grey "
        "→ white instead of wrapping back to purple."
    ),
    notes=(
        "Inspired by the classic Dutch/European weather-map scale (e.g. "
        "Weerplaza) and the NWS temperature palette. Between -22 and 42 °C the "
        "hues follow that tradition: white/lavender at -22, purple, navy around "
        "-10, bright blue just below freezing, dark green just above, yellow "
        "near 19, orange 23-26, red near 30 and dark red in the upper 30s. "
        "Greens are emerald rather than lime so that, for red-green colour-"
        "blind readers, 10-15 °C never looks like 22-28 °C. Above ~40 °C "
        "the scale desaturates to rose-grey and white, so record heat can "
        "never be confused with -15 °C. Below -22 °C it continues into "
        "blue-greys for polar use."
    ),
    stops=[
        (-60, J(38, 10, 268)),
        (-45, J(57, 9, 268)),
        (-30, J(79, 6, 272)),
        (-22, J(95, 2, 300)),
        (-20.5, J(82, 15, 330)),
        (-18.5, J(61, 28, 334)),
        (-16.5, J(42, 32, 345)),
        (-14.5, J(31, 31, 333)),
        (-12.5, J(22, 30, 295)),
        (-10.5, J(17, 31, 265)),
        (-7.5, J(24, 32, 259)),
        (-5, J(34, 34, 257)),
        (-2.5, J(47, 34, 254)),
        (0, J(58, 33, 250)),
        (0, J(41, 23, 158)),
        (2, J(47, 26, 158)),
        (4, J(52, 30, 160)),
        (7, J(60, 33, 158)),
        (10, J(68, 36, 156)),
        (13, J(76, 37, 153)),
        (15, J(82, 37, 148)),
        (16.5, J(87, 37, 135)),
        (18, J(92, 37, 115)),
        (19, J(95, 38, 104)),
        (20.5, J(90, 38, 90)),
        (22, J(84, 38, 78)),
        (24, J(77, 38, 64)),
        (26, J(70, 39, 52)),
        (28, J(64, 42, 42)),
        (30, J(58, 45, 34)),
        (33, J(48, 41, 32)),
        (36, J(38, 37, 31)),
        (39, J(30, 31, 29)),
        (42, J(30, 18, 15)),
        (46, J(44, 12, 340)),
        (51, J(62, 8, 345)),
        (56, J(80, 5, 350)),
        (60, J(90, 4, 350)),
    ],
    levels=list(range(-20, 42, 2)),
    display=(-25, 45),
    min_sep=8.0,
)

# --------------------------------------------------------------------------- #
# Radar & precipitation
# --------------------------------------------------------------------------- #
_REFL_STOPS = [
    # weak / clear-air echoes: cool greys
    (-30, J(82, 3, 250)),
    (5, J(66, 5, 250)),
    # 5-20 dBZ: very light precipitation, drizzle, light snow: cyan → blue
    (5, J(88, 22, 212)),
    (12.5, J(70, 30, 235)),
    (20, J(50, 34, 258)),
    # 20-35 dBZ: light to moderate rain: light → dark green
    (20, J(87, 32, 148)),
    (27.5, J(66, 34, 154)),
    (35, J(43, 27, 162)),
    # 35-50 dBZ: moderate to heavy rain / convection: yellow → orange
    (35, J(95, 38, 104)),
    (42.5, J(82, 38, 76)),
    (50, J(67, 40, 50)),
    # 50-65 dBZ: very heavy rain, possible hail: red → dark red
    (50, J(57, 46, 33)),
    (57.5, J(44, 41, 31)),
    (65, J(31, 33, 29)),
    # 65-75 dBZ: hail: magenta → dark purple
    (65, J(58, 40, 350)),
    (70, J(45, 36, 335)),
    (75, J(32, 32, 318)),
    # >= 75 dBZ: large hail / extreme: white
    (75, J(86, 8, 330)),
    (80, J(98, 1, 0)),
]

_add(
    "reflectivity",
    kind="anchored",
    category="Radar & precipitation",
    title="Radar reflectivity",
    quantity="reflectivity",
    units="dBZ",
    scale="linear",
    description=(
        "NWSRef-inspired radar reflectivity: grey, cyan-blue, green, yellow-"
        "orange, red, magenta and white bands with hard breaks at 5, 20, 35, "
        "50, 65 and 75 dBZ, redesigned to stay readable with red-green CVD."
    ),
    notes=(
        "Keeps the familiar NWS reflectivity sequence (blue for very light "
        "precipitation, green for light-moderate rain, yellow/orange for "
        "moderate-heavy, red for very heavy, magenta for hail, white for the "
        "extreme) but every band runs light → dark so intensity can be read "
        "from lightness alone. Greens lean towards emerald and the hail band "
        "is magenta-purple rather than bright violet, so that dark green "
        "(30–35 dBZ) is not confused with red (50–60 dBZ) and the hail band "
        "is not confused with the drizzle band by deuteranopes and protanopes "
        "(see Sherman et al., 2024, BAMS, doi:10.1175/BAMS-D-23-0056.1)."
    ),
    stops=_REFL_STOPS,
    levels=list(range(5, 80, 5)),
    display=(-10, 75),
    min_sep=15.0,
)

_add(
    "rain_rate",
    kind="anchored",
    category="Radar & precipitation",
    title="Rain rate",
    quantity="precipitation_rate",
    units="mm/h",
    scale="log",
    derived_from=dict(name="reflectivity", a=200.0, b=1.6),
    domain=(0.1, 500.0),
    description=(
        "Rain intensity with exactly the colours of ``reflectivity`` under the "
        "Marshall-Palmer relation Z = 200 R^1.6: the same colour means the "
        "same rain on a radar image and on a rain-rate map."
    ),
    notes=(
        "Breaks therefore fall at 0.65, 5.6, 48.6 and 421 mm/h (20, 35, 50 and "
        "65 dBZ). Log-scaled: equal ratios of rain rate are equal steps. "
        "Values <= 0 are masked (drawn in the 'bad' colour, transparent by "
        "default), which is what you want for 'no rain'."
    ),
    levels=[0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500],
    display=(0.1, 200),
    min_sep=0.9,
    snap_breaks=False,
)

_add(
    "precipitation",
    kind="anchored",
    category="Radar & precipitation",
    title="Precipitation amount",
    quantity="precipitation_amount",
    units="mm",
    scale="log",
    description=(
        "Accumulated precipitation (hourly to annual totals), log-scaled from "
        "0.1 to 1000 mm: pale green → green → teal → blue → purple → plum."
    ),
    notes=(
        "Lightness decreases monotonically, so totals can be ranked by "
        "lightness alone under any form of CVD or in greyscale print. The hue "
        "sequence follows the NWS QPF tradition (greens for small totals, "
        "blues and purples for large ones)."
    ),
    stops=[
        (0.1, J(97, 6, 115)),
        (0.5, J(91, 18, 128)),
        (2, J(82, 28, 145)),
        (5, J(72, 33, 155)),
        (10, J(63, 31, 172)),
        (20, J(55, 30, 205)),
        (50, J(45, 33, 250)),
        (100, J(37, 33, 282)),
        (200, J(31, 33, 312)),
        (500, J(24, 30, 338)),
        (1000, J(17, 22, 350)),
    ],
    levels=[0.1, 0.5, 1, 2, 5, 10, 15, 20, 30, 50, 75, 100, 150, 200, 300, 500],
    display=(0.1, 500),
    min_sep=0.6,
)

_add(
    "snow_depth",
    kind="anchored",
    category="Radar & precipitation",
    title="Snow depth / snowfall",
    quantity="precipitation_amount",
    units="cm",
    scale="log",
    description=(
        "Snow depth or snowfall, log-scaled from 1 to 500 cm: white → ice blue "
        "→ blue → indigo → purple → plum."
    ),
    notes="Monotonic lightness; cool hues keep it visually distinct from rain maps.",
    stops=[
        (1, J(97, 3, 240)),
        (3, J(90, 10, 225)),
        (10, J(79, 21, 230)),
        (25, J(66, 29, 242)),
        (50, J(54, 33, 258)),
        (100, J(44, 34, 282)),
        (200, J(35, 34, 312)),
        (500, J(27, 32, 342)),
    ],
    levels=[1, 2, 5, 10, 15, 20, 30, 50, 75, 100, 150, 200, 300, 500],
    display=(1, 300),
    min_sep=0.6,
)

# --------------------------------------------------------------------------- #
# Moisture
# --------------------------------------------------------------------------- #
_add(
    "relative_humidity",
    kind="anchored",
    category="Moisture",
    title="Relative humidity",
    quantity="fraction_percent",
    units="%",
    scale="linear",
    description=(
        "Relative humidity 0-100 %: dark brown (dry) → tan → cream (~60 %) "
        "→ teal → deep blue (saturated)."
    ),
    notes=(
        "Brown and teal/blue differ on the blue-yellow axis, which survives "
        "red-green CVD. The neutral point sits at 60 % rather than 50 % so "
        "that the 70-100 % range relevant for cloud and fog gets more colours."
    ),
    stops=[
        (0, J(30, 18, 55)),
        (20, J(50, 25, 65)),
        (40, J(74, 22, 78)),
        (60, J(96, 4, 100)),
        (75, J(83, 19, 178)),
        (90, J(62, 28, 195)),
        (100, J(40, 33, 245)),
    ],
    levels=list(range(0, 101, 10)),
    display=(0, 100),
    min_sep=25.0,
)


_add(
    "dewpoint",
    kind="anchored",
    category="Moisture",
    title="Dew point",
    quantity="temperature",
    units="degC",
    scale="linear",
    description=(
        "Dew point from -30 to 32 °C: sand (dry) → green (humid, ~10-15 "
        "°C) → teal → blue → purple (oppressive, >24 °C)."
    ),
    notes=(
        "Monotonic lightness. Greens start around 8 °C, teal around 18 °C "
        "(muggy), blue above 21 °C and purple above 24 °C."
    ),
    stops=[
        (-30, J(97, 4, 85)),
        (-15, J(89, 14, 78)),
        (0, J(80, 24, 80)),
        (8, J(70, 29, 118)),
        (12, J(62, 33, 150)),
        (16, J(55, 32, 166)),
        (19, J(49, 30, 192)),
        (22, J(42, 31, 236)),
        (25, J(35, 33, 275)),
        (28, J(28, 33, 308)),
        (32, J(21, 28, 335)),
    ],
    levels=list(range(-20, 31, 2)),
    display=(-20, 30),
    min_sep=10.0,
)

_add(
    "precipitable_water",
    kind="anchored",
    category="Moisture",
    title="Precipitable water",
    quantity="precipitation_amount",
    units="mm",
    scale="linear",
    description=(
        "Total-column precipitable water 0-80 mm: sand → green → teal → "
        "blue → purple. Atmospheric rivers (> 30-40 mm) stand out in "
        "blue/purple."
    ),
    notes="Same palette family as ``dewpoint``; monotonic lightness.",
    stops=[
        (0, J(97, 3, 85)),
        (5, J(90, 12, 80)),
        (10, J(83, 20, 82)),
        (15, J(76, 26, 110)),
        (20, J(69, 31, 145)),
        (25, J(62, 32, 160)),
        (30, J(56, 30, 180)),
        (40, J(48, 31, 220)),
        (50, J(40, 33, 262)),
        (60, J(33, 33, 300)),
        (70, J(27, 31, 325)),
        (80, J(21, 26, 340)),
    ],
    levels=list(range(0, 81, 5)),
    display=(0, 70),
    min_sep=15.0,
)

# --------------------------------------------------------------------------- #
# Dynamics & convection
# --------------------------------------------------------------------------- #
_add(
    "potential_vorticity",
    kind="anchored",
    category="Dynamics & convection",
    title="Potential vorticity",
    quantity="potential_vorticity",
    units="PVU",
    scale="linear",
    description=(
        "Potential vorticity with a hard break at the 2-PVU dynamical "
        "tropopause: tropospheric values white → pale orange, stratospheric "
        "air light blue → navy → purple; negative PV in teal."
    ),
    notes=(
        "Meant for PV on isentropic surfaces (e.g. 320 K) or pressure levels. "
        "The 2-PVU break makes stratospheric intrusions, PV streamers and cut-"
        "offs pop out. For the Southern Hemisphere plot -PV (or |PV|)."
    ),
    stops=[
        (-2, J(50, 25, 195)),
        (-1, J(75, 16, 195)),
        (0, J(98, 1, 90)),
        (1, J(93, 14, 90)),
        (2, J(82, 28, 68)),
        (2, J(80, 20, 238)),
        (4, J(63, 30, 252)),
        (6, J(48, 33, 266)),
        (8, J(36, 33, 290)),
        (10, J(25, 30, 318)),
    ],
    levels=[-2, -1, -0.5, 0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7, 8, 10],
    display=(-1, 10),
    min_sep=2.5,
)

_add(
    "cape",
    kind="anchored",
    category="Dynamics & convection",
    title="CAPE",
    quantity="specific_energy",
    units="J/kg",
    scale="linear",
    description=(
        "Convective available potential energy 0-6000 J/kg: white → yellow → "
        "orange → red → crimson → purple."
    ),
    notes=(
        "Monotonic lightness ('more is darker'). Also a good general-purpose "
        "'heat' sequential map for any non-negative quantity."
    ),
    stops=[
        (0, J(98, 1, 100)),
        (250, J(94, 16, 100)),
        (1000, J(85, 32, 85)),
        (2000, J(72, 38, 60)),
        (3000, J(58, 44, 36)),
        (4000, J(46, 40, 22)),
        (5000, J(35, 34, 352)),
        (6000, J(25, 30, 322)),
    ],
    levels=[0, 100, 250, 500, 750, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000],
    display=(0, 5000),
    min_sep=1500.0,
)

# --------------------------------------------------------------------------- #
# Wind, cloud & radiation
# --------------------------------------------------------------------------- #
_add(
    "wind_speed",
    kind="anchored",
    category="Wind, cloud & radiation",
    title="Wind speed",
    quantity="speed",
    units="m/s",
    scale="linear",
    description=(
        "Wind speed 0-60 m/s: white → cyan → blue (gale, 17 m/s) → purple "
        "(storm, 25 m/s) → magenta-red (hurricane force, 33 m/s) → brown."
    ),
    notes=(
        "Monotonic lightness. Hue families line up with the Beaufort scale; "
        "use ``cmclimate.levels.beaufort()`` for Beaufort class boundaries in "
        "any unit."
    ),
    stops=[
        (0, J(97, 2, 220)),
        (5, J(88, 15, 205)),
        (10, J(78, 25, 195)),
        (15, J(68, 31, 222)),
        (20, J(58, 34, 255)),
        (25, J(50, 34, 288)),
        (33, J(43, 37, 335)),
        (40, J(38, 40, 15)),
        (50, J(29, 34, 30)),
        (60, J(20, 24, 40)),
    ],
    levels=[0, 2, 4, 6, 8, 10, 12, 14, 17, 20, 24, 28, 33, 40, 50, 60],
    display=(0, 50),
    min_sep=12.0,
)

_add(
    "cloud_cover",
    kind="anchored",
    category="Wind, cloud & radiation",
    title="Cloud cover",
    quantity="fraction_percent",
    units="%",
    scale="linear",
    description="Cloud fraction 0-100 %: sky blue (clear) → grey-blue → white (overcast).",
    notes="Also accepts units='okta' (0-8) and units='1' (fraction 0-1).",
    stops=[
        (0, J(48, 30, 255)),
        (50, J(72, 12, 250)),
        (100, J(97, 1, 250)),
    ],
    levels=list(range(0, 101, 10)),
    display=(0, 100),
    min_sep=25.0,
)

_add(
    "uv_index",
    kind="anchored",
    category="Wind, cloud & radiation",
    title="UV index",
    quantity="dimensionless",
    units="1",
    scale="linear",
    description=(
        "UV index with the WHO categories as hard breaks (low 0-2, moderate "
        "3-5, high 6-7, very high 8-10, extreme 11+), in the WHO hue order "
        "green, yellow, orange, red, violet."
    ),
    notes=(
        "Breaks are at 2.5, 5.5, 7.5 and 10.5 so that rounded index values "
        "fall in the right category. Unlike the official WHO swatches, the "
        "green is emerald and darker than the yellow/orange, and the red is "
        "darker still, so the categories stay distinct with red-green CVD."
    ),
    stops=[
        (0, J(72, 28, 160)),
        (2.5, J(52, 30, 158)),
        (2.5, J(95, 38, 104)),
        (5.5, J(86, 38, 85)),
        (5.5, J(74, 38, 60)),
        (7.5, J(66, 40, 48)),
        (7.5, J(56, 46, 32)),
        (10.5, J(40, 40, 28)),
        (10.5, J(48, 34, 312)),
        (14, J(28, 30, 300)),
    ],
    levels=[x + 0.5 for x in range(14)],  # one class per integer index value
    display=(0, 14),
    min_sep=3.0,
)

# --------------------------------------------------------------------------- #
# Generic diverging maps
# --------------------------------------------------------------------------- #
_add(
    "temp_anomaly",
    kind="diverging",
    category="Anomalies & differences",
    title="Temperature anomaly",
    description=(
        "Blue - white - red diverging map for temperature (or any 'cold/warm') "
        "anomalies; perceptually uniform with symmetric lightness."
    ),
    notes="Use with a symmetric range, e.g. ``norm=matplotlib.colors.CenteredNorm()``.",
    stops=[
        (0.00, J(20, 28, 272)),
        (0.15, J(36, 36, 264)),
        (0.30, J(56, 34, 254)),
        (0.42, J(78, 20, 245)),
        (0.50, J(97, 1, 90)),
        (0.58, J(80, 19, 45)),
        (0.70, J(59, 38, 36)),
        (0.85, J(38, 40, 30)),
        (1.00, J(21, 28, 25)),
    ],
    min_sep=0.25,
)

_add(
    "precip_anomaly",
    kind="diverging",
    category="Anomalies & differences",
    title="Precipitation anomaly",
    description=(
        "Brown - white - teal diverging map for dry/wet anomalies "
        "(precipitation, soil moisture, SPI/SPEI drought indices)."
    ),
    notes=(
        "Brown and teal sit on opposite ends of the blue-yellow axis, so dry "
        "and wet stay distinct with red-green CVD. See "
        "``cmclimate.levels.spi`` for standard drought-index classes."
    ),
    stops=[
        (0.00, J(22, 20, 58)),
        (0.15, J(37, 27, 63)),
        (0.30, J(57, 28, 72)),
        (0.42, J(79, 17, 82)),
        (0.50, J(97, 1, 100)),
        (0.58, J(80, 17, 182)),
        (0.70, J(59, 27, 188)),
        (0.85, J(39, 26, 200)),
        (1.00, J(22, 21, 215)),
    ],
    min_sep=0.25,
)

_add(
    "velocity",
    kind="diverging",
    category="Anomalies & differences",
    title="Doppler velocity",
    description=(
        "Radar radial velocity: sea-green/aqua for inbound (negative), "
        "red/orange for outbound (positive), dark grey at the zero isodop, "
        "bright at the extremes (so Nyquist folding is obvious)."
    ),
    notes=(
        "Keeps the NWS 'green = towards, red = away' convention but uses a "
        "blue-leaning green and an orange-leaning red, which differ on the "
        "blue-yellow axis and so remain distinct for red-green CVD. Also a "
        "good map for vertical velocity, divergence or any signed quantity "
        "where *magnitude* should stand out."
    ),
    stops=[
        (0.00, J(92, 20, 195)),
        (0.20, J(75, 30, 182)),
        (0.40, J(52, 26, 172)),
        (0.46, J(38, 17, 172)),
        (0.50, J(30, 2, 250)),
        (0.54, J(37, 20, 25)),
        (0.60, J(50, 34, 30)),
        (0.80, J(72, 38, 52)),
        (1.00, J(92, 30, 90)),
    ],
    min_sep=0.25,
)
