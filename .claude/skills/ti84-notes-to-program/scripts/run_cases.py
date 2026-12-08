"""Run key-press test cases against a built .8xp in the simulator.

Usage: python3 run_cases.py PROGRAM.8xp CASES.py [--shots DIR] [--quiet]

CASES.py defines CASES = [(name, keys, expect), ...]
  keys:   what the student presses. Menu picks are digits "1".."9", Input values are
          TI expressions ("⁻5", "2ᴇ6"), getKey presses are "↑" "↓" "⏎" "CLR".
          "ENTER" is ignored (Pause screens advance on their own).
  expect: dict with any of
          vars    = {"A": 5.0, ...}   final variable values, from an INDEPENDENT
                                       Python formula, never copied from the program
          screens = ["83.541", ...]    text that must appear on some home screen
          absent  = ["ERR", ...]       text that must not appear on any screen
          finish  = False              set when the script is meant to stop early
A case passes only if: no TI error, no simulator warning (text off screen,
Goto out of a block), every key was used, the program reached its end, and
every expectation holds.
"""
import importlib.util
import re
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sim import TIError, run_script  # noqa: E402


def load_cases(path):
    spec = importlib.util.spec_from_file_location("cases", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CASES


def run(program, cases, shots=None, quiet=False):
    fails = 0
    results = []
    for n, (name, keys, exp) in enumerate(cases):
        keys = [k for k in keys if k != "ENTER"]
        try:
            calc, err = run_script(["ENTER"] + keys, path=program), None
        except TIError as e:
            calc, err = None, str(e)
        notes = []
        if err:
            notes.append("ERROR " + err)
        if calc:
            if exp.get("finish", True) and not calc.finished:
                notes.append(f"did not reach the end; keys left {calc.script}")
            if exp.get("finish", True) and calc.script:
                notes.append(f"unused keys {calc.script}")
            notes += ["WARN " + w for w in calc.warnings]
            for k, v in exp.get("vars", {}).items():
                got = calc.vars.get(k)
                if got is None or not math.isclose(got, v, rel_tol=1e-9, abs_tol=1e-12):
                    notes.append(f"MATH {k}: got {got}, expected {v}")
            text = "\n".join(line for s in calc.shots for line in (s.text or []))
            for want in exp.get("screens", []):
                if want not in text:
                    notes.append(f"SCREEN missing {want!r}")
            for bad in exp.get("absent", []):
                if bad in text:
                    notes.append(f"SCREEN shows forbidden {bad!r}")
            if shots:
                Path(shots).mkdir(parents=True, exist_ok=True)
                for i, sh in enumerate(calc.shots):
                    tag = re.sub(r"[^A-Za-z0-9]+", "-", sh.label).strip("-")[:30]
                    sh.image.save(Path(shots) / f"case{n:02d}_{i:02d}_{tag}.png")
        ok = not notes
        fails += not ok
        results.append((name, ok, notes))
        if not quiet or not ok:
            print(("PASS " if ok else "FAIL ") + name)
            for x in notes:
                print("    " + x)
    print(f"{len(cases) - fails}/{len(cases)} cases passed")
    return fails, results


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 2:
        raise SystemExit(__doc__)
    shots = argv[argv.index("--shots") + 1] if "--shots" in argv else None
    fails, _ = run(argv[0], load_cases(argv[1]), shots, "--quiet" in argv)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
