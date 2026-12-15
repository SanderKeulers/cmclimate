Quick start
===========

.. code-block:: python

   import cmclimate as cmc

Importing cmclimate registers every map with matplotlib as ``"cmc.<name>"``
(and ``"cmc.<name>_r"`` reversed). The objects themselves live in
:mod:`cmclimate.cm`: ``cmc.cm.temperature``, ``cmc.cm.temp_anomaly``, …
``cmc.names`` lists them all.

Generic maps
------------

The diverging maps (``temp_anomaly``, ``precip_anomaly``, ``velocity``) are
ordinary colormaps — use them like viridis or cmocean:

.. plot::

   x, y = np.meshgrid(np.linspace(-3, 3, 200), np.linspace(-2, 2, 140))
   anomaly = 2.5 * np.sin(x) * np.cos(1.3 * y) + 0.6 * x

   fig, ax = plt.subplots(figsize=(6, 3), layout="constrained")
   m = ax.pcolormesh(x, y, anomaly, cmap="cmc.temp_anomaly", vmin=-4, vmax=4)
   fig.colorbar(m, ax=ax, extend="both", label="K")

``continuous()`` makes the range symmetric around zero (or ``center``), and
``discrete()`` gives a stepped version:

.. code-block:: python

   cmap, norm = cmc.cm.precip_anomaly.continuous(data.min(), data.max())
   cn = cmc.cm.precip_anomaly.discrete(cmc.levels.spi())   # SPI drought classes

Anchored maps
-------------

Anchored maps tie colours to physical values. Ask them for a ``(cmap, norm)``
pair for the range (and unit) you want to plot:

.. plot::

   y, x = np.mgrid[0:1:200j, 0:1.6:320j]
   t = -14 + 44 * y + 5 * np.sin(6 * x) * np.cos(3 * y)

   fig, axs = plt.subplots(1, 2, figsize=(10, 3.3), layout="constrained")

   cmap, norm = cmc.cm.temperature.continuous(-15, 35)
   m = axs[0].pcolormesh(x, y, t, cmap=cmap, norm=norm)
   fig.colorbar(m, ax=axs[0], extend="both", label="°C")

   cn = cmc.cm.temperature.discrete(step=2, vmin=-14, vmax=32)
   m = axs[1].contourf(x, y, t, levels=cn.levels, extend="both", **cn.kwargs)
   fig.colorbar(m, ax=axs[1], label="°C", ticks=cn.levels[::2])
   for ax in axs:
       ax.contour(x, y, t, levels=[0], colors="k", linewidths=0.7)

Both return a :class:`~cmclimate.ColormapNorm`, a named tuple ``(cmap, norm)``
that can be unpacked or splatted with ``**cn.kwargs``.

* :meth:`~cmclimate.AnchoredColormap.continuous` — smooth colours for
  ``vmin``..``vmax`` (default: the map's display range).
* :meth:`~cmclimate.AnchoredColormap.discrete` — one colour per interval.
  Give ``levels=[...]``, or ``step`` (with ``vmin``/``vmax``), or nothing for
  the recommended levels. Hard breaks (0 °C) are inserted automatically if your
  levels would straddle them.

Other units
~~~~~~~~~~~

Pass ``units=`` with the units of *your data*; the colours stay attached to the
same physical values:

.. code-block:: python

   cmap, norm = cmc.cm.temperature.continuous(250, 310, units="K")
   cmap, norm = cmc.cm.temperature.continuous(0, 110, units="degF")
   cn = cmc.cm.wind_speed.discrete(cmc.levels.beaufort("kt"), units="kt")
   cmap, norm = cmc.cm.rain_rate.continuous(0.01, 4, units="in/h")

See :mod:`cmclimate.units` for the units that are understood.

Radar and rain
~~~~~~~~~~~~~~

``reflectivity`` follows the familiar NWS colour sequence with hard breaks at
5, 20, 35, 50, 65 and 75 dBZ. ``rain_rate`` uses the *same colours* translated
to mm/h with the Marshall–Palmer relation, on a log scale; values ≤ 0 are
masked (transparent), which is what you want for "no rain":

.. plot::

   rng = np.random.default_rng(1)
   y, x = np.mgrid[0:1:200j, 0:1.5:300j]
   dbz = -5 + 38 * np.exp(-((y - 0.5 - 0.2 * np.sin(3 * x)) ** 2) / 0.03)
   for cx, cy, a in [(0.4, 0.62, 66), (0.8, 0.42, 58), (1.15, 0.55, 72)]:
       dbz = np.maximum(dbz, a * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / 0.003))
   dbz = np.ma.masked_less(dbz, 0)
   rain = (10 ** (dbz / 10) / 200) ** (1 / 1.6)

   fig, axs = plt.subplots(1, 2, figsize=(10, 3.3), layout="constrained")
   cmap, norm = cmc.cm.reflectivity.continuous(-10, 75)
   m = axs[0].pcolormesh(x, y, dbz, cmap=cmap, norm=norm)
   fig.colorbar(m, ax=axs[0], label="dBZ")
   cmap, norm = cmc.cm.rain_rate.continuous(0.1, 200)
   m = axs[1].pcolormesh(x, y, rain, cmap=cmap, norm=norm)
   fig.colorbar(m, ax=axs[1], label="mm/h")

xarray, cartopy & friends
-------------------------

Anything that accepts ``cmap=`` and ``norm=`` works:

.. code-block:: python

   cn = cmc.cm.temperature.discrete(step=2, vmin=-20, vmax=40, units="K")
   ds.t2m.plot(**cn.kwargs)                                     # xarray

   ax = plt.axes(projection=ccrs.PlateCarree())                 # cartopy
   ax.pcolormesh(lon, lat, t2m, transform=ccrs.PlateCarree(), **cn.kwargs)

With matplotlib ≥ 3.10 you can also pass a colorizer:
``ax.imshow(t, colorizer=cn.colorizer())``.

.. important::

   ``cmap=cmc.cm.temperature`` *without* a norm still works but the colours
   then follow your data range — 0 °C will not be the blue|green break unless
   you also pass ``norm=cmc.cm.temperature.norm()`` (the map's full range) or
   use ``continuous()``/``discrete()``.

Exact colours
-------------

.. code-block:: python

   >>> cmc.cm.temperature.colors_at([-0.1, 0.0, 19.0])         # RGBA
   >>> cmc.cm.temperature.colors_at([273.15], units="K")
   >>> print(cmc.cm.temperature.describe())

Checking a map for colour blindness
-----------------------------------

With ``colorspacious`` installed (``pip install "cmclimate[tools]"``):

.. code-block:: python

   from cmclimate import tools, plots

   tools.simulate_cvd("cmc.temperature", "deuteranomaly")   # a ListedColormap
   tools.cvd_report("jet")                                  # worst-case ΔE per vision type
   plots.cvd_strips("reflectivity")                         # figure
