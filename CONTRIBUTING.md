# Contributing

Thanks for taking a look. This is a small, deliberately simple planning tool, so contributions that keep it
auditable are the most welcome.

## Setup

```bash
git clone https://gitlab.com/spexpod/spex-pod-planner.git
cd spex-pod-planner
python -m venv .venv && source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m pytest
```

Python 3.10+ is supported. The core package has **no runtime dependencies**; keep it that way. The web demo
(`app.py`) is the only place that needs `gradio` (`pip install -e ".[demo]"`).

## Guidelines

- Add or update tests for any behavior change (`tests/`). CI is configured (GitLab CI, GitHub Actions) to run them on Python 3.10, 3.12 and 3.13.
- Update `CHANGELOG.md` under an "Unreleased" heading.
- **Product data** in `src/spex_pod_planner/data/spex_catalog.json` (and its copy in `data/`) must come from
  public pages on [spexpod.com](https://www.spexpod.com). Link the source page in the pull/merge request.
  Please do not add customer data, quotes or internal figures.
- **Acoustic claims:** the privacy screen is a planning heuristic. Do not describe its output as a certified or
  laboratory result, and keep the caveats in `privacy.py` intact.
- Keep the packer deterministic so results can be reproduced and audited.

## Reporting issues

Open an issue on GitLab with the command or API call you ran and the output you expected.
