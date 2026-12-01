# MOHR, a Mohr's circle guide for the TI-84 Plus CE

`MOHR.8xp` is a TI-BASIC program for BME tissue mechanics.

## What it does
- **Exam Solver**: fill in the givens (stress element, forces on a plate, strain element, turn by θ, tissue pull test, bone bending), then SOLVE for every answer.
- **Stress and strain steps**: the 6 class steps one screen at a time, with a drawn circle, matrix view and Q σ Qᵀ check.
- **Tissue tests**: σ = F/A, ε = ΔL/L₀, Young's modulus E.
- **Bone bending**: M = FL/4, I = πr⁴/4, σ = −My/I, and whether the bone breaks.
- **Definitions and formula sheet**.

## Install
1. Install TI Connect CE (education.ti.com/ticonnectce).
2. Connect the calculator by USB and drag `MOHR.8xp` onto it.
3. On the calculator: `prgm`, pick `MOHR`, `enter`, `enter`.

The program sets Degree, Normal, Float and Full modes. It uses the variables A to Z, θ, Str1 to Str4, [H] [I] [J], ʟMOHR (it keeps your last givens) and GDB9. Choosing QUIT puts your graph settings back.

## Rebuild and test
```bash
pip install tivars pillow
python3 tools/build.py      # src/MOHR.txt -> MOHR.8xp
python3 tools/test_all.py   # runs 37 key-press paths in the simulator
python3 tools/gallery.py    # preview/index.html with every screen
```
