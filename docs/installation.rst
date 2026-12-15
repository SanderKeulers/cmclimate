Installation
============

cmclimate needs Python ≥ 3.10, numpy ≥ 1.23 and matplotlib ≥ 3.6.

.. code-block:: bash

   pip install cmclimate

The CVD simulation and lightness tools in :mod:`cmclimate.tools` use
`colorspacious <https://colorspacious.readthedocs.io>`_; install it with the
``tools`` extra:

.. code-block:: bash

   pip install "cmclimate[tools]"

Development version
-------------------

.. code-block:: bash

   git clone https://github.com/SanderKeulers/cmclimate.git
   cd cmclimate
   pip install -e ".[test,docs,design]"
   pytest
   sphinx-build -b html docs docs/_build/html

Using the colours elsewhere
---------------------------

* **GMT / PyGMT** — :func:`cmclimate.tools.to_cpt` writes a ``.cpt`` file in
  physical units with the hard breaks preserved.
* **Anything else** — :func:`cmclimate.tools.to_hex` gives hex colours; for
  anchored maps :meth:`~cmclimate.AnchoredColormap.colors_at` returns the exact
  colour for any value.
