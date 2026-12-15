cmclimate
=========

**Colour-vision-friendly colormaps for weather and climate — anchored to physical values.**

`cmocean <https://matplotlib.org/cmocean/>`_ gives oceanographers a beautiful,
perceptually sound set of colormaps. cmclimate aims to do the same for
meteorology and climate science: temperature, radar reflectivity, rain rate,
precipitation totals, humidity, dew point, precipitable water, potential
vorticity, CAPE, wind, cloud, UV index and anomalies.

.. image:: gallery/img/hero.png
   :alt: Temperature and radar reflectivity examples

Two ideas set it apart:

**Anchored colours.** Weather-service maps tie colours to *values*: on a good
temperature map the switch from blue to green happens at exactly 0 °C, whatever
the plotted range; on a radar image 35 dBZ is always where green turns yellow.
cmclimate's :doc:`anchored colormaps <anchored>` do exactly that, in any unit
(°C, K, °F; m/s, kt; mm/h, in/h, …), for continuous and stepped maps alike.

**Readable by everyone.** About 1 in 12 men and 1 in 200 women have a colour
vision deficiency (CVD). Classic weather palettes — rainbow temperature scales,
the NWS radar table — put greens and reds of equal lightness side by side,
which many of them cannot tell apart. Every cmclimate map is designed in
CAM02-UCS and :doc:`checked automatically <design>` so that clearly different
values stay clearly different under deuteranopia and protanopia.

.. code-block:: python

   import cmclimate as cmc

   # blue|green at exactly 0 °C, for any range ...
   cmap, norm = cmc.cm.temperature.continuous(-10, 35)
   ax.pcolormesh(lon, lat, t2m, cmap=cmap, norm=norm)

   # ... in any unit, stepped like a weather-service map
   cn = cmc.cm.temperature.discrete(step=5, vmin=0, vmax=100, units="degF")
   ax.contourf(lon, lat, t2m_f, levels=cn.levels, extend="both", **cn.kwargs)

   # generic maps work like any matplotlib colormap
   ax.pcolormesh(lon, lat, anomaly, cmap="cmc.temp_anomaly", vmin=-4, vmax=4)

.. image:: gallery/img/overview.png
   :alt: All cmclimate colormaps

.. toctree::
   :maxdepth: 2
   :caption: User guide

   installation
   quickstart
   anchored
   gallery/index
   design

.. toctree::
   :maxdepth: 2
   :caption: Reference

   api
   contributing
   changelog
