Contributing & adding colormaps
===============================

Contributions are very welcome — especially new weather/climate quantities and
feedback from colour-blind users.

Where the colours come from
---------------------------

The colour tables in ``src/cmclimate/data/*.json`` are **generated**; do not
edit them by hand. The single source of truth is ``design/maps.py``, where each
map is specified as control points in CAM02-UCS::

    J(lightness J', chroma C', hue angle h)

which makes the two properties that matter for colour-blind readers —
lightness and the blue–yellow component ``b' = C' sin(h)`` — easy to reason
about.

Adding a map
------------

1. Add an entry to ``design/maps.py`` (copy a similar map). Anchored maps need
   ``stops`` in physical units (repeat a value to make a hard break), a
   ``quantity`` from :mod:`cmclimate.units`, default ``levels``, a ``display``
   range and a ``min_sep`` — the value separation beyond which colours must be
   clearly distinguishable.
2. Rebuild the tables and look at the preview::

       pip install -e ".[design]"
       python design/build.py --preview      # writes design/_preview/all.png

   The script prints the worst-case ΔE for normal vision and the three CVD
   types. Aim for ≥ 10 where possible; the tests require ≥ 7 (normal, deutan,
   protan).
3. Run ``pytest`` and build the docs (``sphinx-build -b html docs
   docs/_build/html``) — the gallery page for the new map is generated
   automatically.
4. Open a pull request. CI checks that the committed JSON matches
   ``design/maps.py``.

Releasing
---------

1. Bump ``src/cmclimate/_version.py`` and update ``CHANGELOG.rst``.
2. Create a GitHub release with tag ``vX.Y.Z``; the ``publish`` workflow builds
   and uploads to PyPI (configure PyPI *trusted publishing* for the repository
   once).
