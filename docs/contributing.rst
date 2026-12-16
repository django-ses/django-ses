Contributing
============
This project is maintained, but not actively used by the maintainer. Interested
in helping maintain this project? Reach out via GitHub Issues if you're actively
using `django-ses` and would be interested in contributing to it.

If you'd like to fix a bug, add a feature, etc

#. Start by opening an issue.
    Be explicit so that project collaborators can understand and reproduce the
    issue, or decide whether the feature falls within the project's goals.
    Code examples can be useful, too.

#. File a pull request.
    You may write a prototype or suggested fix.

#. Check your code for errors, complaints.
    Use `check.py <https://github.com/jbalogh/check>`_

#. Write and run tests.
    Write your own test showing the issue has been resolved, or the feature
    works as intended.

Git hooks (via pre-commit)
--------------------------

We use pre-push hooks to ensure that only linted code reaches our remote repository and pipelines aren't triggered in
vain.

To enable the configured pre-push hooks, you need to `install <https://pre-commit.com/>`_ pre-commit and run once::

    pre-commit install -t pre-push -t pre-commit --install-hooks

This will permanently install the git hooks for both, frontend and backend, in your local
``.git/hooks`` folder.
The hooks are configured in the ``.pre-commit-config.yaml``.

You can check whether hooks work as intended using the `run <https://pre-commit.com/#pre-commit-run>`_ command::

    pre-commit run [hook-id] [options]

Example: run single hook::

    pre-commit run ruff --all-files --hook-stage push

Example: run all hooks of pre-push stage::

    pre-commit run --all-files --hook-stage push

Running Tests
-------------
To run the tests::

    python runtests.py

If you want to debug the tests, just add this file as a python script to your IDE run configuration.

Building the documentation
--------------------------
The documentation is built with Sphinx_. To build it locally::

    pip install -r docs/requirements.txt
    sphinx-build -W -b html docs docs/_build/html

Then open ``docs/_build/html/index.html`` in your browser.

.. _Sphinx: https://www.sphinx-doc.org/

Publishing the documentation
----------------------------
The *Documentation* workflow publishes the documentation to GitHub Pages
when a release tag such as ``v4.12.0`` is pushed. Each release gets its own
folder (such as ``/4.12.0/``), ``/latest/`` holds the highest version, and the
sidebar lets readers switch between versions. The published site lives in the
``gh-pages`` branch, which the workflow updates; don't edit it by hand.

GitHub Pages needs to be set up once, after the first release tag has run the
workflow and created the ``gh-pages`` branch: in the repository's
*Settings → Pages*, set *Source* to *Deploy from a branch* and pick the
``gh-pages`` branch and the ``/ (root)`` folder. Until then,
https://django-ses.github.io/django-ses/ returns 404.

To publish a version again, run the *Documentation* workflow by hand from
the *Actions* tab: pick the version's tag and enter the version, such as
``4.12.0``.

Creating a Release
------------------

To create a release:

* Run ``poetry version {patch|minor|major}`` as explained in `the docs <https://python-poetry.org/docs/cli/#version>`_. This will update the version in pyproject.toml.
* Commit that change and use git to tag that commit with a version that matches the pattern ``v*.*.*``.
* Push the tag and the commit (note some IDEs don't push tags by default).
