"""Assemble the paired renders without changing scale or relative framing."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


LABELS = {
    "arch": ("Gothic masonry arch", "Pointed opening · individual masonry blocks"),
    "gear": ("Involute spur gear", "Twenty teeth · 1.25 mm module · 5 mm thickness"),
    "scaffold": ("Through-pore scaffold", "30 × 24 × 12 mm · 24 straight, staggered pores"),
}


def font(size, mono=False):
    family = "DejaVuSansMono" if mono else "DejaVuSans"
    path = Path("/usr/share/fonts/truetype/dejavu") / (family + ".ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)

    overlaps = {}
    for key, (title, details) in LABELS.items():
        masks = []
        canvas = Image.new("RGBA", (1600, 840), "#101820")
        draw = ImageDraw.Draw(canvas)
        draw.text((44, 36), title, font=font(43), fill="#faefe1")
        draw.text((46, 94), details, font=font(21), fill="#aeacaa")
        for label, name, x in (("SCULTA", "sculta", 28), ("BLENDER PYTHON", "blender", 812)):
            draw.rounded_rectangle((x, 143, x + 760, 797), radius=18, fill="#17232c", outline="#39444d", width=2)
            render = Image.open(args.source / f"{key}-{name}.png").convert("RGBA")
            masks.append(np.asarray(render)[:, :, 3] > 127)
            canvas.alpha_composite(render, (x, 156))
            draw.text((x + 27, 748), label, font=font(23, mono=True), fill="#e4cda9")
        canvas.convert("RGB").save(args.destination / f"{key}-comparison.webp", quality=90, method=6)
        first, second = masks
        overlaps[key] = float(np.count_nonzero(first & second) / np.count_nonzero(first | second))

    metrics = {"mask": "Render alpha > 127", "silhouette_iou": overlaps}
    (args.source.parent / "render-comparison.json").write_text(json.dumps(metrics, indent=2) + "\n")


if __name__ == "__main__":
    main()
