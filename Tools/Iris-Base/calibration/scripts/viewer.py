"""Pack a calibrated Iris pilot as a self-contained, offline pose studio."""

import argparse
import base64
import json
import math
from pathlib import Path
import re

TEMPLATE = Path(__file__).resolve().parents[3] / "Procedural-01" / "generator" / "viewer"
LABELS = {"female": "Feminino", "male": "Masculino"}


def _embed(value):
    """Keep the data inside a single inline script, including any literal '<'."""
    return json.dumps(value, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")


def _replace(text, original, value):
    if original not in text:
        raise ValueError(f"Unexpected viewer template, missing {original!r}")
    return text.replace(original, value)


def build(directory):
    """Write pose.html from the exported pilot and return its absolute path."""
    directory = Path(directory).resolve()
    fit = json.loads((directory / "fit.json").read_text(encoding="utf-8-sig"))
    data = json.loads((directory / "controls.json").read_text(encoding="utf-8-sig"))
    controls, grips = data["controls"], data["grips"]
    if len(controls["frames"]) != 292 or set(grips) != set(controls["hands"]):
        raise ValueError("Expected the pilot's 292-frame clip and matching hand controls")
    if not (directory / "pose.blend").is_file():
        raise FileNotFoundError(directory / "pose.blend")
    sex = fit["sex"]
    label = LABELS[sex]
    height = float(fit["heightCm"])
    if not math.isfinite(height) or height <= 0:
        raise ValueError("Invalid pilot height")
    option = re.sub(r"[^a-z0-9_-]+", "-", str(fit.get("option") or "").lower()).strip("-")
    identifier = f"iris-{sex}" + (f"-{option}" if option else "")

    def read(name):
        return (TEMPLATE / name).read_text(encoding="utf-8")

    html = read("viewer.html")
    for original, value in [
        ("Iris · Estúdio", f"Iris · Piloto {label.lower()} · Estúdio"),
        ("Iris <span>A09</span>", f"Iris <span>{label}</span>"),
        ('class="on" data-view="turn"', 'data-view="turn"'),
        ('<button data-view="front"', '<button class="on" data-view="front"'),
        ('value="35"', 'value="1"'),
        ("035 / 292", "001 / 292"),
        ("A referência mostra apenas a frente.", "A silhueta foi ajustada pela vista frontal."),
        ("Para retomar uma edição depois,", "Para ajustar as medidas do corpo, abra pose.blend no Blender. Para retomar uma edição desta página,"),
    ]:
        html = _replace(html, original, value)

    app = read("viewer-app.js")
    for original, value in [
        ("current=35", "current=1"),
        ("yaw:-20,tilt:3", "yaw:0,tilt:0"),
        ("[0,.88,0]", f"[0,{height * .0051:.7f},0]"),
        ("lados da Iris", "lados da personagem"),
        ("Iris-pose.blend", "pose.blend"),
        ("Iris-A09/1", f"{identifier}/1"),
        ("'Iris-", f"'{identifier}-"),
    ]:
        app = _replace(app, original, value)
    render = _replace(read("viewer-render.js"), "Iris-motion.mp4 or use Iris-pose.blend", "pose.blend")
    render = _replace(render, "w/1.17)*c.zoom", f"w/1.17)*c.zoom*{170.625 / height:.8f}")

    for token, value in [
        ("/* __STYLE__ */", read("viewer.css")),
        ("__NATIVE__", _embed(controls)),
        ("__GRIPS__", _embed(grips)),
        ("/* __CORE__ */", read("viewer-core.js")),
        ("/* __VIEW__ */", render + "\n" + app),
        ("__BINARY__", base64.b64encode((directory / "actor.glb").read_bytes()).decode("ascii")),
    ]:
        if html.count(token) != 1:
            raise ValueError(f"Expected one {token} placeholder")
        html = html.replace(token, value)
    result = directory / "pose.html"
    result.write_text(html, encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Completed pilot directory")
    print(build(parser.parse_args().directory))
