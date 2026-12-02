"""Build MOHR.8xp from src/MOHR.txt.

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

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src" / "MOHR.txt"
OUT = ROOT / "MOHR.8xp"
NAME = "MOHR"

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


if __name__ == "__main__":
    if len(sys.argv) > 2 and not sys.argv[1].startswith("--"):
        SRC = ROOT / "src" / f"{sys.argv[1]}.txt"
        OUT = ROOT / f"{sys.argv[1]}.8xp"
        NAME = sys.argv[1]
    prog, size = build()
    print(f"built {OUT} ({size} bytes of tokens)")
    if "--dump" in sys.argv:
        print(prog.string())
