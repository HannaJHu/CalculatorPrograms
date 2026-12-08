"""Tests for the ti84-notes-to-program skill.

These do not just re-read what the program says. They:
1. build the real .8xp and check it decodes back to the source,
2. run real key presses and compare answers with independent physics formulas,
3. plant each bug that actually happened (or was caught in review) into a copy of
   the proven-working MOHR v5 program and check that the lint, the build, the
   simulator or the math tests catch it. If a planted bug is NOT caught, the
   checks are too weak and the test fails.

Run: python3 -m pytest -q tests/
"""
import math
import shutil
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import build  # noqa: E402
import lint  # noqa: E402
import run_cases  # noqa: E402

EXAMPLE = SKILL / "examples" / "mohr" / "MOHR.txt"
CASES = run_cases.load_cases(SKILL / "examples" / "mohr" / "cases_mohr.py")


def make(tmp_path, src_text, name="MOHR"):
    src = tmp_path / f"{name}.txt"
    src.write_text(src_text, encoding="utf-8")
    out = build.main([str(src), "--name", name, "--out", str(tmp_path / f"{name}.8xp")])
    return out


def lint_errors(tmp_path, src_text):
    p = tmp_path / "lint.txt"
    p.write_text(src_text, encoding="utf-8")
    lint.ERRORS.clear()
    lint.WARNINGS.clear()
    errors, _ = lint.lint(p)
    return list(errors)


def mutate(text, old, new, count=1):
    assert text.count(old) >= count, f"mutation target missing: {old!r}"
    return text.replace(old, new, count)


def failing_cases(tmp_path, src_text, only=None):
    prog = make(tmp_path, src_text)
    cases = [c for c in CASES if only is None or any(o in c[0] for o in only)]
    fails, results = run_cases.run(prog, cases, quiet=True)
    return fails, results


GOOD = EXAMPLE.read_text(encoding="utf-8")


# ---------------------------------------------------------------- baseline
def test_proven_program_builds_and_round_trips(tmp_path):
    from tivars.types import TIProgram
    out = make(tmp_path, GOOD)
    back = TIProgram.open(str(out)).string().replace("\\'", "'").split("\n")
    src = GOOD.rstrip("\n").split("\n")
    norm = lambda l: l.rstrip(" ").replace("sqrt(", "√(").replace("pi", "π")  # noqa: E731
    assert [norm(l) for l in back] == [norm(l) for l in src]


def test_proven_program_lints_clean(tmp_path):
    assert lint_errors(tmp_path, GOOD) == []


def test_all_example_cases_pass(tmp_path):
    fails, results = failing_cases(tmp_path, GOOD)
    assert fails == 0, [r for r in results if not r[1]]


def test_answers_match_independent_physics(tmp_path):
    """Class quiz σ = [[90,20],[20,-60]]: σ1 ≈ 93, σ2 ≈ -63, τmax ≈ 78, θp ≈ 7.5° (Class 17/18 key)."""
    from sim import run_script
    prog = make(tmp_path, GOOD)
    c = run_script(["ENTER", "1", "1", "⏎", "90", "↓", "⏎", "⁻60", "↓", "⏎", "20", "↓", "⏎", "6", "9"], path=prog)
    assert c.finished
    r = math.sqrt(((90 - -60) / 2) ** 2 + 20 ** 2)          # independent: half-difference, then radius
    assert math.isclose(c.vars["E"], 15 + r) and math.isclose(c.vars["F"], 15 - r) and math.isclose(c.vars["R"], r)
    assert math.isclose(c.vars["θ"], math.degrees(math.atan2(20, 75)) / 2)
    assert round(c.vars["E"]) == 93 and round(c.vars["F"]) == -63 and round(c.vars["R"]) == 78  # class key


