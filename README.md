# spex-pod-planner

Open-source workplace planning helper for **office acoustic pods** (phone booths and meeting pods).

Built by [SpeX Acoustics](https://www.spexpod.com) (思倍声学) with **Grok / Grok Build** while preparing tooling we already use internally for space planning conversations.

## What it does

- Loads a catalog of public SpeX pod dimensions and published sound-reduction figures
- Recommends a model by headcount (smallest footprint first)
- Screens speech privacy with a transparent planning heuristic
- Packs one or more pods into a rectangular room with aisle + door clearance

This is a **planning aid**, not a laboratory certificate. Published product figures are treated as proxies. Confirm model, configuration, installation and site conditions before procurement. It is **not** an ISO 23351-1 test report.

## Install

```bash
python -m pip install -e ".[dev]"
```

## CLI

```bash
spex-pod-planner list
spex-pod-planner recommend --people 4
spex-pod-planner privacy --model spex-one-max --ambient 45 --speech 60
spex-pod-planner layout --room-w 8000 --room-d 6000 \
  --models spex-one-max spex-one-plus spex-four-max
```

## Python API

```python
from spex_pod_planner import load_catalog, plan_layout, screen_privacy

catalog = load_catalog()
model = catalog.recommend(2)[0]
print(model.name, model.footprint_m2)

print(screen_privacy(model).band)
plan = plan_layout(
    catalog,
    room_w_mm=7000,
    room_d_mm=5000,
    model_ids=[model.id, "spex-one-max"],
)
print(plan.placements)
```

## Catalog source

Dimensions and published reduction values come from SpeX public product pages:

- [SpeX One Max](https://www.spexpod.com/acoustic-pod/spex-one-max)
- [SpeX One Plus](https://www.spexpod.com/acoustic-pod/spex-one-plus)
- [SpeX Two Max](https://www.spexpod.com/acoustic-pod/spex-two-max)
- [SpeX Four Max](https://www.spexpod.com/acoustic-pod/spex-four-max)
- [SpeX Six Max](https://www.spexpod.com/acoustic-pod/spex-six-max)

## Built with Grok

Project scaffolding, planner logic, tests, and docs were authored with Grok Build / Grok Bot for SpeX's own builder workflows. Human review remains required for any customer-facing quotation.

## License

MIT © 2026 SpeX Acoustics (Foshan) Technology Co., Ltd. / Aaron Cai
