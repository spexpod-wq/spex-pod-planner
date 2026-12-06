# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[semantic versioning](https://semver.org/).

## [0.2.0] - 2026-12-06

### Added
- `spex-pod-planner plan`: team size + room size -> recommended pods, floor plan and privacy screen
  (`--call-pods`, `--json`, `--svg`, `--csv`). Exit code 2 when not everything fits.
- `plan_room()` / `meeting_pods_for()` in the Python API (`spex_pod_planner.advisor`).
  Groups larger than the biggest pod are split; if a room is too small, call pods are reduced and the result says so.
- Export a layout as **SVG** (top-down floor plan with door-clearance band), **CSV** or dict:
  `layout_to_svg`, `layout_to_csv`, `layout_to_dict`; `layout --svg/--csv` on the CLI.
- Interactive web demo: a static HTML/JS page (`web/`, `scripts/build_static_demo.py`) that ports the Python planner
  and is hosted as a Hugging Face Space (no server-side compute). Optional Gradio UI (`app.py`, `pip install -e ".[demo]"`).
- `python -m spex_pod_planner` entry point.
- CI definitions running the tests on Python 3.10, 3.12 and 3.13: `.gitlab-ci.yml` (GitLab) and
  `.github/workflows/tests.yml` (GitHub Actions, for the GitHub mirror).
- Extra tests, including a randomized no-overlap / stays-inside-room property check and a Node comparison
  of the JavaScript demo against the Python planner (7 -> 29 total).
- README screenshots, `CONTRIBUTING.md`, this changelog.

### Changed
- Layout packer rewritten as a clearer shelf packer (tries both orientations on the current row, then a new row).
  `Placement` gained `body_width_mm` / `body_depth_mm`; `LayoutPlan` gained `requested` and `all_placed`.
- `layout` CLI JSON output now includes `body_width_mm`, `body_depth_mm`, `requested` and `placed`.
- Clarified that the catalog's "sound reduction" is the STC figure published on each product page.

## [0.1.0] - 2026-12-06

### Added
- Initial release: catalog of public SpeX pod dimensions, headcount recommendation, speech-privacy screening
  heuristic, rectangular room packer, CLI, MIT license and 7 tests.
