Anchored colormaps
==================

Why anchor colours?
-------------------

Most scientific colormaps are *relative*: the first colour goes to ``vmin`` and
the last to ``vmax``, whatever they are. That is ideal for exploring data, but
it is not how operational weather maps work. A Dutch, German or American
temperature map uses the same colour for 20 °C in April as in August, and the
switch from blue to green sits exactly at the freezing point. Radar images do
the same: 35 dBZ is the edge of the yellow band on every radar, everywhere.

Fixed colours mean readers can read values from a map without studying the
legend, compare maps from different days, and see thresholds (freezing,
convective cores, the 2-PVU tropopause) as edges.

How it works
------------

An :class:`~cmclimate.AnchoredColormap` stores its palette as segments in
physical units (e.g. −60…0 °C and 0…60 °C for ``temperature``). A *hard break*
is the boundary between two segments: the colour jumps there.

When you ask for a plotting range, cmclimate builds a lookup table that covers
exactly that range and an :class:`~cmclimate.AnchoredNorm` that maps every
break *exactly* onto the edge between two lookup-table entries. With a plain
:class:`~matplotlib.colors.Normalize` the break would fall somewhere inside a
table entry and values just above or below it could get the wrong colour; the
anchored norm moves the break onto the nearest edge (a distortion of at most
half an entry, i.e. 0.05 % of the range) so that −0.0001 °C is blue and
+0.0000 °C is green for *any* ``vmin``, ``vmax`` and unit.

.. code-block:: python

   >>> cmap, norm = cmc.cm.temperature.continuous(-22.3, 41.7)
   >>> cmap(norm([-1e-4, 0.0]))[:, :3]       # blue, then green
   array([[0.164, 0.536, 0.948],
          [0.   , 0.428, 0.267]])

The colours outside ``vmin``..``vmax`` are anchored too: the *under* colour of
``temperature.continuous(0, 30)`` is the blue just below 0 °C, so
``colorbar(extend="both")`` shows meaningful triangles.

Continuous or discrete
----------------------

:meth:`~cmclimate.AnchoredColormap.continuous`
    returns a smooth colormap and an :class:`~cmclimate.AnchoredNorm`.

:meth:`~cmclimate.AnchoredColormap.discrete`
    returns a stepped colormap and a :class:`~matplotlib.colors.BoundaryNorm`.
    Each interval gets the anchored colour of its mid-point (the geometric
    mid-point on log-scaled maps). Breaks that fall inside an interval are
    inserted as extra levels (``snap_breaks=True``) so no interval mixes the
    two sides of a break; ``rain_rate`` turns this off by default because its
    breaks fall on round *dBZ* values rather than round mm/h values.

Units
-----

Every anchored map belongs to a quantity family; ``units=`` accepts any unit
of that family and converts the anchoring with it:

=====================  =========================================================
Quantity               Units
=====================  =========================================================
temperature            ``degC`` (``°C``, ``C``, ``celsius``), ``K``, ``degF``
precipitation rate     ``mm/h``, ``mm/day``, ``in/h``, ``kg m-2 s-1``
precipitation amount   ``mm``, ``cm``, ``m``, ``in``, ``kg m-2``
speed                  ``m/s``, ``km/h``, ``kt``, ``mph``
fraction / percent     ``%``, ``1`` (fraction), ``okta``
potential vorticity    ``PVU``, ``K m2 kg-1 s-1``
energy                 ``J/kg``
reflectivity           ``dBZ``
=====================  =========================================================

Log-scaled maps
---------------

``rain_rate``, ``precipitation`` and ``snow_depth`` are anchored on a
logarithmic axis: equal *ratios* get equal colour steps. Their norm behaves like
:class:`~matplotlib.colors.LogNorm` (non-positive values are masked) and
colorbars automatically get a log axis.

Using the full map directly
---------------------------

``cmc.cm.temperature`` itself is a matplotlib colormap covering the map's whole
domain (−60…60 °C). Combined with its own norm it is anchored too:

.. code-block:: python

   ax.pcolormesh(x, y, t, cmap=cmc.cm.temperature, norm=cmc.cm.temperature.norm())
   ax.pcolormesh(x, y, t, cmap="cmc.temperature", vmin=-60, vmax=60)   # equivalent

but in practice ``continuous()`` with your own range gives far more colour
resolution.
