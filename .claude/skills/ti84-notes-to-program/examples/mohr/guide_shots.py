"""Make MOHR screenshots for each study-guide problem (exact exam numbers).

Each case: id, key script. Saves the filled-in givens screen and every
result screen to OUTDIR/<id>-<n>.png and prints a JSON index.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from sim import run_script  # noqa: E402
import sim  # noqa: E402

sim.PROGRAM_PATH = Path(__file__).resolve().parent / "MOHR.8xp"

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def edit(*vals):
    """Keys to type each value into rows 1..n (ENTER, value, DOWN), then SOLVE."""
    keys = []
    for v in vals:
        if v is not None:
            keys += ["⏎", v]
        keys += ["↓"]
    return keys + ["⏎"]


CASES = {
    "l1": ["1", "2"] + edit("⁻500", "0", "100", "20", "20") + ["6", "9"],
    "l2": ["1", "1"] + edit("80", "20", "15") + ["6", "9"],
    "l3": ["1", "5", "↑", "⏎", "3", "9"],
    "l5": ["1", "8", "3", "↑", "⏎", "9", "9"],
    "l5b": ["1", "8", "3"] + edit("13.3", "25", "1") + ["9", "9"],
    "l6": ["1", "7"] + edit("1000", "5", "6.5", "10", "3", "9", "2.5") + ["9", "9"],
    "p1": ["1", "2", "↑", "⏎", "6", "9"],
    "p2": ["5", "2", "2", "2.4", "5", "9"],
    "p3": ["1", "5"] + edit("0", "0", "71.04", "50", "0", "0", "150000", "0") + ["3", "9"],
    "p4": ["1", "2"] + edit("0", "⁻200", "100", "10", "10") + ["6", "9"],
    "p6": ["1", "8", "2", "↑", "⏎", "9", "9"],
    "p6b": ["1", "8", "2"] + edit("100", "60", ".1", ".6") + ["9", "9"],
    "p7": ["1", "1"] + edit("⁻50", "⁻50", "0") + ["1", "6", "9"],
    "p9": ["1", "5"] + edit("1", "100", "10", "7", "0", "0", "0", "0") + ["3", "9"],
    "p10": ["1", "2"] + edit("1000", "1500", "0", "10", "2") + ["6", "9"],
    "p12": ["1", "7", "↑", "⏎", "9", "9"],
    "p13": ["1", "8", "1", "↑", "⏎", "9", "9"],
    "p14": ["1", "2"] + edit("800", "0", "200", "6", "4") + ["6", "9"],
    "p15": ["1", "5"] + edit("300", "25", "0", "0", "6", "4", "0", "250") + ["3", "9"],
    "p16": ["1", "8", "1"] + edit("0", "0", ".05", ".12") + ["9", "9"],
}


def pick(calc):
    """The filled givens screen (just before SOLVE) plus the result screens."""
    shots = calc.shots
    keyshots = [i for i, s in enumerate(shots) if s.label.startswith("key")]
    out = []
    if keyshots:
        last = keyshots[-1]
        out.append(shots[last])
        rest = shots[last + 1:]
    else:
        rest = shots[2:]
        rest = [s for s in rest if not s.label.startswith("menu")]
    for s in rest:
        if s.label.startswith("menu"):
            break
        out.append(s)
    return out


def main():
    index = {}
    for cid, keys in CASES.items():
        calc = run_script(["ENTER"] + keys)
        if not calc.finished or calc.warnings:
            raise SystemExit(f"{cid}: finished={calc.finished} warnings={calc.warnings} left={calc.script}")
        files = []
        for n, s in enumerate(pick(calc)):
            f = f"{cid}-{n}.png"
            s.image.resize((480, 360)).save(OUT / f, optimize=True)
            files.append(f)
        index[cid] = files
    print(json.dumps(index))


if __name__ == "__main__":
    main()
