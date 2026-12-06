"""Interactive demo for spex-pod-planner (Gradio).

Run locally:   pip install -e ".[demo]" && python app.py
Hosted demo:   https://huggingface.co/spaces/AaronCai-Spex/spex-pod-planner

The planning logic lives in the ``spex_pod_planner`` package; this file is only a UI.
``gradio`` is imported lazily so the module can be imported (and tested) without it.
"""

from __future__ import annotations

from spex_pod_planner import layout_to_csv, layout_to_svg, load_catalog, plan_room

DISCLAIMER = (
    "**Planning aid only.** Pod sizes and the sound-reduction figure come from the public product pages at "
    "[spexpod.com](https://www.spexpod.com). The privacy screen is a transparent heuristic "
    "(speech level inside − published reduction), not an ISO 23351-1 test report. "
    "Confirm model, configuration and site conditions before procurement."
)


def run(team_size, call_pods, room_w_m, room_d_m, aisle_mm, door_mm, ambient_db, speech_db):
    """Return (summary_md, svg_html, table_rows, privacy_md, csv_text) for the UI."""
    catalog = load_catalog()
    try:
        result = plan_room(
            catalog,
            room_w_mm=round(float(room_w_m) * 1000),
            room_d_mm=round(float(room_d_m) * 1000),
            team_size=int(team_size),
            call_pods=int(call_pods),
            aisle_mm=int(aisle_mm),
            door_clearance_mm=int(door_mm),
            ambient_db=float(ambient_db),
            inside_speech_db=float(speech_db),
        )
    except ValueError as exc:
        return f"**Input problem:** {exc}", "", [], "", ""

    lay = result.layout
    status = "✅ Everything fits" if result.fits else "⚠️ Not everything fits"
    summary = [
        f"### {status}",
        f"Placed **{len(lay.placements)} of {result.total_requested}** requested pods in a "
        f"{room_w_m:g} × {room_d_m:g} m room — {lay.used_floor_m2:.1f} of {lay.room_floor_m2:.1f} m² "
        f"reserved ({lay.utilization:.0%}), including door clearance.",
    ]
    meeting = [catalog.get(i) for i in result.requested_ids if i != "spex-one-max"]
    if meeting:
        names = ", ".join(sorted({m.name for m in meeting}))
        summary.append(f"Recommended for a team of **{int(team_size)}**: {names}.")
    summary += [f"- {n}" for n in (*result.notes, *lay.notes)]

    rows = [
        [i, p.model_name, p.x_mm, p.y_mm, p.body_width_mm, p.body_depth_mm, "yes" if p.rotated else "no"]
        for i, p in enumerate(lay.placements, start=1)
    ]
    privacy = ["| Model | Outside speech (est.) | Ambient | Band |", "|---|---|---|---|"]
    guidance = []
    for s in result.privacy:
        privacy.append(
            f"| {s.model_name} | ~{s.estimated_outside_speech_db} dB | {s.ambient_db:.0f} dB | **{s.band}** |"
        )
        guidance.append(f"- *{s.model_name}:* {s.guidance}")
    privacy_md = "\n".join(privacy + [""] + guidance)
    return "\n".join(summary), layout_to_svg(lay, responsive=True), rows, privacy_md, layout_to_csv(lay)


def build_demo():
    import gradio as gr

    with gr.Blocks(title="SpeX Pod Planner") as demo:
        gr.Markdown(
            "# SpeX Pod Planner\n"
            "Pick a team size and a room: get recommended acoustic pods, a floor-plan layout and a "
            "speech-privacy screen. Open source (MIT): "
            "[GitLab](https://gitlab.com/spexpod/spex-pod-planner) · "
            "[GitHub](https://github.com/spexpod-wq/spex-pod-planner) · built with Grok / Grok Build."
        )
        with gr.Row():
            with gr.Column(scale=1, min_width=300):
                team = gr.Slider(1, 12, value=4, step=1, label="People who meet together")
                calls = gr.Slider(0, 10, value=2, step=1, label="Extra single-person call pods")
                room_w = gr.Slider(2, 20, value=8, step=0.5, label="Room width (m)")
                room_d = gr.Slider(2, 20, value=6, step=0.5, label="Room depth (m)")
                with gr.Accordion("Clearances and acoustics", open=False):
                    aisle = gr.Slider(0, 2000, value=900, step=50, label="Aisle between pods (mm)")
                    door = gr.Slider(0, 1500, value=600, step=50, label="Door clearance (mm)")
                    ambient = gr.Slider(25, 70, value=45, step=1, label="Ambient noise (dB)")
                    speech = gr.Slider(45, 80, value=60, step=1, label="Speech level inside pod (dB)")
                go = gr.Button("Plan", variant="primary")
            with gr.Column(scale=2):
                summary = gr.Markdown()
                plan_svg = gr.HTML(label="Floor plan")
                table = gr.Dataframe(
                    headers=["#", "Model", "x (mm)", "y (mm)", "Width (mm)", "Depth (mm)", "Rotated"],
                    interactive=False,
                    label="Placements",
                )
                privacy = gr.Markdown()
                csv_box = gr.Textbox(label="CSV export", lines=4, interactive=False, buttons=["copy"])
        gr.Markdown(DISCLAIMER)

        inputs = [team, calls, room_w, room_d, aisle, door, ambient, speech]
        outputs = [summary, plan_svg, table, privacy, csv_box]
        go.click(run, inputs, outputs)
        demo.load(run, inputs, outputs)
    return demo


if __name__ == "__main__":
    build_demo().launch()
