"""Static checks for TI-84 Plus CE TI-BASIC source, based on real-hardware failures.

Usage: python3 lint.py SOURCE.txt        (exit code 1 if any ERROR)

Every rule below exists because it broke on a real calculator or was caught
in review while building MOHR. See reference/lessons-learned.md.
"""
import re
import sys

ERRORS, WARNINGS = [], []


def err(n, msg):
    ERRORS.append(f"line {n}: ERROR {msg}")


def warn(n, msg):
    WARNINGS.append(f"line {n}: warning {msg}")


def strings_in(line):
    return re.findall(r'"([^"]*)"', line)


def code_only(line):
    """The line with string contents removed (quotes kept)."""
    return re.sub(r'"[^"]*"', '""', line)


BANNED = [
    (r"\bsub\(", "sub( gave ERR:INVALID DIM on the real CE (MOHR v4). Print each label with its own Output( or store it with If-chains into a Str var."),
    (r"\b(max|min)\(\{", "list-style max({..})/min({..}) gave ERR:DOMAIN on the real CE (MOHR v3). Clamp with If checks instead."),
    (r"\btoString\(|\beval\(", "toString(/eval( need CE OS 5.2+. Output( the number in its own call instead."),
    (r"\bAsm\(|\bArchive\b|\bUnArchive\b|\bDelVar\s+(?!ʟ)", "do not touch assembly, archive, or delete the user's variables (only your own custom lists)."),
]

def untokenizable(text):
    """Characters in a string that the build cannot turn into calculator tokens."""
    try:
        from tivars.models import TI_84PCE
        from tivars.tokenizer.encoder import encode
    except ImportError:
        return []
    trie = TI_84PCE.tokens.tries["en"]
    bad = []
    for ch in sorted(set(text)):
        if ch in "π√" or ch in "⁻¹":
            continue  # build.py swaps these in strings
        try:
            encode(f'"{ch}"', trie=trie, mode="smart")
        except Exception:  # noqa: BLE001
            bad.append(ch)
    return bad


HEADER_MODES = ["Normal", "Float", "Real", "Func", "DEC", "Full"]