# ---------------------------------------------------------------- build checks
def test_build_rejects_command_spelled_as_letters(tmp_path):
    # Real bug: "AxesOn", "Pause", "FnOff", "PlotsOff" without the trailing space
    # were stored as lowercase letters -> ERR:SYNTAX on the calculator.
    with pytest.raises(SystemExit):
        make(tmp_path, "ClrHome\nAxesOn\n")


def test_build_rejects_arrow_inside_string(tmp_path):
    with pytest.raises(SystemExit):
        make(tmp_path, 'Disp "2-WAY PULL → MOHR"\n')


# ---------------------------------------------------------------- lint catches every real bug
LINT_BUGS = [
    ("Text row 152 (v1 crash: ERR:DOMAIN)", 'Text(134,2,"τmax=")', 'Text(152,2,"τmax=")', "row"),
    ("sub( (v4 crash: ERR:INVALID DIM)", "Disp Str5", "Disp sub(Str5,1,3)", "sub("),
    ("list max/min (v3 crash: ERR:DOMAIN)", "If I<32\n32→I\nIf I>118\n118→I", "max({32,min({118,I})})→I", "max("),
    ("Menu item with its own number (shows 1:1)", '"STRESS ELEMENT",J1', '"1 STRESS ELEMENT",J1', "starts with a number"),
    ("Output past column 26", 'Output(1,1,"STRESS MOHR\'S CIRCLE")', 'Output(1,10,"STRESS MOHR\'S CIRCLE")', "column 26"),
    ("arrow inside a string", 'Output(1,1,"STRESS MOHR\'S CIRCLE")', 'Output(1,1,"σ → ε")', "→"),
    ("minus used as negative sign", "⁻1ᴇ50→Xmin", "-1ᴇ50→Xmin", "negative"),
    ("Goto inside Then (memory leak)", "If K=3\nThen\nPt-On(P,U,2,BROWN)", "If K=3\nThen\nGoto R0\nPt-On(P,U,2,BROWN)", "leaks memory"),
    ("duplicate label", "Lbl R0\n", "Lbl R0\nLbl R0\n", "duplicate"),
]


@pytest.mark.parametrize("name,old,new,keyword", LINT_BUGS, ids=[b[0] for b in LINT_BUGS])
def test_lint_catches_real_bug(tmp_path, name, old, new, keyword):
    errors = lint_errors(tmp_path, mutate(GOOD, old, new))
    assert any(keyword in e for e in errors), f"lint missed: {name}\n{errors}"


# ---------------------------------------------------------------- simulator catches hardware failures
SIM_BUGS = [
    ("Text row 152", 'Text(134,2,"τmax=")', 'Text(152,2,"τmax=")', ["class quiz"]),
    ("list-style max/min", "If I<32\n32→I\nIf I>118\n118→I", "max({32,min({118,I})})→I", ["class quiz"]),
    ("sub( in form labels", "Disp Str5", "Disp sub(Str5,1,3)", ["edit givens"]),
]


@pytest.mark.parametrize("name,old,new,only", SIM_BUGS, ids=[b[0] for b in SIM_BUGS])
def test_simulator_fails_like_the_real_calculator(tmp_path, name, old, new, only):
    fails, results = failing_cases(tmp_path, mutate(GOOD, old, new), only)
    assert fails > 0, f"simulator did not reproduce the real-hardware failure: {name}"


# ---------------------------------------------------------------- math tests catch wrong physics
MATH_BUGS = [
    ("radius uses plus (the in-class mistake)", "(A-B)/2→H", "(A+B)/2→H", ["class quiz"]),
    ("angle arguments swapped", "R►Pθ(H,C)→T", "R►Pθ(C,H)→T", ["class quiz"]),
    ("strain shown with too few digits (rounded to 0)", "7→L", "4→L", ["Strain: engineering"]),
    ("Young's modulus upside down", "L/Y→X", "Y/L→X", ["Young"]),
    ("bending uses diameter not radius", "abs(R)→G", "2abs(R)→G", ["hollow femur"]),
]


