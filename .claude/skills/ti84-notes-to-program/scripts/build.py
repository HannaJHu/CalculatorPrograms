"""Build a TI-84 Plus CE program (.8xp) from a TI-BASIC text file.

Usage: python3 build.py SOURCE.txt --name NAME [--out OUT.8xp] [--dump]
NAME: 1-8 capital letters/digits, starting with a letter.

Some display characters (π, √, ⁻¹) do not tokenize inside strings with tivars,
because the token table has two glyphs with the same look. We swap them for
unused stand-in tokens, encode, then swap the token bytes back.
"""
import re
import sys
from pathlib import Path

from tivars.models import TI_84PCE
from tivars.tokenizer.encoder import encode
from tivars.types import TIProgram

SRC = None
OUT = None
NAME = None

# string glyph -> (stand-in glyph, stand-in token bytes, real token bytes)
STANDINS = {
    "π": ("Ω", bytes.fromhex("bbac"), bytes.fromhex("ac")),
    "√": ("⌸", bytes.fromhex("bbf5"), bytes.fromhex("bbf4")),
    "⁻¹": ("◄", bytes.fromhex("bbeb"), bytes.fromhex("0c")),
}
TWO_BYTE_PREFIX = {0x5C, 0x5D, 0x5E, 0x60, 0x61, 0x62, 0x63, 0x7E, 0xAA, 0xBB, 0xEF}


def split_tokens(data: bytes):
    i = 0
    while i < len(data):
        n = 2 if data[i] in TWO_BYTE_PREFIX else 1
        yield data[i:i + n]
        i += n


def prep_line(line: str) -> str:
    out, in_str = [], False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == '"':
            in_str = not in_str
            out.append(ch)
            i += 1
            continue
        if in_str:
            if ch == "→":
                raise SystemExit(f"'→' inside a string ends the string on the calculator: {line}")
            if line.startswith("⁻¹", i):
                out.append(STANDINS["⁻¹"][0]); i += 2; continue
            if ch in ("π", "√"):
                out.append(STANDINS[ch][0]); i += 1; continue
        else:
            if ch in ("π", "√"):
                raise SystemExit(f"use pi / sqrt( in code, not {ch}: {line}")
        out.append(ch)
        i += 1
    return "".join(out)


def build():
    text = SRC.read_text(encoding="utf-8")
    for ch in ("Ω", "⌸", "◄"):
        if ch in text:
            raise SystemExit(f"stand-in glyph {ch} must not appear in source")
    lines = [prep_line(l) for l in text.rstrip("\n").split("\n")]
    trie = TI_84PCE.tokens.tries["en"]
    data = bytearray()
    for n, line in enumerate(lines):
        try:
            b, _ = encode(line, trie=trie, mode="smart")
        except Exception as e:  # noqa: BLE001
            raise SystemExit(f"line {n + 1}: {e}\n  {line}")
        if n:
            data += b"\x3f"  # newline token
        data += b
    swap = {v[1]: v[2] for v in STANDINS.values()}
    toks = [swap.get(t, t) for t in split_tokens(bytes(data))]
    # Safety check: a lowercase letter outside a string means a command name
    # was not recognised (the calculator would show ERR:SYNTAX).
    in_str, line_no = False, 1
    for t in toks:
        if t == b"\x3f":
            in_str, line_no = False, line_no + 1
        elif t == b"\x2a":
            in_str = not in_str
        elif t == b"\x04":
            in_str = False
        elif not in_str and len(t) == 2 and t[0] == 0xBB and 0xB0 <= t[1] <= 0xCA:
            raise SystemExit(f"line {line_no}: lowercase letter outside a string: {lines[line_no - 1]}")
    fixed = b"".join(toks)
    prog = TIProgram(name=NAME)
    prog.data = fixed
    prog.save(str(OUT), model=TI_84PCE)
    back = TIProgram.open(str(OUT))
    return back, len(fixed)


def main(argv=None):
    global SRC, OUT, NAME
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source")
    ap.add_argument("--name", required=True)
    ap.add_argument("--out")
    ap.add_argument("--dump", action="store_true")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Z][A-Z0-9]{0,7}", a.name):
        raise SystemExit("program name must be 1-8 capital letters/digits starting with a letter")
    SRC = Path(a.source)
    NAME = a.name
    OUT = Path(a.out) if a.out else SRC.with_name(NAME + ".8xp")
    prog, size = build()
    print(f"built {OUT} ({size} bytes of tokens)")
    if a.dump:
        print(prog.string())
    return OUT


if __name__ == "__main__":
    main()
