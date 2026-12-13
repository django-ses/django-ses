"""Sphinx configuration for the django-ses documentation."""

import tomllib
from pathlib import Path

with open(Path(__file__).resolve().parent.parent / "pyproject.toml", "rb") as f:
    release = tomllib.load(f)["tool"]["poetry"]["version"]

project = "django-ses"
copyright = "Harry Marr, Paul Craciunoiu and contributors"
version = release

extensions = ["myst_parser"]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build"]

# Render `single backticks` as inline code, the way most of these docs use them.
default_role = "literal"

html_theme = "furo"
html_title = f"django-ses {release}"
templates_path = ["_templates"]
# Furo's default sidebar, with the version selector below the project name.
html_sidebars = {
    "**": [
        "sidebar/brand.html",
        "sidebar/versions.html",
        "sidebar/search.html",
        "sidebar/scroll-start.html",
        "sidebar/navigation.html",
        "sidebar/ethical-ads.html",
        "sidebar/scroll-end.html",
        "sidebar/variant-selector.html",
    ]
}
