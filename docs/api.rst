API reference
=============

Top level
---------

.. automodule:: cmclimate
   :no-members:

.. autofunction:: cmclimate.get

.. autodata:: cmclimate.names
   :no-value:

.. autodata:: cmclimate.anchored_names
   :no-value:

.. autodata:: cmclimate.generic_names
   :no-value:

Colormap classes
----------------

.. autoclass:: cmclimate.AnchoredColormap
   :members: continuous, discrete, norm, to_units, colors_at, describe, units, quantity,
             scale, vmin, vmax, domain, breaks, display, levels

.. autoclass:: cmclimate.ClimateColormap
   :members: continuous, discrete, title, description, category

.. autoclass:: cmclimate.AnchoredNorm
   :members: breaks, scale, inverse

.. autoclass:: cmclimate.ColormapNorm
   :members: kwargs, levels, colorizer

cmclimate.cm
------------

.. automodule:: cmclimate.cm
   :members: get, register

cmclimate.units
---------------

.. automodule:: cmclimate.units
   :members:

cmclimate.levels
----------------

.. automodule:: cmclimate.levels
   :members:

cmclimate.tools
---------------

.. automodule:: cmclimate.tools
   :members:

cmclimate.plots
---------------

.. automodule:: cmclimate.plots
   :members:
