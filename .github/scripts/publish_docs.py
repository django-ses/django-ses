"""Add one version of the built docs to the GitHub Pages site.

The site (the gh-pages branch) keeps every published version in its own folder:

    4.12.0/          the docs of each version, never touched again
    4.13.0/
    latest/          a copy of the highest version
    versions.json    the versions, for the version selector in the sidebar
    index.html       redirects to latest/
    .nojekyll        stops GitHub Pages from hiding folders such as _static

Usage: publish_docs.py --site <gh-pages checkout> --html <built docs> --version 4.12.0
"""

import argparse
import json
import re
import shutil
from pathlib import Path

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")

REDIRECT = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>django-ses documentation</title>
<meta http-equiv="refresh" content="0; url=latest/">
<link rel="canonical" href="latest/">
</head>
<body>
<p>Redirecting to the <a href="latest/">latest django-ses documentation</a>.</p>
</body>
</html>
"""


def version_key(version):
    return tuple(int(part) for part in version.split("."))


def replace_dir(source, target):
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)


def publish(site, html, version):
    replace_dir(html, site / version)

    versions = sorted(
        (path.name for path in site.iterdir() if path.is_dir() and VERSION_RE.match(path.name)),
        key=version_key,
        reverse=True,
    )
    latest = versions[0]
    replace_dir(site / latest, site / "latest")

    (site / "versions.json").write_text(json.dumps({"latest": latest, "versions": versions}, indent=2) + "\n")
    (site / "index.html").write_text(REDIRECT)
    (site / ".nojekyll").touch()
    return latest


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--site", type=Path, required=True, help="checkout of the gh-pages branch")
    parser.add_argument("--html", type=Path, required=True, help="folder with the built HTML docs")
    parser.add_argument("--version", required=True, help="version to publish them as, such as 4.12.0")
    args = parser.parse_args()

    version = args.version.removeprefix("v")
    if not VERSION_RE.match(version):
        parser.error(f"version must look like 4.12.0, not {args.version!r}")
    if not (args.html / "index.html").is_file():
        parser.error(f"{args.html} doesn't contain built docs")

    latest = publish(args.site, args.html, version)
    print(f"Published {version}; latest is {latest}")


if __name__ == "__main__":
    main()
