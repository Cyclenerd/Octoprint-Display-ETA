# AGENTS.md

Guidance for coding agents working in `Cyclenerd/Octoprint-Display-ETA`.

## Project Overview

This repository is a maintained fork of `AlexVerrico/Octoprint-Display-ETA`. It is an OctoPrint plugin (`display_eta`) that calculates and displays the estimated finish time (ETA) for the current print in the OctoPrint Web UI and optionally on the printer LCD via `M117` commands.

- **Default branch:** `master`
- **OctoPrint requirement:** `2.x`
- **Python requirement:** `>=3.9,<4`
- **License:** AGPLv3

## Repository Structure

- `octoprint_display_eta/__init__.py` — Main plugin class (`DisplayETAPlugin`) implementing OctoPrint mixins (`AssetPlugin`, `EventHandlerPlugin`, `ProgressPlugin`, `SettingsPlugin`, `StartupPlugin`, `TemplatePlugin`, `SimpleApiPlugin`, `RestartNeedingPlugin`).
- `octoprint_display_eta/templates/display_eta_settings.jinja2` — Settings UI template (Bootstrap 2 / Knockout.js bindings under `settings.plugins.display_eta.*`).
- `octoprint_display_eta/static/js/display_eta.js` — Frontend Knockout ViewModel (`ETAModel`) registered with `OCTOPRINT_VIEWMODELS`.
- `pyproject.toml` — Single source of truth for package metadata, dependencies, and the `octoprint.plugin` entry point.
- `setup.py` — Minimal `setuptools.setup(license="AGPLv3")` shim for compatibility with `setuptools<77`. Keep metadata in `pyproject.toml`.
- `MANIFEST.in` — Includes `README.md`, `templates/`, `translations/`, and `static/` in distributions.
- `tests/api.py` — Manual integration script that calls `/api/plugin/display_eta` against a running OctoPrint instance on `http://localhost:80` (not run in CI).
- `extras/display_eta.md` — OctoPrint plugin repository metadata page.
- `.github/workflows/ci.yml` — GitHub Actions CI workflow (runs on `master` pushes/PRs).

## Plugin Conventions

- **Metadata:** Keep version, description, URLs, and Python compatibility in `pyproject.toml` (and keep `__plugin_pythoncompat__` and `extras/display_eta.md` aligned). Point repository and Software Update URLs to `Cyclenerd/Octoprint-Display-ETA`.
- **Logging:** Use OctoPrint's injected `self._logger` rather than creating a custom `logging.getLogger(...)` instance.
- **Settings:** Every setting read via `self._settings.get(...)` or bound in `display_eta_settings.jinja2` must have a default value in `get_settings_defaults()`.
- **Templates:** Variables returned by `get_template_vars()` are exposed in Jinja2 as `plugin_display_eta_<key>`. Escape interpolated values (e.g., `{{ plugin_display_eta_version|escape }}`). Keep settings controls inside `<form class="form-horizontal">`.
- **Frontend JS:** Keep `"printerStateViewModel"` in `ETAModel`'s `dependencies` (even though it is not accessed via `parameters`) so OctoPrint binds `#state_wrapper` and initializes `.progress` before `ETAModel.onBeforeBinding` inserts and binds `#ETA_string`. Keep `parameters` indices aligned with `dependencies` for any injected arguments.

## Validation Commands

Run the same checks enforced by `.github/workflows/ci.yml` before finishing changes:

```bash
# Python linting
flake8 --ignore=W292,W503 --max-line-length=127 --exclude=.git,.venv,venv,ENV,__pycache__ --show-source --statistics .

# Python syntax check
python3 -m compileall -q octoprint_display_eta setup.py tests

# JavaScript syntax check
find . -type f -name '*.js' -not -path '*/.venv/*' -print0 | xargs -0 -n 1 node --check
```

If you edit `pyproject.toml`, also verify it parses cleanly:

```bash
python3 -c "import tomllib; tomllib.load(open('pyproject.toml', 'rb'))"
```

## Formatting

Follow `.editorconfig`:

- UTF-8, LF line endings, final newline.
- 4-space indentation for `.py`, `.js`, `.jinja2`, and `.toml` (max line length `127` for Python).
- 2-space indentation for `.yml`/`.yaml`.
- Preserve intentional trailing whitespace in `.md`.