@pytest.mark.parametrize("name,old,new,only", MATH_BUGS, ids=[b[0] for b in MATH_BUGS])
def test_math_tests_catch_wrong_physics(tmp_path, name, old, new, only):
    fails, results = failing_cases(tmp_path, mutate(GOOD, old, new), only)
    assert fails > 0, f"tests did not notice: {name}"


# ---------------------------------------------------------------- generator for new programs
HEADER = """ClrHome
Degree
Normal
Real
Func
DEC
Float
Full
StoreGDB 9
Lbl 0
Menu("DEMO GUIDE","EXAM SOLVER",JM,"QUIT",Q)
"""
SOLVES = """Lbl K1
ʟDEMO(1)*ʟDEMO(2)→S
ClrHome
Output(1,1,"σ = E ε =")
Output(1,11,round(S,5))
Output(10,1,"         [ENTER] menu ►")
Pause 
Goto JM
Lbl K2
If ʟDEMO(10)=0
Goto JM
ʟDEMO(9)/ʟDEMO(10)→S
ClrHome
Output(1,1,"σ = F/A =")
Output(1,11,round(S,5))
Output(10,1,"         [ENTER] menu ►")
Pause 
Goto JM
Lbl Q
DelVar ʟDEMD
RecallGDB 9
ClrHome
Output(1,1,"Done")
"""


def demo_program():
    from make_solver import DEMO, solver_code
    return HEADER + solver_code(DEMO, "DEMO") + SOLVES


def test_generated_solver_lints_builds_and_solves(tmp_path):
    from sim import run_script
    src = demo_program()
    assert lint_errors(tmp_path, src) == []
    prog = make(tmp_path, src, "DEMO")
    # defaults: E=800 MPa, ε=0.0064 -> σ = 5.12 MPa (independent: 800*0.0064)
    c = run_script(["1", "1", "↑", "⏎", "3", "2"], path=prog)
    assert c.finished and not c.warnings
    assert math.isclose(c.vars["S"], 800 * 0.0064)
    # edit: F = 250 N on A = 50 mm² -> 5 MPa, typed through the form
    c = run_script(["1", "2", "⏎", "250", "↓", "⏎", "50", "↓", "⏎", "3", "2"], path=prog)
    assert c.finished and math.isclose(c.vars["S"], 5.0)
    shown = "\n".join(l for s in c.shots for l in (s.text or []))
    assert "σ = F/A = 5" in shown and "F (N)" in shown


def test_generated_solver_rejects_bad_specs():
    from make_solver import solver_code
    bad = [{"menu": "1 STRESS", "title": "T", "rows": ["a"], "defaults": [1], "solve": "K1"},
           {"menu": "S", "title": "T", "rows": ["a label longer than 14"], "defaults": [1], "solve": "K1"},
           {"menu": "S", "title": "T", "rows": ["a", "b"], "defaults": [1], "solve": "K1"}]
    for f in bad:
        with pytest.raises(ValueError):
            solver_code([f], "DEMO")


# ---------------------------------------------------------------- debug-program maker
SETUP = ['80→A', '20→B', '15→C', '1→K', '4→L', '"σ"→Str1', '"τ"→Str2', '(A+B)/2→D', '(A-B)/2→H',
         'sqrt(H²+C²)→R', 'D+R→E', 'D-R→F', 'R►Pθ(H,C)→T']


def run_debug(tmp_path, src_text):
    import sim
    from make_debug import make_debug
    lines, n = make_debug(src_text.rstrip("\n").split("\n"), "Lbl G1", "DispGraph", SETUP)
    prog = make(tmp_path, "\n".join(lines) + "\n", "MOHRDBG")
    calc = sim.Calc(sim.load_program(prog), ["ENTER", "ENTER"])
    try:
        calc.run()
        return calc, None
    except sim.TIError as e:
        return calc, str(e)


def last_number(calc):
    nums = [r.strip() for r in ("".join(row) for row in calc.home) if r.strip().isdigit()]
    return int(nums[-1]) if nums else None