def lint(path):
    lines = open(path, encoding="utf-8").read().split("\n")
    labels = {}
    stack = []  # open blocks: (kind, line)
    header = lines[:20]
    for m in HEADER_MODES:
        if m not in [l.strip() for l in header]:
            err(1, f"program must set {m} mode in its first lines (her calculator was in a+bi mode; FRAC, Sci and Par modes also break screens)")
    if not any(l.strip() in ("Degree", "Radian") for l in header):
        err(1, "program must set Degree (or Radian) at the start")

    for n, raw in enumerate(lines, 1):
        line = raw.rstrip()
        code = code_only(line)
        if line.startswith(":"):
            err(n, "do not start lines with ':' (it is tokenized as a character)")
        for s in strings_in(line):
            if "→" in s:
                err(n, "'→' inside a string ends the string on the calculator")
            for ch in untokenizable(s.replace("→", "")):
                err(n, f"character {ch!r} has no calculator token (use +/-, about, ×, / instead of ±, ≈, ·, ÷)")
        for pat, msg in BANNED:
            if re.search(pat, code):
                err(n, msg)
        # unary minus written with the subtraction sign
        if re.search(r'(^|[(,→=<>≤≥≠{*/^]|\bIf |\bThen)\s*-\s*[\dA-Zθ.(]', code) or re.search(r'^-', code):
            err(n, "negative numbers need ⁻ (the (-) key), not - (subtraction): ERR:SYNTAX")
        # labels
        m = re.fullmatch(r"Lbl (\S+)", line)
        if m:
            name = m.group(1)
            if not re.fullmatch(r"[A-Z0-9θ]{1,2}", name):
                err(n, f"label {name!r} must be 1-2 chars from A-Z, 0-9, θ")
            if name in labels:
                err(n, f"duplicate label {name}")
            labels[name] = n
        # blocks and jumps
        if line == "Then" or line.startswith(("For(", "While ", "Repeat ")):
            stack.append((line.split("(")[0].split(" ")[0], n))
        elif line == "End":
            if not stack:
                err(n, "End without an open block")
            else:
                stack.pop()
        elif line.startswith(("Goto ", "Menu(")) and stack:
            err(n, f"{line.split('(')[0].split(' ')[0]} inside an open {stack[-1][0]} block (opened line {stack[-1][1]}) leaks memory -> ERR:MEMORY")
        # window stores: widen first so Xmin < Xmax at every moment
        if re.search(r"→Xmin$", line) and "1ᴇ50" not in line:
            near = lines[max(0, n - 7):n - 1]
            if not any("1ᴇ50→Xmax" in l for l in near):
                warn(n, "store ⁻1ᴇ50→Xmin, 1ᴇ50→Xmax, ⁻1ᴇ50→Ymin, 1ᴇ50→Ymax first, so Xmin is never ≥ Xmax while the window changes")
        # Output( bounds
        m = re.match(r'Output\((\d+),(\d+),"([^"]*)"\)$', line)
        if m:
            r, c, s = int(m.group(1)), int(m.group(2)), m.group(3)
            if not (1 <= r <= 10 and 1 <= c <= 26):
                err(n, f"Output({r},{c}) outside the 10x26 home screen")
            elif c - 1 + len(s) > 26:
                err(n, f"Output text runs past column 26 ({c - 1 + len(s)} chars): {s!r}")
        m = re.match(r"Output\((\d+),(\d+),", line)
        if m and not (1 <= int(m.group(1)) <= 10 and 1 <= int(m.group(2)) <= 26):
            err(n, "Output( row/col out of range")
        if re.match(r"Output\(\d+,(\d+),.*round\(", line) and int(re.match(r"Output\(\d+,(\d+)", line).group(1)) > 17:
            warn(n, "a rounded number starting after column 17 can wrap onto the next row")
        # Disp / Input literal width
        for s in strings_in(line) if line.startswith(("Disp ", "Input ")) else []:
            if len(s) > 26:
                err(n, f"text longer than 26 characters: {s!r}")
        # Text( on the graph screen
        m = re.match(r"Text\((\d+),(\d+),", line)
        if m:
            r, c = int(m.group(1)), int(m.group(2))
            if r > 148:
                err(n, f"Text( row {r} > 148: ERR:DOMAIN on the real CE (MOHR v1 crashed at row 152)")
            if c > 230:
                warn(n, f"Text( column {c}: keep constant text at column 230 or less (about 9 px per character must fit before 264)")
        if line.startswith("Text("):
            depth, nargs = 0, 1
            for ch in code[5:]:
                if ch in "({[":
                    depth += 1
                elif ch in ")}]":
                    depth -= 1
                elif ch == "," and depth == 0:
                    nargs += 1
            if nargs > 3:
                warn(n, "Text( with several values: use one value per Text( call (the proven-safe form)")
            if not re.match(r"Text\(\d+,\d+,", line):
                warn(n, "Text( with a computed position: clamp row to 32..118 (≤134 at most) and column to 2..210 with If checks, then iPart(")
        # Menu(
        if line.startswith("Menu("):
            parts = strings_in(line)
            targets = re.findall(r'",([A-Z0-9θ]{1,2})(?=,|\)|$)', line)
            title, items = parts[0], parts[1:]
            if len(title) > 26:
                err(n, "Menu title over 26 characters")
            if len(items) > 9:
                err(n, "Menu has more than 9 items")
            for it in items:
                if len(it) > 24:
                    err(n, f"Menu item over 24 characters: {it!r}")
                if re.match(r"\d\s", it):
                    err(n, f"Menu item {it!r} starts with a number; the calculator adds 1:, 2: itself")
            if len(targets) != len(items):
                warn(n, "could not match every Menu item to a label")
        # Input right after ClrHome+Output (Input writes at row 1)
        if line.startswith("Input ") and n > 1:
            prev = [l for l in lines[max(0, n - 8):n - 1]]
            if any(p.startswith("Output(1,") for p in prev) and not any(p.startswith("Disp") for p in prev):
                warn(n, "Input after Output(1,..) prints over row 1. Use Disp for header lines before Input.")

    for kind, n in stack:
        err(n, f"{kind} block never closed with End")
    src = "\n".join(lines)
    for t in re.findall(r"(?m)^Goto (\S+)$", src) + re.findall(r'",([A-Z0-9θ]{1,2})(?=,|\))', src):
        if t not in labels:
            err(0, f"jump to missing label {t}")
    return ERRORS, WARNINGS


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        raise SystemExit(__doc__)
    errors, warnings = lint(argv[0])
    for w in warnings:
        print(w)
    for e in errors:
        print(e)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
