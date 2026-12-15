Design principles
=================

Every map in cmclimate is designed in the perceptually uniform colour space
CAM02-UCS (the space behind viscm, cmocean and matplotlib's viridis) and checked
automatically when the colour tables are built.

1. Keep the conventions people already read
-------------------------------------------

Meteorologists and the public have decades of experience with certain colour
sequences — blue/purple for cold, green for mild, yellow-orange-red for warm;
cyan-green-yellow-red-magenta for radar echoes; brown for dry and blue-green for
wet. cmclimate keeps those *hue families* and their meaning, and changes the
details that make them hard to read.

2. Make lightness carry the signal
----------------------------------

Lightness is the one colour attribute that survives every type of colour vision
deficiency, greyscale printing and bad projectors. Sequential maps
(``precipitation``, ``cape``, ``wind_speed``, ``dewpoint``…) get darker
monotonically as values increase. Banded maps (``reflectivity``,
``uv_index``) run light → dark *within* every band, so intensity can be read
inside a band even when its hue is not recognised.

3. Separate look-alikes on the blue–yellow axis
-----------------------------------------------

For the common red-green deficiencies (deuteranopia, protanopia and their
milder anomalous forms), every hue between red (≈30°) and lime (≈135°) collapses
into the same yellowish colour — only lightness and the blue–yellow component
b′ remain. Two colours that must not be confused therefore need different
lightness *or* a different b′. In practice that means:

* greens that sit next to oranges/reds in value are **emerald** (hue ≥ 150°,
  with a hint of blue) rather than lime, e.g. 10–15 °C in ``temperature`` and
  the 20–35 dBZ band of ``reflectivity``;
* magenta/purple bands are kept **darker** than the blues they could be
  mistaken for (the hail band of ``reflectivity``, cold purples in
  ``temperature``);
* diverging maps pair hues from opposite ends of the blue–yellow axis
  (blue/red, brown/teal, sea-green/orange).

4. No wrap-around
-----------------

A palette must never come back to colours it already used. Many classic
temperature scales end in purple — the same purple they use for −15 °C. In
cmclimate's ``temperature`` extreme heat goes red → maroon → rose-grey → white
instead, and the cold end continues into blue-greys.

5. Hard breaks where meaning changes
------------------------------------

Thresholds are drawn as colour discontinuities at exact values: 0 °C, the
NWS reflectivity bands (5, 20, 35, 50, 65, 75 dBZ), the 2-PVU dynamical
tropopause, the WHO UV categories. See :doc:`anchored`.

How the checks work
-------------------

For every map, ``design/build.py`` samples ~400 colours over the recommended
display range and computes the CAM02-UCS colour difference ΔE between *every
pair of values that are far apart* (at least a map-specific separation such as
8 °C, 15 dBZ or a factor 4 in rain amount). This is done with normal vision and
with simulated deuteranopia, protanopia and tritanopia (Machado et al., 2009
model at full severity, via colorspacious). The smallest ΔE found is the
"worst-case confusion" of the map: ΔE < 3 means two quite different values can
look identical; ΔE ≥ 7–10 means they remain clearly distinct. The test suite
fails if any map drops below 7 for normal vision, deuteranopia or protanopia.

.. include:: gallery/quality_table.rst

The two rows in italics are references, evaluated the same way: the classic
NWS reflectivity table and matplotlib's ``jet`` used as a temperature scale.
Both contain pairs of very different values (e.g. 30 and 55 dBZ) whose colours
differ by only ΔE ≈ 3–5 for colour-blind readers — close to indistinguishable
in a real map. Every cmclimate map stays at 7 or above.

Tritanopia (blue–yellow deficiency, ~0.01 % of people) is reported but not
enforced: the blue|green and yellow|white distinctions that weather maps rely
on are inherently hard for tritanopes.

Radar: classic NWS table vs cmclimate
-------------------------------------

The classic table puts bright green (20–25 dBZ), dark green (30–35 dBZ),
yellow and red side by side at similar lightness. With red-green CVD the
stratiform rain and the convective cores merge into one olive mass:

.. image:: gallery/img/compare_radar.png
   :alt: NWS reflectivity vs cmclimate reflectivity under CVD

This follows the analysis of Sherman et al. (2024), *Effective Visualization of
Radar Data for Users Impacted by Color Vision Deficiency*, BAMS,
`doi:10.1175/BAMS-D-23-0056.1 <https://doi.org/10.1175/BAMS-D-23-0056.1>`_,
whose recommended maps live in
`cmweather <https://github.com/openradar/cmweather>`_. cmclimate's
``reflectivity`` is a complementary take: it keeps the NWS band structure and
hard breaks that many forecasters prefer, and fixes the lightness and hue
problems within that structure.

Temperature: rainbow vs cmclimate
---------------------------------

Rainbow scales such as ``jet`` lose the freezing line and the mild-vs-hot
distinction for colour-blind readers. ``temperature`` keeps a sharp edge at
0 °C (black contour) under every simulation:

.. image:: gallery/img/compare_temperature.png
   :alt: jet vs cmclimate temperature under CVD

Limitations
-----------

* CVD simulations are models. They are good at predicting which colours
  collapse, less good at predicting exactly how a given person sees them.
  Feedback from colour-blind users is very welcome.
* Weather-map conventions are deliberately multi-hue, so these maps are not
  perceptually *uniform* in the strict sense of viridis or cmocean — they trade
  some uniformity for familiarity and for breaks at meaningful values. If you
  need strict uniformity for quantitative analysis, use the generic diverging
  maps or cmocean/viridis.
* ``temperature`` spans the same hues as the classic scales between −22 °C
  and 42 °C, which makes it excellent for mid-latitude surface maps; for upper-
  air temperatures (e.g. 500 hPa) most of the field would be one hue family —
  use ``continuous()`` with a narrow range or a generic map there.
