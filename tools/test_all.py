"""Run every menu path of MOHR through the simulator and check the math.

Usage: python3 tools/test_all.py [outdir]
Writes one PNG per screen into outdir (if given) and prints a report.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sim import TIError, run_script  # noqa: E402

E = "ENTER"
START = [E]  # leave the splash screen


def mohr(a, b, c):
    d, h = (a + b) / 2, (a - b) / 2
    r = math.hypot(h, c)
    t = math.degrees(math.atan2(c, h)) if r else 0.0
    return dict(D=d, R=r, E=d + r, F=d - r, T=t)


def rot(a, b, c, w):
    t = math.radians(w)
    cs, sn = math.cos(t), math.sin(t)
    s11 = a * cs * cs + 2 * c * sn * cs + b * sn * sn
    s22 = a * sn * sn - 2 * c * sn * cs + b * cs * cs
    s12 = (b - a) * sn * cs + c * (cs * cs - sn * sn)
    return dict(P=s11, V=s22, U=s12)


CASES = [
    ("Stress: class quiz 90, -60, 20 kPa",
     START + ["2", "90", "⁻60", "20"] + [E] * 9 + ["2", "3", E, E, "4"] + [E] * 7 + ["6", "9"],
     dict(vars=mohr(90, -60, 20))),
    ("Stress: hydrostatic -p (r = 0)",
     START + ["2", "⁻5", "⁻5", "0"] + [E] * 9 + ["1", "6", "9"], dict(vars=mohr(-5, -5, 0))),
    ("Stress: all zero", START + ["2", "0", "0", "0"] + [E] * 9 + ["6", "9"], dict(vars=mohr(0, 0, 0))),
    ("Stress: sigma22 bigger, negative shear (quadrant check)",
     START + ["2", "10", "50", "⁻30"] + [E] * 9 + ["3", E, E, "6", "9"], dict(vars=mohr(10, 50, -30))),
    ("Stress: pure shear", START + ["2", "0", "0", "40"] + [E] * 9 + ["6", "9"], dict(vars=mohr(0, 0, 40))),
    ("Stress: far from origin", START + ["2", "1000", "1002", "1"] + [E] * 9 + ["6", "9"],
     dict(vars=mohr(1000, 1002, 1))),
    ("Stress: large MPa values", START + ["2", "2ᴇ6", "⁻3ᴇ6", "1.5ᴇ6"] + [E] * 9 + ["6", "9"],
     dict(vars=mohr(2e6, -3e6, 1.5e6))),
    ("Stress: new numbers loop", START + ["2", "1", "2", "3"] + [E] * 9 + ["5", "4", "5", "6"] + [E] * 9 + ["6", "9"],
     dict(vars=mohr(4, 5, 6))),
    ("Strain: engineering shear", START + ["3", "0.0005", "⁻0.0003", "1", "0.0004"] + [E] * 10 + ["2", "6", "9"],
     dict(vars=mohr(0.0005, -0.0003, 0.0002))),
    ("Strain: tensor shear", START + ["3", "0.0005", "⁻0.0003", "2", "0.0002"] + [E] * 9 + ["1", "3", E, E, "6", "9"],
     dict(vars=mohr(0.0005, -0.0003, 0.0002))),
    ("Turn by theta: theta = theta_p gives no shear",
     START + ["4", "90", "⁻60", "20", "7.465732"] + [E, E] + ["1", "3", "30", E, E, "5", "9"],
     dict(vars=rot(90, -60, 20, 30))),
    ("Turn by theta: new stresses", START + ["4", "5", "8.75", "0", "45", E, E, "4", "1", "2", "3", "⁻20", E, E, "1", "5", "9"],
     dict(vars=rot(1, 2, 3, -20))),
    ("Tissue: stress from mass, rectangle, pull, to Mohr",
     START + ["5", "1", E, "2", "250", "1", "15", "1", "1"] + [E, "1"] + [E] * 9 + ["6", "9"],
     dict(vars={"A": 250 / 1000 * 9.81 / 15})),
    ("Tissue: stress from force, circle, push",
     START + ["5", "1", E, "1", "100", "2", "5", "2", E, "3", "9"], dict(vars={"L": -100 / (math.pi * 25)})),
    ("Tissue: area zero guard", START + ["5", "1", E, "1", "100", "1", "5", "0", E, "5", "9"], dict()),
    ("Tissue: strain 20 to 25 mm", START + ["5", "2", "20", "25", E, "5", "9"], dict(vars={"L": 0.25})),
    ("Tissue: strain L0 = 0 guard", START + ["5", "2", "0", "5", E, "5", "9"], dict()),
    ("Tissue: Young's modulus chicken skin", START + ["5", "3", E, "250", "15", "1", "20", "25", E, "5", "9"],
     dict(vars={"X": (250 / 1000 * 9.81 / 15) / 0.25})),
    ("Tissue: Young's guard L = L0", START + ["5", "3", E, "250", "15", "1", "20", "20", E, "5", "9"], dict()),
    ("Tissue: 2-way pull plate to Mohr (class 200 N / 350 N)",
     START + ["5", "4", E, "200", "350", "20", "2", E] + [E] * 9 + ["2", "6", "9"], dict(vars=mohr(5, 8.75, 0))),
    ("Bone: tibia r = 35 mm, F = 100 kN, L = 300 mm",
     START + ["6", E, "100000", "300", "1", "35", E, E, "1", "150", "35", E, "1", "100", "⁻20", E, "3", "9"],
     dict(vars={"S": 100000 * 300 / (math.pi * 35 ** 3)})),
    ("Bone: diameter 35 mm, small load", START + ["6", E, "1000", "300", "2", "35", E, E, "2", E, "1000", "300", "1", "0", E, "500", "300", "1", "20", "3", "9"],
     dict()),
    ("Definitions, formulas, how to use", START + ["7"] + [E] * 7 + ["8", E, E, E, E, "9"], dict()),
    ("Solver: stress element with class defaults",
     START + ["1", "1", "↓", "↓", "↓", "⏎", "6", "9"], dict(vars=mohr(90, -60, 20))),
    ("Solver: edit givens then solve",
     START + ["1", "1", "⏎", "100", "↓", "⏎", "0", "↓", "↓", "⏎", "3", "6", "9"], dict(vars=mohr(100, 0, 20))),
    ("Solver: back with CLEAR", START + ["1", "1", "CLR", "9", "9"], dict()),
    ("Solver: forces on a plate", START + ["1", "2", "↑", "⏎", "1", "6", "9"], dict(vars=mohr(5, 8.75, 0))),
    ("Solver: plate with shear force", START + ["1", "2", "↓", "↓", "⏎", "60", "↑", "↑", "↑", "⏎", "6", "9"],
     dict(vars=mohr(5, 8.75, 1.5))),
    ("Solver: strain element", START + ["1", "3", "↑", "⏎", "6", "9"], dict(vars=mohr(0.0005, -0.0003, 0.0002))),
    ("Solver: turn by theta", START + ["1", "4", "↑", "⏎", "1", "5", "9"], dict(vars=rot(90, -60, 20, 30))),
    ("Solver: tissue pull test (mass)", START + ["1", "6", "↑", "⏎", "9", "9"],
     dict(vars={"X": (250 / 1000 * 9.81 / 15) / 0.25})),
    ("Solver: tissue pull test (force)", START + ["1", "6", "↓", "⏎", "3", "↑", "↑", "⏎", "9", "9"],
     dict(vars={"X": (3 / 15) / 0.25})),
    ("Solver: hollow femur Lesson 3 (Lp 400, ro 15, ri 10)", START + ["1", "5", "↑", "⏎", "3", "9"],
     dict(vars={"S": 100000 * 15 / (math.pi / 4 * (15 ** 4 - 10 ** 4)), "I": math.pi / 4 * (15 ** 4 - 10 ** 4)})),
    ("Solver: rectangle plate P15 (b 6, t 4, F 300, Lp 25)",
     START + ["1", "5", "⏎", "300", "↓", "⏎", "25", "↓", "⏎", "0", "↓", "⏎", "0", "↓", "⏎", "6", "↓", "⏎", "4", "↓", "↓", "⏎", "250", "↓", "⏎", "3", "9"],
     dict(vars={"S": 300 * 25 / 4 * 2 / 32})),
    ("Solver: bending with M given (P3 solid, M 150000 N mm)",
     START + ["1", "5", "⏎", "0", "↓", "⏎", "0", "↓", "⏎", "50.46", "↓", "⏎", "0", "↓", "↓", "↓", "⏎", "150000", "↓", "⏎", "0", "↓", "⏎", "3", "9"],
     dict(vars={"S": 150000 * 50.46 / (math.pi / 4 * 50.46 ** 4)})),
    ("Solver: true vs engineering P12", START + ["1", "7", "↑", "⏎", "9", "9"],
     dict(vars={"E": 0.36, "F": math.log(6.8 / 5), "C": 50.0, "D": 500 / 7.2})),
    ("Solver: true vs eng, area from volume", START + ["1", "7", "↑", "↑", "⏎", "0", "↑", "⏎", "0", "↓", "↓", "⏎", "9", "9"],
     dict(vars={"D": 500 / (10 * 5 / 6.8)})),
    ("Solver: E from 2 points P13", START + ["1", "8", "1", "↑", "⏎", "9", "9"],
     dict(vars={"E": 350.0, "F": 0.24 - 45 / 350})),
    ("Solver: tendon check P6", START + ["1", "8", "2", "↑", "⏎", "9", "9"],
     dict(vars={"S": 100 / (math.pi * 6.25), "X": 100 / (math.pi * 6.25) / 800})),
    ("Solver: Laplace Lesson 5", START + ["1", "8", "3", "↑", "⏎", "9", "9"], dict(vars={"S": 13.3 * 12 / 4})),
    ("Solver: more menu back", START + ["1", "8", "4", "9", "9"], dict()),
    ("Solver: E with equal points guard", START + ["1", "8", "1", "↓", "↓", "⏎", ".24", "↓", "⏎", "45", "↓", "⏎", "9", "9"], dict()),
    ("Solver: hollow with ri bigger than ro guard", START + ["1", "5", "↓", "↓", "↓", "⏎", "20", "↑", "↑", "↑", "↑", "⏎", "9", "9"], dict()),
    ("Bone: point outside the bone", START + ["6", "1000", "300", "1", "10", "1", "400", "0", "3", "9"], dict()),
    ("Tissue: negative width still pulls", START + ["5", "1", "1", "100", "1", "⁻5", "2", "1", "3", "9"],
     dict(vars={"L": 10.0})),
    ("Bone: negative force breaks check", START + ["6", "⁻100000", "300", "1", "10", "3", "9"], dict()),
]


def main():
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if outdir:
        outdir.mkdir(parents=True, exist_ok=True)
    fails = 0
    report = []
    for n, (name, script, exp) in enumerate(CASES):
        script = [k for k in script if k != E]  # Pause screens advance on their own
        try:
            calc = run_script(script)
            err = None
        except TIError as e:
            calc, err = None, str(e)
        ok = err is None and calc.finished and not calc.script
        notes = []
        if err:
            notes.append("ERROR " + err)
        elif not calc.finished:
            notes.append(f"did not reach Quit; script left {calc.script}")
        if calc:
            notes += ["WARN " + w for w in calc.warnings]
            for k, v in exp.get("vars", {}).items():
                got = calc.vars.get(k)
                if got is None or not math.isclose(got, v, rel_tol=1e-9, abs_tol=1e-9):
                    notes.append(f"MATH {k}: got {got}, expected {v}")
                    ok = False
            if outdir:
                for i, sh in enumerate(calc.shots):
                    sh.image.save(outdir / f"case{n:02d}_{i:02d}.png")
        ok = ok and not any(x.startswith("WARN") for x in notes)
        fails += not ok
        report.append((name, ok, notes, calc))
        print(("PASS " if ok else "FAIL ") + name)
        for x in notes:
            print("   ", x)
    print(f"\n{len(CASES) - fails}/{len(CASES)} cases passed")
    return report


if __name__ == "__main__":
    main()
