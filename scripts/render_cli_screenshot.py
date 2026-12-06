"""Render the *actual* output of CLI commands to an image for the README (needs Pillow).

Use a ``.png`` output path for a PNG, or ``.svg`` for an SVG that embeds the PNG (handy for repos
and hosts that only accept text files).

    python scripts/render_cli_screenshot.py docs/cli-plan.svg \
        "spex-pod-planner plan --people 4 --call-pods 2 --room-w 8000 --room-d 6000"

The commands are executed for real; their stdout is drawn onto a dark terminal-style canvas.
"""

from __future__ import annotations

import base64
import io
import shlex
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def main(out: str, commands: list[str]) -> None:
    lines: list[tuple[str, str]] = []
    for cmd in commands:
        lines.append(("prompt", f"$ {cmd}"))
        proc = subprocess.run(shlex.split(cmd), capture_output=True, text=True)
        for text in (proc.stdout + proc.stderr).splitlines():
            lines.append(("out", text))
        lines.append(("out", ""))
    font = ImageFont.truetype(FONT, 15)
    line_h, pad = 21, 22
    width = int(max(font.getlength(t) for _, t in lines)) + 2 * pad
    img = Image.new("RGB", (width, line_h * len(lines) + 2 * pad), "#14161a")
    draw = ImageDraw.Draw(img)
    for i, (kind, text) in enumerate(lines):
        color = "#7ee787" if kind == "prompt" else "#d7dae0"
        draw.text((pad, pad + i * line_h), text, font=font, fill=color)
    if out.endswith(".svg"):
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        data = base64.b64encode(buf.getvalue()).decode()
        w, h = img.size
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(
                f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                f'<image width="{w}" height="{h}" xlink:href="data:image/png;base64,{data}"/></svg>\n'
            )
    else:
        img.save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
