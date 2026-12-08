# Lessons learned from building MOHR

MOHR was built from Hanna's BME 110A lecture notes (Classes 17–19, the Mohr's circle steps screenshot and the Midterm 2 study guide), then fixed over several rounds. Each item below says what happened, then the rule the skill now follows.

## What Hanna had to correct, or asked for along the way
1. **"Ask me any questions before you get started."**
   - She wanted questions first, and expected me to read her files before asking.
   - **Rule:** read every file she shared first. Then ask 2–4 short multiple-choice questions:
     - the sign convention, if her notes are unclear
     - which topics to cover
     - how she transfers files to the calculator
     - whether she has more class files
2. **She sent the class PDFs after the first questions.**
   - Her notes set the conventions: plot (σ₁₁, σ₁₂) and (σ₂₂, −σ₂₁), use the class quiz numbers, and the note that the radius uses a minus, not a plus.
   - **Rule:** the program follows her class notation and order of steps exactly, and checks its answers against her class examples.
3. **"Ensure I can input the givens … scroll to a button … tell me all the correct values."**
   - This became the **Exam Solver**:
     - a givens form per problem type, with ↑ ↓ to move, ENTER to type a value and SOLVE to get every answer
     - the first time, each form is filled with the class example
     - it remembers the values she typed last
   - **Rule:** every program built from notes gets an Exam Solver, with one form per problem type found on her past exams.
4. **"How do I go back?"**
   - **Rule:** every menu ends with BACK or MAIN MENU, and CLEAR leaves a form. The help page says "[on], then 1:Quit, never Goto". Study guides get a working Back button.
5. **"Add the calculator steps to each problem in my study guide, with screenshots, in a section I can open and close."**
   - **Rule:** on request, add an "Use your calculator to solve this" dropdown to each solvable problem. It shows the exact keys, the givens in row order, the expected answers and simulator screenshots, plus a table at the top showing which problems use the calculator.
6. **"There are a lot of bugs … check all the bugs."**
   - The simulator passed code that failed on her calculator.
   - **Rule:** never say "it works" from the simulator alone. Say "it passed N simulator tests, please confirm on your calculator". Then use the real-hardware loop below.
7. **Her standing preferences** (from her memory):
   - plain, simple language with short sentences
   - every term defined, starting from the core one
   - symbols, visuals and screenshots
   - no colons in titles or headings
   - check her files before asking
   - "very comprehensive, no mistakes"

## Bugs found, and the rule that now prevents each one

| # | Bug | Found by | Rule now |
|---|---|---|---|
| 1 | `→` inside 4 strings would end the string | research subagent | build.py refuses it, and so does lint |
| 2 | `±`, `≈` and `·` are not tokens | build failure | use "+/-", "about" or "×" |
| 3 | `Input` after `Output(1,…)` covers the header | simulator cursor model | use Disp headers before Input |
| 4 | Matrix `Disp` drawn over `Output` rows | simulator | Disp header, then Disp the matrix |
| 5 | Text and numbers running past column 26 | simulator warnings | lint plus the "Output wraps" warning |
| 6 | Graph window logic backwards: a circle far from 0 became a dot | screenshot montage review | look at every graph screenshot, including edge cases |
| 7 | Menu items "1 STRESS…" show as "1:1 STRESS" | UI reviewer subagent | lint error |
| 8 | Negative sizes flip the tension sign; zero sizes divide by 0 | tester subagent | use abs() for sizes and guard every division |
| 9 | Bone x outside 0..L accepted | tester subagent | range-check inputs |
| 10 | `Pause`, `FnOff`, `PlotsOff` and `AxesOn` stored as letters | token dump | build.py refuses lowercase letters outside strings |
| 11 | **ERR:DOMAIN at Text row 152** (real calculator) | Hanna's photo | Text rows ≤ 148, content ≤ 138 |
| 12 | Calculator in a+bi or FRAC mode | Hanna's photo of her status bar | set every mode at the start |
| 13 | Strain answers rounded to 0 on screen | auditor subagent | precision variable L, plus tests check screen text |
| 14 | **ERR:DOMAIN at `int(max({…min({…`** (real calculator) | MOHRDBG step number from Hanna | no list-style max/min, clamp with If checks |
| 15 | **ERR:INVALID DIM at `sub(`** (real calculator) | Hanna's Goto photo, "PROGRAM LINE 157" | no `sub(` |
| 16 | Study guide: lesson pills broke the Back button | guide reviewer subagent | pushState on pill clicks |
| 17 | Study guide steps said "change a value" without saying how to get back | guide reviewer subagent | every "run it again" step says the exact path back |
| 18 | Window set Xmin first while the old Xmax was smaller (Xmin ≥ Xmax for a moment) | auditor subagent | widen to ±1ᴇ50 first; the simulator now fails on min ≥ max |
| 19 | The 2θp value at column 175 sat in the failing step | MOHRDBG step 28 | moved to column 150; constant text ≤ 230, labels ≤ 210 |
| 20 | Three fixes had no test, so they could be undone silently | skill audit | planted-bug tests for Real mode, window widening and whole-number label positions |

## The real-hardware debugging loop (fastest method)
1. Ask for a photo of the error screen. It shows the error type.
2. If it offers **2:Goto**, ask her to pick it and photograph the editor. The top says **PROGRAM LINE n** and the cursor sits on the bad command. Then she presses **[2nd] [mode]** without typing anything.
3. If the error shows only **1:Quit** (for example during drawing), build a **debug program** (like MOHRDBG):
   - It sets up the same values.
   - It puts `Disp n` before every line, except right after `If` or `Then`.
   - It ends with "ALL STEPS OK".
   - After the error she picks Quit and reads the last number. That number is the failing line.
4. Put a **version label** on the splash screen (v3, v4…) so you know which file she actually loaded. One photo showed she was running an old debug file.
5. Fix by replacing the construct with one already proven on her calculator, never by guessing a new trick. Then add the construct to the lint, the simulator and the rules table.

## Process that worked
- **Build in this order:**
  1. Research the hardware.
  2. Write the source.
  3. build.py, so a bad token stops the build.
  4. The simulator, with every menu path and edge case.
  5. Look at the screenshots.
  6. Subagent reviews.
  7. Fix.
  8. Publish a preview.
- **Send the .8xp after every fix,** with one line on how to replace it in TI Connect CE.
- **Mention Press-to-Test:** an exam may use it, and it turns off all programs. The answers screens don't need the circle drawing, so tell her which features still work when one is broken.
