"""Make preview/index.html: a gallery of every MOHR screen from the simulator."""
import base64
import io
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from sim import run_script  # noqa: E402
import sim  # noqa: E402

sim.PROGRAM_PATH = Path(__file__).resolve().parent / "MOHR.8xp"

ROOT = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "preview" / "index.html"

SECTIONS = [
    ("Start screen and main menu", "What you see when you run PRGM, MOHR.",
     ["2", "90", "⁻60", "20", "6", "9"], [0, 1]),
    ("Exam Solver with your givens",
     "Arrow down to each given, ENTER to type it, then SOLVE. Shown with the class stress quiz.",
     ["1", "1", "↓", "↓", "↓", "⏎", "6", "9"], "from1"),
    ("Exam Solver for a tissue pull test", "Chicken skin quiz with a force of 3 N typed in instead of the mass.",
     ["1", "6", "↓", "⏎", "3", "↑", "↑", "⏎", "9", "9"], "from2"),
    ("Stress circle, step by step", "Your class quiz: σ₁₁ = 90, σ₂₂ = −60, σ₁₂ = 20 kPa.",
     ["2", "90", "⁻60", "20", "2", "3", "6", "9"], "from2"),
    ("Strain circle", "ε₁₁ = 0.0005, ε₂₂ = −0.0003, γ₁₂ = 0.0004 (engineering shear).",
     ["3", "0.0005", "⁻0.0003", "1", "0.0004", "6", "9"], "from2"),
    ("Turn the element by θ", "Same quiz stresses, turned by θ = 30°.",
     ["4", "90", "⁻60", "20", "30", "1", "5", "9"], "from2"),
    ("Tissue tests", "Young's modulus for the chicken skin quiz: 250 g, 15 mm × 1.0 mm, 20 mm to 25 mm.",
     ["5", "3", "250", "15", "1", "20", "25", "5", "9"], "from2"),
    ("Bone bending", "Tibia: F = 100 kN, span L = 300 mm, radius r = 35 mm.",
     ["6", "100000", "300", "1", "35", "1", "150", "⁻35", "3", "9"], "from2"),
    ("Definitions, formula sheet and help", "Seven definition pages, three formula pages, one help page.",
     ["7", "8", "9"], "from2"),
]


def b64(img):
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def shots_for(keys, pick):
    calc = run_script(["ENTER"] + keys)
    shots = calc.shots
    if pick == "from1":
        shots = shots[2:]
    elif pick == "from2":
        shots = shots[2:]
        if shots and shots[0].label.startswith("menu"):
            pass
    else:
        shots = [shots[i] for i in pick]
    # drop repeated main menus and screens identical to the one before
    out = []
    for s in shots:
        if s.label.startswith("menu MOHR"):
            continue
        if out and s.text and s.text == out[-1].text:
            continue
        out.append(s)
    return out


def main():
    parts = []
    for title, note, keys, pick in SECTIONS:
        figs = "".join(
            f'<figure><div class="calc"><img alt="{escape(s.label)}" src="data:image/png;base64,{b64(s.image)}"></div>'
            f"<figcaption>{i + 1}</figcaption></figure>"
            for i, s in enumerate(shots_for(keys, pick))
        )
        parts.append(f'<section class="band"><h2>{escape(title)}</h2><p class="note">{escape(note)}</p>'
                     f'<div class="strip">{figs}</div></section>')
    hero = run_script(["ENTER", "2", "90", "⁻60", "20", "6", "9"])
    graph = [s for s in hero.shots if not s.text and not s.label.startswith("menu")][1]
    hero_img = f'<img alt="Mohr circle for the class quiz" src="data:image/png;base64,{b64(graph.image)}">'
    template = (ROOT / "gallery_template.html").read_text(encoding="utf-8")
    template = template.replace("<!--HERO-->", hero_img)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(template.replace("<!--SECTIONS-->", "\n".join(parts)), encoding="utf-8")
    print("wrote", OUT, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
