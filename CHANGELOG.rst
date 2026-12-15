Changelog
=========

0.1.0 (unreleased)
------------------

First release.

* 13 anchored colormaps: ``temperature``, ``reflectivity``, ``rain_rate``,
  ``precipitation``, ``snow_depth``, ``relative_humidity``, ``dewpoint``,
  ``precipitable_water``, ``potential_vorticity``, ``cape``, ``wind_speed``,
  ``cloud_cover``, ``uv_index``.
* 3 generic diverging colormaps: ``temp_anomaly``, ``precip_anomaly``,
  ``velocity``.
* ``AnchoredColormap.continuous()`` / ``.discrete()`` with exact hard breaks
  for any range and unit; ``AnchoredNorm``.
* Unit conversion for temperature, precipitation, speed, fraction, PV, energy.
* Standard levels: Beaufort, Saffir–Simpson, SPI, rain intensity.
* Tools: CVD simulation, lightness, CVD report, GMT ``.cpt`` export.
* Design pipeline (``design/``) with automated CVD checks.
