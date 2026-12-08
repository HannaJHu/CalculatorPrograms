# Build log of MOHR (December 2026)

The full history of how the first program was made, so the next one can follow it.

## Round 1: first version
1. **Request:** a comprehensive TI-84 Plus CE guide to Mohr's circle (stress, strain, biological tissue). She wanted:
   - symbols, visuals, steps, definitions and a matrix view
   - subagents for research, plus a final UI reviewer and a "calculator user" tester
   - a visual preview
   - questions before starting
2. **Questions asked:** sign convention, topics, transfer method, class files. **Her answers:** flip one sign; all four topics (stress, strain, tissue, turn by θ); TI Connect CE; she would attach files.
3. **Read her files:** lecture notes for Classes 17, 18 and 19 (PDFs) and two screenshots. Pulled out:
   - the 6 Mohr steps and the "minus, not plus" correction
   - the class quiz (90, −60, 20 kPa → σ₁ 93, σ₂ −63, τmax 78, θp 7.5°)
   - bone bending (M = FL/4, I = πr⁴/4, σ = −My/I, bone fails at 60 MPa tension and −120 MPa compression)
   - strain, Young's modulus and the chicken-skin quiz
   - the biaxial plate (5 and 8.75 MPa)
   - slips in her notes: 8.5 for 8.75, and diameter 35 used as r
4. **Research subagent** verified the CE facts with tibasicdev and the TI guidebook. It caught that `→` ends strings.
5. **Tools:** `pip install tivars`. `build.py` was written with string stand-ins for π, √ and ⁻¹. A TI-BASIC simulator was written that renders home and graph screens as PNG.
6. **Source written:** splash, menu, 6-step stress walkthrough, strain, turn by θ, tissue tests, bone bending, definitions, formulas, help, and a drawn circle.
7. **The simulator found:**
   - Input covering the header
   - the matrix overlapping text
   - lines wrapping past column 26
   - the window logic backwards (found by looking at a screenshot montage)
8. **Subagents:** a UI and teacher reviewer (15 items, including "Menu adds 1: itself") and a calculator-user tester (sign bugs with negative sizes, divide by zero, x outside the bone). All fixed.
9. **Mid-build request:** the **Exam Solver** (givens forms with arrows, SOLVE, every answer). Built as a getKey form engine with a custom list `ʟMOHR`.
10. **Caught by dumping tokens:** `Pause`, `FnOff`, `PlotsOff` and `AxesOn` were stored as letters. The build now refuses lowercase letters outside strings.
11. **Delivered** the .8xp and a preview artifact (gallery of real screens), and pushed to git.

## Round 2: her questions
- **Which download:** TI Connect CE for Windows (EXE).
- **ticalc.link:** fine in Chrome, beta for the CE.
- **AI on the calculator:** no. There's no internet and too little memory, and add-ons would count as cheating on exams.

## Round 3: calculator steps in her study guide
1. Read her whole study-guide artifact (3,054 lines).
2. **Found:** Back confusion, because the tabs had no history.
3. **New solver types from her past exams:** hollow and rectangular bending with post span and breaking force, true vs engineering, E from 2 points with the toe region, tendon/muscle check, Laplace.
4. Made simulator screenshots for each problem with the exact exam numbers and checked every answer against the guide.
5. Added 18 "Use your calculator" dropdowns, a problem-finder table, a Back button, back-to-top, and lightbox history.
6. **Reviewer subagents:**
   - The guide reviewer found no wrong answers, but missing "how to get back" steps and a pill-navigation bug.
   - The program auditor found strain rounding to 0, and said to set Func/DEC modes.

## Round 4: real-hardware bugs (the hard part)
1. **Her photo:** ERR:DOMAIN when drawing. Cause: `Text(` at row 152. Moved text up, set Real mode.
2. **"Still doesn't draw":**
   - Rewrote the drawing in the splash screen's proven style.
   - Added the MOHRDBG numbered debug program. She reported "last number 28".
   - That pointed to `int(max({32,min({118,…`, which was replaced with If clamps.
3. **True vs Engineering errored with ERR:INVALID DIM.** Her Goto photo showed PROGRAM LINE 157, `sub(Str3,…)`. Replaced it with direct `Output(` labels.
4. **v5:** she confirmed the circle and the forms both work on her calculator.

## Round 5: this skill
- Turned everything into this skill:
  - generic build, lint, simulator, test runner, solver generator and debug maker
  - tests that plant every real bug and require the checks to catch it
  - the rules, lessons and patterns, and the review prompts
- Reviewed by subagents.

## Preview gallery approach (for the delivery step)
- Run cases through the simulator and keep each screen's PNG.
- Build one HTML page: a hero drawing in a dark calculator bezel, install steps beside it, then one sideways-scrolling strip of screens per topic, and a "what would you like changed" box.
- Publish it as an artifact. Titles have no colons.