def test_debug_program_runs_clean_on_good_code(tmp_path):
    calc, err = run_debug(tmp_path, GOOD)
    assert err is None and calc.finished


def test_debug_program_points_at_the_bad_line(tmp_path):
    bad = mutate(GOOD, 'Text(134,2,"τmax=")', 'Text(152,2,"τmax=")')
    calc, err = run_debug(tmp_path, bad)
    assert err and "152" in err
    from make_debug import make_debug
    lines, _ = make_debug(bad.rstrip("\n").split("\n"), "Lbl G1", "DispGraph", SETUP)
    k = last_number(calc)
    # the line right after "Disp k" (skipping a single-line If) is the failing Text(152,...)
    i = lines.index(f"Disp {k}")
    assert "Text(152" in lines[i + 1] or "Text(152" in lines[i + 2]


# ---------------------------------------------------------------- the three fixes the audit found unguarded
def test_removing_real_mode_is_caught(tmp_path):
    errors = lint_errors(tmp_path, mutate(GOOD, "Normal\nReal\n", "Normal\n"))
    assert any("Real" in e for e in errors)


def test_removing_window_widen_is_caught(tmp_path):
    bad = mutate(GOOD, "⁻1ᴇ50→Xmin\n1ᴇ50→Xmax\n⁻1ᴇ50→Ymin\n1ᴇ50→Ymax\n", "")
    fails, _ = failing_cases(tmp_path, bad, ["window moves"])
    assert fails > 0


def test_removing_whole_number_rounding_of_label_position_is_caught(tmp_path):
    # Text( positions must be whole numbers on the real CE (tibasicdev: ERR:DOMAIN otherwise)
    bad = mutate(GOOD, "iPart(O)→O\n", "", count=1)
    fails, _ = failing_cases(tmp_path, bad, ["class quiz"])
    assert fails > 0


MORE_LINT = [
    ("10-item Menu", 'Menu("BONE RESULTS","STRESS AT x AND y",5X,', 'Menu("BONE RESULTS","A",5X,"B",5X,"C",5X,"D",5X,"E",5X,"F",5X,"G",5X,"STRESS AT x AND y",5X,', "more than 9"),
    ("Goto inside For(", "For(Y,1,N)\nX+abs(ʟMOHR(P+Y))→X", "For(Y,1,N)\nGoto JM\nX+abs(ʟMOHR(P+Y))→X", "leaks memory"),
    ("÷ in a string", 'Output(1,1,"STRESS MOHR\'S CIRCLE")', 'Output(1,1,"a ÷ b")', "no calculator token"),
    ("times-minus", "M-132S→Xmin", "M*-132S→Xmin", "negative"),
]


@pytest.mark.parametrize("name,old,new,keyword", MORE_LINT, ids=[b[0] for b in MORE_LINT])
def test_lint_catches_more(tmp_path, name, old, new, keyword):
    errors = lint_errors(tmp_path, mutate(GOOD, old, new))
    assert any(keyword in e for e in errors), f"lint missed: {name}\n{errors}"


def test_example_preview_and_guide_scripts_still_match_the_program(tmp_path):
    """The gallery and study-guide key scripts must still walk the real menus (they went stale once)."""
    import importlib.util
    from sim import run_script
    ex = SKILL / "examples" / "mohr"
    old_argv = sys.argv
    sys.argv = ["x", str(tmp_path / "out")]
    try:
        for mod_name in ("gallery", "guide_shots"):
            spec = importlib.util.spec_from_file_location(mod_name, ex / f"{mod_name}.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            scripts = ([s[2] for s in mod.SECTIONS] if mod_name == "gallery" else list(mod.CASES.values()))
            for keys in scripts:
                c = run_script(["ENTER"] + keys, path=ex / "MOHR.8xp")
                assert c.finished and not c.script and not c.warnings, (mod_name, keys)
    finally:
        sys.argv = old_argv
