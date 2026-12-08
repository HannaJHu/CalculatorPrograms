---
name: ti84-notes-to-program
description: Turn class notes (lecture PDFs, slides, note screenshots, past exams) into a comprehensive, tested TI-84 Plus CE TI-BASIC graphing calculator program (.8xp) with step-by-step teaching screens, an exam solver that takes the givens and shows every answer, definitions, a formula sheet and drawings. Includes build, lint, simulator, test and debug tools, the review checks, and every real-calculator lesson learned. Use when Hanna (or anyone) asks to make, fix or extend a calculator program for a class, turn notes into a TI-84 program, or fix a calculator error such as ERR:DOMAIN, ERR:SYNTAX or ERR:INVALID DIM.
---

# Notes to TI-84 Plus CE program

This skill turns class notes into a calculator program that a student can trust on an exam. It was built from MOHR, a Mohr's circle and tissue mechanics program for BME 110A, which went through 5 versions before it worked on the real calculator. Everything learned is in the reference files.

## Read first
- `reference/lessons-learned.md`: what Hanna corrected, every bug, and the rule that now prevents it. **Read it before anything else.**
- `reference/ti84ce-rules.md`: what is proven to work, and what broke, on the real TI-84 Plus CE.
- `reference/program-patterns.md`: copyable code blocks for every screen type.
- `reference/checks.md`: the review checks and their subagent prompts.
- `reference/build-log.md`: the full history of how MOHR was made.
- `examples/mohr/`: the working program (v5), its 46 test cases, and the study-guide tools.

## Where to run
- **Run every command from this skill's folder**, and keep each new program in its own work folder, for example `work/NAME/`. Needs Python 3.11+ and `pip install tivars pillow pytest`, which needs network access.
- **In Claude Code:** use AskUserQuestion for questions, SendUserFile to send the .8xp, the Artifact tool for previews and background subagents for the checks, **if available**. Commit and push when done.
- **In claude.ai:**
  - ask questions in plain text
  - save the .8xp to `/mnt/user-data/outputs/`
  - run the review checks one after another yourself if there are no subagents

## How Hanna wants to work
- **Ask first.** Read every file she shared, then ask 2–4 short multiple-choice questions (AskUserQuestion) before building. Never ask for something her files already answer.
- **Plain, simple language** with short sentences. Define every term, starting from the core idea. Use symbols (σ, τ, ε, θ, subscripts).
- **No colons in titles or headings** you write (artifact titles, page headings, section names). Calculator screens may use "STEP 1 OF 6: POINT X".
- **Very comprehensive, no mistakes.** Every topic, every past-exam problem type, every definition. Match her class notation, step order and examples exactly.
- **Show, don't tell.** Send a visual preview of real screens (simulator screenshots) for her to review before she loads the program.
- **Subagents.** She asks for research, teacher, engineer/tester and UI reviewers, and a final "calculator user" check. Run them in parallel in the background.
- **Honest status.** Say "passed N simulator tests"; say "works on your calculator" only after she confirms on hardware.

## Workflow

### 0. Intake
1. Read all her files: PDFs, screenshots, past exams and answer keys. Use the Read tool, and the pages parameter for long PDFs.
2. Write down:
   - topics and formulas, in her notation
   - sign conventions
   - the order of steps she was taught
   - every worked example and quiz, with its numbers and answers (these become test cases). If a problem type has no class example, ask her for one, or use simple round numbers and say so.
   - every problem type on past exams (these become Exam Solver forms)
   - slips in her notes (for example 8.5 vs 8.75, "diameter 35" but r = 35 used). Tell her about these.
3. Ask your questions, for example:
   - sign convention, if her notes are unclear
   - which topics
   - how she transfers files (TI Connect CE + USB, or ticalc.link in Chrome)
   - whether she has more class files
   - whether the exam uses Press-to-Test, which turns off programs
   - which material strength values her professor uses

### 1. Research (subagent, background)
Use the research prompt in `reference/checks.md` for any command not already in `ti84ce-rules.md`. Anything unproven gets a debug-program test on her calculator before you rely on it.

### 2. Design the features (all required)
1. **Title screen** with a simple drawing and a **version label** (v1, v2…).
2. **Main menu** with up to 9 items, never starting with a number: Exam Solver first, then each topic's step-by-step walkthrough, Definitions, Formulas + Help, and Quit.
3. **Step-by-step walkthroughs** in her class order:
   - one idea per screen: "STEP n OF m" title, formula, plugged-in numbers, plain meaning, "[ENTER] next ►"
   - a warning on any step her class got wrong
   - an answer summary, a matrix view where relevant, a drawing where relevant, Steps again, New numbers and Main menu
4. **Exam Solver:** one givens form per past-exam problem type, generated with `scripts/make_solver.py`.
   - **On the form:** ↑ ↓ move, ENTER types a value, CLEAR goes back, and SOLVE shows every answer with its formula and units.
   - **Defaults and memory:** the first time, each form is filled with the class example. After that it remembers the last values she typed.
   - **Units:** each row label states its units.
5. **Drawings**, such as Mohr's circle:
   - labelled points, the center, the radius line, the principal values and the key answers
   - drawn only with the proven patterns
6. **Definitions:** about 7 pages, every term defined plainly.
7. **Formula sheet:** about 3 pages, in her notation, plus a **help page**.
8. **Guards** on every division, ln, √, size (abs) and range. Strength values from different sources are inputs, not constants.
9. **Back paths everywhere:** a last item MAIN MENU or BACK on every menu, CLEAR on forms, and "[on], then 1:Quit, never Goto" on the help page.

