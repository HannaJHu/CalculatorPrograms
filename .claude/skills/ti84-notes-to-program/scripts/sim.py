"""A small TI-84 Plus CE TI-BASIC simulator for the subset MOHR uses.

It runs the program decoded from MOHR.8xp, follows a script of key presses,
saves a picture of each screen, and stops with a clear error on anything the
real calculator would reject (bad syntax, out-of-range Output/Text, Goto out
of a block, divide by zero, etc.).

It is a test aid, not an exact emulator: fonts and spacing are approximate.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from tivars.types import TIProgram

ROOT = Path(__file__).resolve().parent.parent
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

COLORS = {
    "BLUE": (0, 0, 255), "RED": (255, 0, 0), "BLACK": (0, 0, 0), "MAGENTA": (255, 0, 255),
    "GREEN": (0, 159, 0), "ORANGE": (255, 143, 32), "BROWN": (182, 32, 0), "NAVY": (0, 0, 134),
    "LTBLUE": (32, 182, 255), "YELLOW": (255, 255, 0), "WHITE": (255, 255, 255),
    "LTGRAY": (231, 227, 231), "MEDGRAY": (189, 190, 189), "GRAY": (140, 138, 140),
    "DARKGRAY": (82, 85, 82),
}
COLOR_NUM = {n: 10 + i for i, n in enumerate(COLORS)}
NUM_COLOR = {v: k for k, v in COLOR_NUM.items()}


class TIError(Exception):
    pass


class NeedInput(Exception):
    pass


# ---------------------------------------------------------------- formatting
def fmt(x) -> str:
    """Format a real like the calculator in Normal Float mode."""
    if isinstance(x, str):
        return x
    if x == 0:
        return "0"
    ax = abs(x)
    if ax >= 1e10 or ax < 1e-3:
        m, e = f"{x:.9e}".split("e")
        m = m.rstrip("0").rstrip(".")
        s = f"{m}ᴇ{int(e)}"
    else:
        digits = 10 - (int(math.floor(math.log10(ax))) + 1)
        s = f"{round(x, max(digits, 0)):.{max(digits, 0)}f}"
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        if s.startswith("0."):
            s = s[1:]
        elif s.startswith("-0."):
            s = "-" + s[2:]
    return s.replace("-", "⁻")


def fmt_matrix(m) -> list[str]:
    cols = list(zip(*m))
    widths = [max(len(fmt(v)) for v in c) for c in cols]
    lines = []
    for i, row in enumerate(m):
        cells = " ".join(fmt(v).rjust(w) for v, w in zip(row, widths))
        left = "[[" if i == 0 else " ["
        right = "]]" if i == len(m) - 1 else "]"
        lines.append(left + cells + right)
    return lines


# ---------------------------------------------------------------- tokenizer
FUNCS = ["ln(", "sub(", "round(", "√(", "max(", "min(", "abs(", "cos(", "sin(", "tan⁻¹(", "R►Pθ(",
         "R►Pr(", "dim(", "not(", "int(", "iPart(", "fPart("]
NAMES = ["getKey", "Xmin", "Xmax", "Ymin", "Ymax"] + [f"Str{i}" for i in range(10)]
KEYWORDS = [" and ", " or "]
TOKEN_RE = re.compile(
    "|".join([
        r'"(?P<str>[^"→]*)"?',
        r"(?P<num>(\d+\.?\d*|\.\d+)(ᴇ⁻?\d+)?)",
        r"(?P<mat>\[[A-J]\])",
        r"(?P<lst>ʟ[A-Zθ][A-Z0-9θ]{0,4})",
        "(?P<func>" + "|".join(re.escape(f) for f in FUNCS) + ")",
        "(?P<name>" + "|".join(re.escape(n) for n in NAMES) + ")",
        r"(?P<kw> and | or )",
        r"(?P<var>[A-Zθ])",
        r"(?P<pi>π)",
        r"(?P<op>≠|≤|≥|[-+*/^=<>²³ᵀ⁻(){}\[\],°])",
        r"(?P<sp> )",
    ])
)


def tokenize(s: str):
    out, i = [], 0
    while i < len(s):
        m = TOKEN_RE.match(s, i)
        if not m or m.end() == i:
            raise TIError(f"ERR:SYNTAX near {s[i:i+12]!r}")
        kind = m.lastgroup
        if kind == "str" or (kind is None and s[i] == '"'):
            out.append(("str", m.group("str")))
        elif kind == "kw":
            out.append(("op", m.group(0).strip()))
        elif kind != "sp":
            out.append((kind, m.group(0)))
        i = m.end()
    return out


# ---------------------------------------------------------------- parser
PREC = {"or": 1, "and": 2, "=": 3, "≠": 3, "<": 3, ">": 3, "≤": 3, "≥": 3,
        "+": 4, "-": 4, "*": 5, "/": 5}
STARTERS = {"num", "var", "mat", "func", "name", "pi", "str", "lst"}


class Parser:
    def __init__(self, calc, toks):
        self.c, self.t, self.i = calc, toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, val=None):
        tok = self.peek()
        if val is not None and tok[1] != val:
            raise TIError(f"ERR:SYNTAX expected {val!r} got {tok[1]!r}")
        self.i += 1
        return tok

    def parse(self, minp=0):
        left = self.unary()
        while True:
            kind, val = self.peek()
            if kind == "op" and val in PREC and PREC[val] > minp:
                self.take()
                right = self.parse(PREC[val])
                left = self.binop(val, left, right)
            elif kind in STARTERS or (kind == "op" and val in ("(", "{")):
                # implicit multiplication
                if PREC["*"] <= minp:
                    break
                right = self.parse(PREC["*"])
                left = self.binop("*", left, right)
            else:
                break
        return left

    def unary(self):
        kind, val = self.peek()
        if kind == "op" and val == "⁻":
            self.take()
            v = self.unary_pow()
            return self.neg(v)
        if kind == "op" and val == "-":
            raise TIError("ERR:SYNTAX: subtraction sign used as a negative sign (use ⁻)")
        return self.unary_pow()

    def unary_pow(self):
        base = self.postfix()
        kind, val = self.peek()
        if kind == "op" and val == "^":
            self.take()
            exp = self.unary()
            return self.binop("^", base, exp)
        return base

    def postfix(self):
        v = self.primary()
        while True:
            kind, val = self.peek()
            if kind == "op" and val == "²":
                self.take(); v = self.binop("*", v, v)
            elif kind == "op" and val == "³":
                self.take(); v = self.binop("*", self.binop("*", v, v), v)
            elif kind == "op" and val == "ᵀ":
                self.take(); v = [list(r) for r in zip(*v)]
            elif kind == "op" and val == "°":
                self.take()
            else:
                return v

    def args(self):
        out = [self.parse()]
        while self.peek()[1] == ",":
            self.take(); out.append(self.parse())
        if self.peek()[1] == ")":
            self.take()
        return out

    def primary(self):
        kind, val = self.take()
        c = self.c
        if kind == "num":
            return float(val.replace("ᴇ", "e").replace("⁻", "-"))
        if kind == "str":
            return val
        if kind == "pi":
            return math.pi
        if kind == "var":
            if val not in c.vars:
                c.vars[val] = 0.0
            return c.vars[val]
        if kind == "lst":
            if val not in c.lists:
                raise TIError(f"ERR:UNDEFINED {val}")
            lst = c.lists[val]
            if self.peek()[1] == "(":
                self.take()
                (i,) = self.args()
                if not (1 <= i <= len(lst)) or i != int(i):
                    raise TIError("ERR:INVALID DIM list index")
                return lst[int(i) - 1]
            return lst[:]
        if kind == "name":
            if val == "getKey":
                return c.getkey()
            if val.startswith("Str"):
                if val not in c.strs:
                    raise TIError(f"ERR:UNDEFINED {val}")
                return c.strs[val]
            return c.window[val]
        if kind == "mat":
            if val not in c.mats:
                raise TIError(f"ERR:UNDEFINED {val}")
            m = c.mats[val]
            if self.peek()[1] == "(":
                self.take()
                r, col = self.args()
                return m[int(r) - 1][int(col) - 1]
            return [row[:] for row in m]
        if kind == "func":
            return c.call(val, self.args())
        if kind == "op" and val == "(":
            v = self.parse()
            if self.peek()[1] == ")":
                self.take()
            return v
        if kind == "op" and val == "{":
            items = [self.parse()]
            while self.peek()[1] == ",":
                self.take(); items.append(self.parse())
            if self.peek()[1] == "}":
                self.take()
            return items
        if kind == "op" and val == "[":
            rows = []
            while self.peek()[1] == "[":
                self.take()
                row = [self.parse()]
                while self.peek()[1] == ",":
                    self.take(); row.append(self.parse())
                self.take("]")
                rows.append(row)
            self.take("]")
            return rows
        raise TIError(f"ERR:SYNTAX unexpected {val!r}")

    def neg(self, v):
        if isinstance(v, list):
            return [[-x for x in r] for r in v] if v and isinstance(v[0], list) else [-x for x in v]
        return -v

    def binop(self, op, a, b):
        if isinstance(a, str) or isinstance(b, str):
            if op == "+" and isinstance(a, str) and isinstance(b, str):
                return a + b
            if op in ("=", "≠") and isinstance(a, str) and isinstance(b, str):
                return float((a == b) == (op == "="))
            raise TIError(f"ERR:DATA TYPE string with {op}")
        if isinstance(a, list) or isinstance(b, list):
            return self.c.matop(op, a, b)
        if op == "+": return a + b
        if op == "-": return a - b
        if op == "*": return a * b
        if op == "/":
            if b == 0:
                raise TIError("ERR:DIVIDE BY 0")
            return a / b
        if op == "^":
            return a ** b
        if op == "=": return float(a == b)
        if op == "≠": return float(a != b)
        if op == "<": return float(a < b)
        if op == ">": return float(a > b)
        if op == "≤": return float(a <= b)
        if op == "≥": return float(a >= b)
        if op == "and": return float(bool(a) and bool(b))
        if op == "or": return float(bool(a) or bool(b))
        raise TIError(f"op {op}")


# ---------------------------------------------------------------- calculator
@dataclass
class Shot:
    label: str
    image: Image.Image
    text: list[str] = field(default_factory=list)


class Calc:
    def __init__(self, lines, script, max_steps=200000):
        self.lines = lines
        self.script = list(script)
        self.vars = {}
        self.strs = {}
        self.lists = {}
        self.mats = {}
        self.window = {"Xmin": -10.0, "Xmax": 10.0, "Ymin": -10.0, "Ymax": 10.0}
        self.home = [[" "] * 26 for _ in range(10)]
        self.cursor = 0  # next Disp row (0-based)
        self.graph = Image.new("RGB", (265, 165), "white")
        self.drawn = False
        self.axes = True
        self.text_color = "BLUE"
        self.screen = "home"
        self.shots: list[Shot] = []
        self.warnings: list[str] = []
        self.blocks: list[str] = []
        self.labels = {}
        self.max_steps = max_steps
        self.angle = "radian"
        self.gdb = None
        self.finished = False
        for n, l in enumerate(lines):
            if l.startswith("Lbl "):
                name = l[4:]
                if name in self.labels:
                    raise TIError(f"duplicate label {name}")
                if not re.fullmatch(r"[A-Z0-9θ]{1,2}", name):
                    raise TIError(f"bad label {name}")
                self.labels[name] = n
        self.line_no = 0

    # ---- math helpers
    def trig_in(self, x):
        return math.radians(x) if self.angle == "degree" else x

    def trig_out(self, x):
        return math.degrees(x) if self.angle == "degree" else x

    def call(self, f, a):
        if f == "round(":
            v, d = (a + [9])[:2]
            if isinstance(v, list):
                return [[round(x, int(d)) for x in r] for r in v]
            return round(v, int(d))
        if f == "√(":
            if a[0] < 0:
                raise TIError("ERR:NONREAL ANS")
            return math.sqrt(a[0])
        if f == "ln(":
            if a[0] <= 0:
                raise TIError("ERR:DOMAIN ln")
            return math.log(a[0])
        if f == "abs(": return [abs(x) for x in a[0]] if isinstance(a[0], list) else abs(a[0])
        if f == "sub(":
            raise TIError("ERR:INVALID DIM: sub( failed on the real TI-84 Plus CE (MOHR v4, True vs Engineering). Do not use sub(.")
            st, i, n = a
            if i < 1 or n < 1 or i + n - 1 > len(st):
                raise TIError("ERR:DOMAIN sub(")
            return st[int(i) - 1:int(i) - 1 + int(n)]
        if f in ("max(", "min(") and isinstance(a[0], list):
            raise TIError(f"ERR:DOMAIN: list-style {f}{{...}}) failed on the real TI-84 Plus CE (MOHR v3 circle). Use If checks.")
        if f == "max(": return max(a)
        if f == "min(": return min(a)
        if f == "cos(": return math.cos(self.trig_in(a[0]))
        if f == "sin(": return math.sin(self.trig_in(a[0]))
        if f == "tan⁻¹(": return self.trig_out(math.atan(a[0]))
        if f == "R►Pθ(":
            x, y = a
            return self.trig_out(math.atan2(y, x))
        if f == "R►Pr(": return math.hypot(*a)
        if f == "not(": return float(not a[0])
        if f == "int(": return float(math.floor(a[0]))
        if f == "iPart(": return float(math.trunc(a[0]))
        raise TIError(f"unsupported {f}")

    def matop(self, op, a, b):
        isA, isB = isinstance(a, list), isinstance(b, list)
        if op == "*" and isA and isB:
            if len(a[0]) != len(b):
                raise TIError("ERR:DIM MISMATCH")
            return [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))]
                    for i in range(len(a))]
        if op == "*" and isB:
            return [[a * x for x in r] for r in b]
        if op == "*" and isA:
            return [[b * x for x in r] for r in a]
        raise TIError(f"ERR:DATA TYPE matrix {op}")

    def ev(self, s):
        p = Parser(self, tokenize(s))
        v = p.parse()
        if p.i != len(p.t):
            raise TIError(f"ERR:SYNTAX trailing {p.t[p.i:]}")
        return v

    def ev_args(self, s):
        p = Parser(self, tokenize(s))
        out = p.args()
        if p.i != len(p.t):
            raise TIError(f"ERR:SYNTAX trailing {p.t[p.i:]}")
        return out

    # ---- screen helpers
    def put(self, r, c, s, who="Output"):
        if not (1 <= r <= 10 and 1 <= c <= 26):
            raise TIError(f"ERR:DOMAIN {who}({r},{c})")
        r -= 1; c -= 1
        for ch in s:
            if r > 9:
                self.warnings.append(f"line {self.line_no+1}: text runs off the screen: {s!r}")
                break
            self.home[r][c] = ch
            c += 1
            if c > 25 and ch is not s[-1]:
                pass
            if c > 25:
                c = 0; r += 1
        if who == "Output" and (c != 0 or r != 0):
            pass

    def disp_line(self, s, right=False):
        if len(s) > 26:
            s = s[:25] + "…"
        if self.cursor > 9:
            self.home.pop(0); self.home.append([" "] * 26); self.cursor = 9
        row = [" "] * 26
        start = 26 - len(s) if right else 0
        for i, ch in enumerate(s):
            row[start + i] = ch
        self.home[self.cursor] = row
        self.cursor += 1

    def tokens_len(self, s):
        return len(s)

    def to_px(self, x, y):
        w = self.window
        dx = (w["Xmax"] - w["Xmin"]) / 264
        dy = (w["Ymax"] - w["Ymin"]) / 164
        return (x - w["Xmin"]) / dx, (w["Ymax"] - y) / dy

    # ---- snapshot
    def snap(self, label):
        if self.screen == "home":
            img = render_home(self.home)
            text = ["".join(r) for r in self.home]
        else:
            img = render_graph(self.graph)
            text = []
        self.shots.append(Shot(label, img, text))

    KEYCODES = {"↑": 25, "↓": 34, "⏎": 105, "CLR": 45}

    def getkey(self):
        if not self.script:
            raise NeedInput("script ran out at getKey")
        k = self.script[0]
        if k not in self.KEYCODES:
            raise TIError(f"script gave {k!r} but the program is waiting for a key press")
        self.snap(f"key {k}")
        self.script.pop(0)
        return float(self.KEYCODES[k])

    def next_key(self, kind, prompt=""):
        if not self.script:
            raise NeedInput(f"script ran out at {kind} {prompt}")
        k = self.script.pop(0)
        return k

    # ---- run
    def run(self):
        pc, steps = 0, 0
        while pc < len(self.lines):
            steps += 1
            if steps > self.max_steps:
                raise TIError("too many steps (endless loop?)")
            self.line_no = pc
            line = self.lines[pc]
            try:
                pc = self.exec(line, pc)
            except NeedInput:
                raise
            except TIError as e:
                raise TIError(f"line {pc+1}: {line}\n  {e}") from None
            if pc is None:
                break
        self.snap("end")
        self.finished = True

    def skip_block(self, pc, stop_at_else):
        depth = 0
        i = pc + 1
        while i < len(self.lines):
            l = self.lines[i]
            if l == "Then" or l.startswith("For(") or l.startswith("While ") or l.startswith("Repeat "):
                depth += 1
            elif l == "End":
                if depth == 0:
                    return i, "End"
                depth -= 1
            elif l == "Else" and depth == 0 and stop_at_else:
                return i, "Else"
            i += 1
        raise TIError("missing End")

    def goto(self, name):
        if name not in self.labels:
            raise TIError(f"ERR:LABEL {name}")
        if self.blocks:
            self.warnings.append(f"line {self.line_no+1}: Goto {name} from inside a block (memory leak)")
            self.blocks = []
        return self.labels[name] + 1

    def exec(self, line, pc):
        nxt = pc + 1
        if line == "" or line.startswith("Lbl "):
            return nxt
        if line.startswith("Goto "):
            return self.goto(line[5:])
        if line.startswith("If "):
            cond = self.ev(line[3:])
            then = self.lines[pc + 1] == "Then"
            if then:
                if cond:
                    self.blocks.append("If")
                    return pc + 2
                j, kind = self.skip_block(pc + 1, True)
                if kind == "Else":
                    self.blocks.append("If")
                return j + 1
            return nxt if cond else pc + 2
        if line == "Else":
            j, _ = self.skip_block(pc, False)
            self.blocks.pop()
            return j + 1
        if line == "End":
            if not self.blocks:
                raise TIError("ERR:SYNTAX End without block")
            top = self.blocks[-1]
            if isinstance(top, tuple) and top[0] == "For":
                _, var, end, start_pc = top
                self.vars[var] += 1
                if self.vars[var] <= end:
                    return start_pc + 1
                self.blocks.pop()
                return nxt
            if isinstance(top, tuple) and top[0] == "Repeat":
                _, cond, start_pc = top
                if self.ev(cond):
                    self.blocks.pop()
                    return nxt
                return start_pc + 1
            self.blocks.pop()
            return nxt
        if line.startswith("For("):
            m = re.fullmatch(r"For\(([A-Zθ]),(.*)\)?", line)
            var = m.group(1)
            a, b = self.ev_args(m.group(2).rstrip(")"))
            self.vars[var] = float(a)
            if a > b:
                j, _ = self.skip_block(pc, False)
                return j + 1
            self.blocks.append(("For", var, b, pc))
            return nxt
        if line.startswith("Repeat "):
            self.blocks.append(("Repeat", line[7:], pc))
            return nxt
        if line.startswith("DelVar ") or line in ("Normal", "Float", "Full", "Real", "Func", "DEC"):
            return nxt
        if line in ("ClrHome",):
            self.home = [[" "] * 26 for _ in range(10)]; self.cursor = 0; self.screen = "home"
            return nxt
        if line == "ClrDraw":
            self.graph = Image.new("RGB", (265, 165), "white"); self.draw_axes(); return nxt
        if line == "Degree":
            self.angle = "degree"; return nxt
        if line in ("FnOff ", "PlotsOff ", "GridOff", "LabelOff", "CoordOff", "FnOff", "PlotsOff"):
            return nxt
        if line == "AxesOn":
            self.axes = True; return nxt
        if line == "AxesOff":
            self.axes = False; return nxt
        if line.startswith("StoreGDB "):
            self.gdb = dict(self.window); return nxt
        if line.startswith("RecallGDB "):
            if self.gdb is None:
                raise TIError("ERR:UNDEFINED GDB")
            self.window = dict(self.gdb); return nxt
        if line == "DispGraph":
            self.screen = "graph"; return nxt
        if line.startswith("Pause"):
            self.snap(f"line {pc+1}")
            if not self.script:
                raise NeedInput("script ran out at Pause")
            if self.script[0] == "ENTER":
                self.script.pop(0)
            return nxt  # auto-ENTER when the script holds the next input instead
        if line.startswith("Menu("):
            return self.menu(line, pc)
        if line.startswith("Input "):
            m = re.fullmatch(r'Input "([^"]*)",([A-Zθ])', line)
            if not m:
                raise TIError("ERR:SYNTAX Input")
            self.screen = "home"
            prompt = m.group(1)
            k = self.next_key("Input", prompt)
            if k == "ENTER":
                raise TIError("script gave ENTER but Input needs a number")
            val = self.ev(k)
            self.disp_line(prompt + k)
            self.snap(f"input {prompt.strip()}")
            self.vars[m.group(2)] = float(val)
            return nxt
        if line.startswith("Disp "):
            self.screen = "home"
            for v in self.ev_args(line[5:]):
                if isinstance(v, str):
                    self.disp_line(v)
                elif isinstance(v, list):
                    for l in fmt_matrix(v):
                        self.disp_line(l)
                else:
                    self.disp_line(fmt(v), right=True)
            return nxt
        if line.startswith("Output("):
            self.screen = "home"
            a = self.ev_args(line[7:])
            r, c, v = int(a[0]), int(a[1]), a[2]
            s = v if isinstance(v, str) else fmt(v)
            if c - 1 + len(s) > 26:
                self.warnings.append(f"line {pc+1}: Output wraps to next row: {s!r} at col {c}")
            self.put(r, c, s)
            return nxt
        if line.startswith("TextColor("):
            n = line[10:].rstrip(")")
            self.text_color = n; return nxt
        if line.startswith("Text("):
            a = self.ev_args(line[5:])
            r, c = a[0], a[1]
            if not (0 <= r <= 148 and 0 <= c <= 264) or r != int(r) or c != int(c):
                raise TIError(f"ERR:DOMAIN Text({r},{c})")
            s = "".join(x if isinstance(x, str) else fmt(x) for x in a[2:])
            self.draw_text(int(r), int(c), s)
            self.screen = "graph"; return nxt
        if line.startswith("Circle("):
            a = line[7:]
            parts = self.split_color(a)
            x, y, rad = parts[0][:3]
            col = parts[1]
            self.draw_circle(x, y, rad, col)
            self.screen = "graph"; return nxt
        if line.startswith("Line("):
            parts = self.split_color(line[5:])
            x1, y1, x2, y2 = parts[0][:4]
            self.draw_line(x1, y1, x2, y2, parts[1])
            self.screen = "graph"; return nxt
        if line.startswith("Pt-On("):
            parts = self.split_color(line[6:])
            vals = parts[0]
            mark = int(vals[2]) if len(vals) > 2 else 1
            self.draw_point(vals[0], vals[1], mark, parts[1])
            self.screen = "graph"; return nxt
        if "→" in line:
            expr, target = line.rsplit("→", 1)
            val = self.ev(expr)
            self.assign(target, val)
            return nxt
        raise TIError(f"unknown statement: {line}")

    def split_color(self, argstr):
        # replace color names with markers before evaluation
        color = "BLUE"
        for name in COLORS:
            if re.search(rf"\b{name}\b", argstr):
                color = name
                argstr = re.sub(rf",{name}", ",0", argstr)
        vals = self.ev_args(argstr)
        return vals, color

    def assign(self, target, val):
        if re.fullmatch(r"[A-Zθ]", target):
            if isinstance(val, (str, list)):
                raise TIError("ERR:DATA TYPE")
            self.vars[target] = float(val)
        elif target in self.window:
            self.window[target] = float(val)
            w = self.window
            if w["Xmin"] >= w["Xmax"] or w["Ymin"] >= w["Ymax"]:
                raise TIError(f"ERR:WINDOW RANGE: storing {target} made min ≥ max (widen with ±1ᴇ50 first)")
        elif target.startswith("Str"):
            if not isinstance(val, str):
                raise TIError("ERR:DATA TYPE")
            self.strs[target] = val
        elif re.fullmatch(r"dim\(ʟ\w+\)", target):
            name = target[4:-1]
            old = self.lists.get(name, [])
            n = int(val)
            self.lists[name] = (old + [0.0] * n)[:n]
        elif re.fullmatch(r"ʟ\w+", target):
            self.lists[target] = [float(x) for x in val]
        elif re.fullmatch(r"ʟ\w+\(.*\)", target):
            name, idx = target.split("(", 1)
            (i,) = self.ev_args(idx)
            lst = self.lists.get(name)
            if lst is None or not (1 <= i <= len(lst) + 1):
                raise TIError("ERR:INVALID DIM list store")
            if i == len(lst) + 1:
                lst.append(0.0)
            lst[int(i) - 1] = float(val)
        elif re.fullmatch(r"dim\(\[[A-J]\]\)", target):
            name = target[4:7]
            r, c = int(val[0]), int(val[1])
            old = self.mats.get(name, [])
            self.mats[name] = [[(old[i][j] if i < len(old) and j < len(old[0]) else 0.0)
                                for j in range(c)] for i in range(r)]
        elif re.fullmatch(r"\[[A-J]\]", target):
            self.mats[target] = val
        elif re.fullmatch(r"\[[A-J]\]\(.*\)", target):
            name = target[:3]
            r, c = self.ev_args(target[4:])
            if name not in self.mats:
                raise TIError("ERR:UNDEFINED matrix")
            self.mats[name][int(r) - 1][int(c) - 1] = float(val)
        else:
            raise TIError(f"bad target {target}")

    def menu(self, line, pc):
        items = self.ev_args_raw_menu(line[5:])
        title, pairs = items[0], items[1:]
        if len(title) > 26:
            raise TIError("Menu title too long")
        if len(pairs) > 9:
            raise TIError("Menu has more than 9 items")
        for t, lab in pairs:
            if len(t) > 24:
                self.warnings.append(f"line {pc+1}: menu item over 24 chars: {t}")
            if lab not in self.labels:
                raise TIError(f"ERR:LABEL {lab}")
        img = render_menu(title, [t for t, _ in pairs])
        self.shots.append(Shot(f"menu {title}", img, [title] + [t for t, _ in pairs]))
        k = self.next_key("Menu", title)
        idx = (1 if k == "ENTER" else int(k)) - 1
        if not (0 <= idx < len(pairs)):
            raise TIError(f"script picked item {k} but menu has {len(pairs)}")
        self.screen = "home"
        return self.goto(pairs[idx][1])

    def ev_args_raw_menu(self, s):
        if s.endswith(")"):
            s = s[:-1]
        parts = re.findall(r'"([^"]*)"|,([A-Z0-9θ]{1,2})(?=,|$)', s)
        title = parts[0][0]
        rest = parts[1:]
        pairs = []
        for i in range(0, len(rest), 2):
            pairs.append((rest[i][0], rest[i + 1][1]))
        return [title] + pairs

    # ---- drawing
    def draw_axes(self):
        if not self.axes:
            return
        d = ImageDraw.Draw(self.graph)
        x0, y0 = self.to_px(0, 0)
        if 0 <= y0 <= 164:
            d.line([(0, round(y0)), (264, round(y0))], fill=(0, 0, 0))
        if 0 <= x0 <= 264:
            d.line([(round(x0), 0), (round(x0), 164)], fill=(0, 0, 0))

    def draw_circle(self, x, y, r, col):
        px, py = self.to_px(x, y)
        w = self.window
        rx = r / ((w["Xmax"] - w["Xmin"]) / 264)
        ry = r / ((w["Ymax"] - w["Ymin"]) / 164)
        ImageDraw.Draw(self.graph).ellipse([px - rx, py - ry, px + rx, py + ry], outline=COLORS[col])

    def draw_line(self, x1, y1, x2, y2, col):
        a, b = self.to_px(x1, y1), self.to_px(x2, y2)
        ImageDraw.Draw(self.graph).line([a, b], fill=COLORS[col])

    def draw_point(self, x, y, mark, col):
        px, py = self.to_px(x, y)
        d = ImageDraw.Draw(self.graph)
        c = COLORS[col]
        if mark == 2:
            d.rectangle([px - 1, py - 1, px + 1, py + 1], outline=c)
        elif mark == 3:
            d.line([(px - 1, py), (px + 1, py)], fill=c); d.line([(px, py - 1), (px, py + 1)], fill=c)
        else:
            d.point((px, py), fill=c)

    def draw_text(self, r, c, s):
        font = ImageFont.truetype(SANS, 11)
        d = ImageDraw.Draw(self.graph)
        w = d.textlength(s, font=font)
        if c + w > 262:
            self.warnings.append(f"line {self.line_no+1}: Text runs past right edge: {s!r} at col {c}")
        d.rectangle([c, r, c + w, r + 12], fill="white")
        d.text((c, r), s, fill=COLORS.get(self.text_color, (0, 0, 0)), font=font)


# ---------------------------------------------------------------- rendering
SCALE = 2


def status_bar(img, draw):
    draw.rectangle([0, 0, 320 * SCALE, 30 * SCALE], fill=(60, 60, 60))
    f = ImageFont.truetype(SANS, 10 * SCALE)
    draw.text((6 * SCALE, 8 * SCALE), "NORMAL FLOAT AUTO REAL DEGREE MP", fill="white", font=f)


def render_home(grid):
    img = Image.new("RGB", (320 * SCALE, 240 * SCALE), "white")
    d = ImageDraw.Draw(img)
    status_bar(img, d)
    f = ImageFont.truetype(MONO, 15 * SCALE)
    cw, ch = 12 * SCALE, 21 * SCALE
    for r, row in enumerate(grid):
        for c, char in enumerate(row):
            if char != " ":
                d.text((4 * SCALE + c * cw, 30 * SCALE + r * ch), char, fill="black", font=f)
    return img


def render_graph(g):
    img = Image.new("RGB", (320 * SCALE, 240 * SCALE), (235, 235, 235))
    d = ImageDraw.Draw(img)
    status_bar(img, d)
    big = g.resize((265 * SCALE, 165 * SCALE), Image.NEAREST)
    img.paste(big, (27 * SCALE, 47 * SCALE))
    return img


def render_menu(title, items):
    grid = [[" "] * 26 for _ in range(10)]
    img = Image.new("RGB", (320 * SCALE, 240 * SCALE), "white")
    d = ImageDraw.Draw(img)
    status_bar(img, d)
    f = ImageFont.truetype(MONO, 15 * SCALE)
    cw, ch = 12 * SCALE, 21 * SCALE
    d.rectangle([0, 30 * SCALE, 320 * SCALE, 30 * SCALE + ch], fill=(30, 30, 30))
    d.text((4 * SCALE, 30 * SCALE), title, fill="white", font=f)
    for i, t in enumerate(items):
        t = f"{i + 1}:{t}"
        y = 30 * SCALE + (i + 1) * ch
        if i == 0:
            d.rectangle([0, y, 320 * SCALE, y + ch], fill=(0, 0, 120))
            d.text((4 * SCALE, y), t, fill="white", font=f)
        else:
            d.text((4 * SCALE, y), t, fill="black", font=f)
    return img


PROGRAM_PATH = ROOT / "MOHR.8xp"


def load_program(path=None):
    prog = TIProgram.open(str(path or PROGRAM_PATH))
    text = prog.string().replace("\\'", "'")
    return [l.rstrip(" ") for l in text.split("\n")]


def run_script(script, label="run", path=None):
    calc = Calc(load_program(path), script)
    try:
        calc.run()
    except NeedInput:
        pass
    return calc
