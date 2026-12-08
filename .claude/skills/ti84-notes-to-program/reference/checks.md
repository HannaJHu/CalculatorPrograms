# Checks

Run every check below, in order. Spawn the subagent checks in parallel, in the background, and fix what they report before sending files. Each subagent reports only and does not edit files. Give every subagent the paths of the source, the scripts and the notes.

## 1. Automatic checks (run yourself, every build)
```bash
python3 scripts/lint.py SRC.txt                                  # 0 errors required
python3 scripts/build.py SRC.txt --name NAME                     # refuses bad tokens
python3 scripts/run_cases.py NAME.8xp cases_NAME.py --shots OUT  # all cases pass
python3 -m pytest -q tests/                                      # the skill's own tests (run from the skill folder)
```
Then **look at the screenshots yourself**: every graph, every form and every results screen, at least one per menu path, plus edge cases (r = 0, all zeros, values far from 0, huge values, tiny strain values). One window bug was only found by looking.

## 2. Research check (before writing code, once per new feature type)
Prompt: "Verify these TI-84 Plus CE TI-BASIC facts with sources (tibasicdev.wikidot.com, TI guidebook, cemetech). Give each one a source URL, or mark it unverified: [list the commands and limits you plan to use]. Report under 900 words." Compare the answers with reference/ti84ce-rules.md. Anything not proven on hardware gets a debug-program test.

## 3. Teacher check (correct engineering and match to class)
Prompt: "You are a strict engineering teacher for [course]. Check every formula, definition, sign convention, unit and step in SRC against these class notes: [paths]. Also check them against these class examples and answer keys: [list with numbers]. Regenerate the screenshots with `run_cases.py … --shots DIR` and look at them. Report a prioritized list: line, problem and the exact fix (≤ 26 columns). Also report anything confusing for a student who wants plain, simple language. Do not edit. Under 800 words."

Things it must check:
- the formulas and the order of steps match her notes
- the sign conventions (tension +, Y = (σ₂₂, −σ₂₁))
- the units (N with mm gives MPa, mN with mm² gives kPa)
- radius vs diameter
- post span vs total length
- that 2θ on the circle is θ in real life, and the tan⁻¹ quadrant (h < 0 adds 180°)
- the definitions are plain and precise

## 4. Engineer check (calculator-user tester and bug hunter)
Prompt: "Act as a student using this TI-84 Plus CE program and try to break it. Use the simulator (scripts/sim.py, run_script(keys, path=…)) with adversarial inputs:
- 0, negatives, 1ᴇ⁻9 and 1ᴇ50
- every menu path, including BACK and MAIN MENU
- 20× loops (New numbers, Try again)
- negative sizes, x outside 0..L
Check by reading the source:
- Goto or Menu inside blocks
- Output past column 26, Text( rows above 148, computed Text positions not clamped
- divide-by-zero, and ln/√ domain
- strings with → or "
- Input or Disp overwriting Output
- the modes it sets and restores
Compare every number with your own Python math. Report a prioritized list (crash / wrong answer / confusing / cosmetic), each with line, how to reproduce and the fix, plus a safety verdict. Do not edit. Under 800 words."

## 5. Real-calculator auditor (hardware differences)
Prompt: "Audit SRC for anything that would error on a REAL TI-84 Plus CE even though the simulator passes. Start from reference/ti84ce-rules.md (the proven-broken constructs). Check:
- every Text( position, including its text height and width
- Line, Pt-On and Circle argument forms
- window store order (no Xmin ≥ Xmax at any moment)
- the Menu limits
- every list index and dim
- the numbers shown on screen (precision, wrapping)
Report line, why it fails on hardware (with a source) and the fix. Under 600 words."

## 6. UI reviewer (looks and organization)
Folded into the teacher check, or run separately:
- every screen fits 10×26
- one idea per screen, with a "STEP n OF m" title and an "[ENTER] next ►" footer
- symbols are consistent (σ₁₁ = σxx is bridged)
- results line up in columns
- the student always knows how to go back

## 7. Study guide reviewer (when calculator sections are added to a guide)
Prompt: "For every 'Use your calculator' section in [page], check:
- the written steps match the real menu path and the order of the givens rows
- the givens match the problem text
- the answers match the screenshots and the page's own solutions (recompute them in Python)
- unit and radius/diameter confusions
- every 'change a value and run again' says the exact way back
- the problem-finder table is complete
- the Back button and lightbox script work
Report a prioritized list with exact replacement wording. Under 600 words."
Then test the page in Playwright (tabs, Back, browser back, lightbox, phone width) and look at a screenshot.

## 8. Real-hardware confirmation (the only check that proves it works)
Ask her to load the file and confirm the version label on the splash screen. Then ask her to try the riskiest features: drawing, and every solver form. On any error, use the debugging loop in lessons-learned.md (Goto photo, or the debug program's last number). Only after she confirms do you call a feature "working on your calculator".
