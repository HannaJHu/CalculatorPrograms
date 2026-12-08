"""Generate the Exam Solver section (givens forms) of a TI-84 Plus CE program.

Uses only constructs proven on the real calculator (MOHR v5): no sub(, no
list-style max/min, labels printed with Output(, Goto only outside blocks.

Usage from Python:
    from make_solver import solver_code
    code = solver_code(FORMS, list_name="MOHR", back_label="0")
where FORMS is a list of dicts, one per problem type found on past exams:
    {"menu": "STRESS ELEMENT",            # menu text, <= 24 chars, no leading number
     "title": "STRESS ELEMENT GIVENS",    # form title, <= 26 chars
     "rows": ["σ₁₁ (normal x)", ...],     # 1-8 labels, each <= 14 chars, with units
     "defaults": [90, -60, 20],           # the class example, used the first time
     "solve": "K1"}                       # label of YOUR solve block
Your solve block reads row k of form f as ʟ<list>(8(f-1)+k), shows the answers,
then ends with Goto JM (or another menu). Variables used by the engine:
I D J N P X Y, Str4, Str5, ʟ<list> and the defaults list ʟ<first 4 letters>D
(for list "MOHR" that is ʟMOHD: delete it on Quit with DelVar). CLEAR on a form
returns to JM. If every value of a form is 0, the form reloads the class example.

Command line: python3 make_solver.py demo   (prints a demo section)
"""
import sys


def num(v):
    s = repr(float(v)) if not float(v).is_integer() else str(int(v))
    if s.startswith("0."):
        s = s[1:]
    return s.replace("-", "⁻")


def solver_code(forms, list_name="SOLV", back_label="0", menu_title="EXAM SOLVER"):
    if not 1 <= len(forms) <= 16:
        raise ValueError("1-16 forms")
    if not (1 <= len(list_name) <= 5 and list_name.isalnum() and list_name[0].isalpha()):
        raise ValueError("list name: 1-5 letters/digits")
    L = "ʟ" + list_name
    LD = "ʟ" + (list_name[:4] + "D")
    out = []
    labels = [f"J{i + 1}" if i < 9 else f"J{chr(ord('A') + i - 9)}" for i in range(len(forms))]
    for f in forms:
        if len(f["menu"]) > 24 or f["menu"][:1].isdigit():
            raise ValueError(f"menu text {f['menu']!r}: <= 24 chars, no leading number")
        if len(f["title"]) > 26:
            raise ValueError(f"title {f['title']!r} > 26 chars")
        if not 1 <= len(f["rows"]) <= 8 or any(len(r) > 14 for r in f["rows"]):
            raise ValueError(f"rows of {f['title']!r}: 1-8 labels, each <= 14 chars")
        if len(f["defaults"]) != len(f["rows"]):
            raise ValueError(f"defaults of {f['title']!r} must match rows")
        for r in f["rows"]:
            if "→" in r or '"' in r:
                raise ValueError("labels cannot contain → or quotes")
    # menus: up to 8 forms + MAIN MENU on page 1, the rest on MORE pages
    pages, rest = [], list(zip(forms, labels))
    while rest:
        take = 8 if len(rest) <= 8 + (1 if not pages else 0) else 7
        pages.append(rest[:take])
        rest = rest[take:]
    for pi, page in enumerate(pages):
        name = "JM" if pi == 0 else f"M{pi}"
        items = [f'"{f["menu"]}",{lab}' for f, lab in page]
        if pi + 1 < len(pages):
            items.append(f'"MORE TYPES",M{pi + 1}')
        items.append(f'"MAIN MENU",{back_label}' if pi == 0 else '"BACK",JM')
        out += [f"Lbl {name}", f'Menu("{menu_title if pi == 0 else "MORE TYPES"}",{",".join(items)})']
    for i, (f, lab) in enumerate(zip(forms, labels)):
        out += [f"Lbl {lab}", f"{i + 1}→J", f"{8 * i}→P", f"{len(f['rows'])}→N", f'"{f["title"]}"→Str4',
                "{" + ",".join(num(v) for v in f["defaults"]) + "}→" + LD, "Goto F0"]
    out += [
        "Lbl F0", f"{8 * len(forms)}→dim({L})", "0→X", "For(Y,1,N)", f"X+abs({L}(P+Y))→X", "End",
        "If X=0", "Then", "For(Y,1,N)", f"{LD}(Y)→{L}(P+Y)", "End", "End",
        "1→I", "1→D", "0→Y", "Repeat Y", "If D", "Then", "ClrHome", "Output(1,1,Str4)",
        "For(X,1,N)", f"Output(X+1,16,round({L}(P+X),6))", "End",
    ]
    for i, f in enumerate(forms):
        out += [f"If J={i + 1}", "Then"] + [f'Output({r + 2},2,"{t}")' for r, t in enumerate(f["rows"])] + ["End"]
    out += [
        'Output(10,2,"SOLVE ►")', 'Output(10,12,"↑↓ ENTER=edit")', "0→D", "End",
        'Output(I+1+(I>N)(8-N),1,"►")', "0→X", "Repeat X", "getKey→X", "End",
        'Output(I+1+(I>N)(8-N),1," ")',
        "If X=25", "I-1→I", "If X=34", "I+1→I", "If I<1", "N+1→I", "If I>N+1", "1→I",
        "If X=45", "2→Y", "If X=105 and I=N+1", "1→Y",
        "If X=105 and I≤N", "Then", "ClrHome", 'Disp "TYPE A NEW VALUE FOR:"',
    ]
    for i, f in enumerate(forms):
        for r, t in enumerate(f["rows"]):
            out += [f"If J={i + 1} and I={r + 1}", f'"{t}"→Str5']
    out += ["Disp Str5", 'Disp "It is now:"', f"Disp {L}(P+I)", 'Disp "Negative: use (⁻) key"',
            'Input "New value = ",X', f"X→{L}(P+I)", "1→D", "End", "End",
            "If Y=2", "Goto JM"]
    for i, f in enumerate(forms):
        out += [f"If J={i + 1}", f"Goto {f['solve']}"]
    out += ["Goto JM"]
    return "\n".join(out) + "\n"


DEMO = [
    {"menu": "HOOKE'S LAW", "title": "HOOKE'S LAW GIVENS", "rows": ["E (MPa)", "strain ε"],
     "defaults": [800, 0.0064], "solve": "K1"},
    {"menu": "STRESS F/A", "title": "STRESS GIVENS", "rows": ["F (N)", "A (mm²)"],
     "defaults": [100, 19.63], "solve": "K2"},
]

if __name__ == "__main__":
    if sys.argv[1:] == ["demo"]:
        print(solver_code(DEMO, "DEMO"))
    else:
        print(__doc__)
