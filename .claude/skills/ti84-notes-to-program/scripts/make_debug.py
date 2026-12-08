"""Make a numbered debug program from one section of a TI-BASIC source.

When the real calculator errors with only "1:Quit" (no Goto), the student runs
this debug program. It shows "Disp n" before every line, so after the error she
picks Quit and the LAST number on the home screen is the failing line.

Usage:
  python3 make_debug.py SRC.txt --start "Lbl G1" --end "DispGraph" \
      --setup "80→A;20→B;15→C" --out SRCDBG.txt
The section runs from the line after --start up to (not including) the first
line that starts with --end. --setup lines (separated by ;) run first.
No "Disp" is put right after an If line or a Then (that would change the logic).
Then build it: python3 build.py SRCDBG.txt --name NAMEDBG
"""
import argparse

MODES = ["ClrHome", "Degree", "Normal", "Real", "Func", "DEC", "Float", "Full", "StoreGDB 8"]


def make_debug(src_lines, start, end, setup):
    i = src_lines.index(start) + 1
    j = next(k for k in range(i, len(src_lines)) if src_lines[k].startswith(end))
    out = MODES + setup + ['Disp "DEBUG TEST"', 'Disp "If an error shows, pick"',
                           'Disp "Quit and read the LAST"', 'Disp "number on the screen."', "Pause "]
    n, prev = 0, False
    for line in src_lines[i:j]:
        if line.startswith("Goto ") or line.startswith("Lbl ") or line.startswith("Menu("):
            continue  # a debug run goes straight through, no jumps
        if not prev:
            n += 1
            out.append(f"Disp {n}")
        out.append(line)
        prev = line.startswith("If ") or line == "Then"
    out += ["Disp 999", "DispGraph", "Pause ", "RecallGDB 8", "ClrHome", 'Disp "ALL STEPS OK"']
    return out, n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--setup", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    lines = open(a.src, encoding="utf-8").read().rstrip("\n").split("\n")
    setup = [s for s in a.setup.split(";") if s]
    out, n = make_debug(lines, a.start, a.end, setup)
    open(a.out, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"wrote {a.out} with {n} numbered steps")


if __name__ == "__main__":
    main()