### 3. Write the source
- Write the source in `work/NAME/NAME.txt`, one statement per line, using `reference/program-patterns.md`.
- **Show the rounding:** when the class key rounds an answer (166 vs 166.25), the screen shows the full value, and the study guide says the key rounds it.
- **Code vs strings:**
  - in code, write `pi` and `sqrt(`
  - in strings, `π` and `√` are fine
  - negative numbers use `⁻`
- **Precision variable:** use `L` for every on-screen number, and use more digits for strain-sized values.

### 4. Test cases (`cases_NAME.py`)
Write cases for:
- every menu path, including BACK, CLEAR and loops
- every class example, with **expected values from an independent Python formula or the answer key, never from the program**
- edge cases: 0, negative, huge, tiny, r = 0, equal values, guards
- **screen checks:** key numbers must appear on screen in readable form, and "ERR" must not

The format is in `scripts/run_cases.py`. `examples/mohr/cases_mohr.py` is a full example.

### 5. Build and check (every change)
```bash
python3 scripts/lint.py work/NAME/NAME.txt
python3 scripts/build.py work/NAME/NAME.txt --name NAME          # writes work/NAME/NAME.8xp
python3 scripts/run_cases.py work/NAME/NAME.8xp work/NAME/cases_NAME.py --shots work/NAME/shots
python3 -m pytest -q tests/
```
- `pip install tivars pillow pytest` if needed. Playwright and Chromium are for study-guide checks.
- **Requirements:** 0 lint errors, all cases passing, and all skill tests passing.
- **Look at the screenshots:** every graph and form, plus the edge cases.

### 6. Review checks (subagents, background, in parallel)
Run the teacher check, the engineer/tester check, the real-calculator auditor and the UI review from `reference/checks.md`. Fix everything they find. If a review finds a new kind of bug:
- add it to `lint.py` and the simulator
- add it to `ti84ce-rules.md`
- add a planted-bug test to `tests/test_skill.py`

### 7. Deliver
1. Send the `.8xp` with SendUserFile, with this line: "In TI Connect CE, drag it onto the calculator (Replace if asked). Run it with prgm, NAME, enter enter. The title screen should say vN."
2. Publish a preview artifact of the real screens: one strip per topic and a hero drawing. Adapt `examples/mohr/gallery.py` and `gallery_template.html` (set your key scripts per section).
3. Give the install steps for TI Connect CE. On Windows that is the "TI Connect™ CE Software for Windows® (EXE)" download. ticalc.link works in Chrome/Edge (beta for the CE).
4. Commit and push.

### 8. Real-hardware loop (always)
Ask her to try the riskiest parts first: drawing and every solver form.
- **On an error,** use the loop in `reference/lessons-learned.md`:
  1. Get a photo of the error.
  2. Get a **2:Goto** photo showing PROGRAM LINE n.
  3. Or, when there's no Goto, build a **numbered debug program** with `scripts/make_debug.py`. Make sure the `--end` text is unique.
  4. Replace the bad construct with a proven one.
  5. Raise the version label.
  6. Add the construct to the lint, the simulator and the rules.
- **Tell her what still works** while a feature is broken. For example, the Answer Summary needs no drawing.

### 9. Optional: calculator steps inside a study guide
If she has a study-guide artifact:
1. Read the whole page first.
2. For each solvable problem, add a collapsible "Use your calculator to solve this (MOHR)" section with:
   - the exact keys and menu path
   - the givens in form-row order
   - the expected answers
   - "how to change one value and run again"
   - simulator screenshots of the filled form and the results
3. Add a "Which Problems Use Your Calculator" table at the top, and a working Back button (hash routing).
4. Republish to the same URL.

`examples/mohr/guide_shots.py` and `guide_insert.py` are the working versions. Check the page in Playwright and with the study-guide reviewer.

## Tools
| Script | What it does |
|---|---|
| `scripts/build.py SRC --name NAME` | Source to .8xp with tivars. It refuses `→` in strings and commands stored as letters (missing trailing space), and swaps π, √ and ⁻¹ inside strings. |
| `scripts/lint.py SRC` | Static checks for every known failure: banned constructs, Text rows, Output width, Menu limits, labels, Goto in blocks, unary minus, modes. |
| `scripts/sim.py` | TI-BASIC simulator for this subset. It draws home and graph screens to PNG (at every Pause, key press, menu, Input and the end), and fails on everything that failed on the real calculator, including window min ≥ max. It is not a perfect emulator: overlaps of text and drawings, mode effects and memory are not modelled, so look at the screenshots and confirm on hardware. |
| `scripts/run_cases.py PROG CASES` | Runs key-press cases and checks variables, screen text, errors and warnings. |
| `scripts/make_solver.py` | Generates the Exam Solver section from a short spec. |
| `scripts/make_debug.py` | Generates a numbered debug program for real-hardware errors. |
| `examples/mohr/gallery.py` | Preview page of real screens (one strip per topic) to publish as an artifact. |
| `examples/mohr/guide_shots.py`, `guide_insert.py` | Screenshots for each study-guide problem, and "Use your calculator" dropdowns inside a study-guide page. |
| `tests/test_skill.py` | Proves the checks work by planting each real bug and the math slips, and requiring that something catches them. |

## Definition of done
- 0 lint errors, all cases pass, all skill tests pass, and the screenshots were looked at.
- All subagent reviews are done and fixed.
- Every class example gives the class answer, and the slips in her notes were pointed out.
- The .8xp was sent with a version label, plus a preview and install steps.
- She confirmed on her calculator, or you said clearly that it has not been tested on hardware yet.
