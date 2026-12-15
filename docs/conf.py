"""Sphinx configuration for cmclimate."""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "_ext"))
# Allow building the docs from a source checkout without installing.
sys.path.insert(0, str(HERE.parent / "src"))

import cmclimate  # noqa: E402

project = "cmclimate"
author = "cmclimate contributors"
copyright = "2026, cmclimate contributors"
version = release = cmclimate.__version__

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
    "sphinx_copybutton",
    "matplotlib.sphinxext.plot_directive",
]

exclude_patterns = ["_build", "gallery/quality_table.rst", "Thumbs.db", ".DS_Store"]
templates_path = []

html_theme = "furo"
html_title = f"cmclimate {release}"
html_static_path = ["_static"]
html_theme_options = {
    "source_repository": "https://github.com/SanderKeulers/cmclimate/",
    "source_branch": "main",
    "source_directory": "docs/",
}

autodoc_member_order = "bysource"
autodoc_typehints = "description"
autodoc_default_options = {"members": True, "show-inheritance": True}
napoleon_numpy_docstring = True
napoleon_google_docstring = False

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable/", None),
    "matplotlib": ("https://matplotlib.org/stable/", None),
}
# Do not fail the build when an inventory cannot be downloaded (offline builds).
if os.environ.get("CMC_DOCS_OFFLINE"):
    intersphinx_mapping = {}

plot_include_source = True
plot_html_show_source_link = False
plot_html_show_formats = False
plot_formats = [("png", 110)]
plot_rcparams = {"figure.autolayout": False}
plot_pre_code = "import numpy as np\nimport matplotlib.pyplot as plt\nimport cmclimate as cmc\n"

nitpicky = False


def _generate(app):
    import cmc_docgen

    cmc_docgen.generate()


def setup(app):
    app.connect("builder-inited", _generate)
