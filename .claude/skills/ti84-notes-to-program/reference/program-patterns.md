# Program patterns

Copy these blocks. All of them run on the real TI-84 Plus CE (MOHR v5). The full working example is examples/mohr/MOHR.txt, and its labels are given in brackets.

## 1. Header (first lines of every program)
```
ClrHome
Degree
Normal
Real
Func
DEC
Float
Full
StoreGDB 9
```
Then the splash screen, drawn with constant positions only:
```
FnOff 
PlotsOff 
AxesOff
GridOff
LabelOff
CoordOff
⁻132/40→Xmin
132/40→Xmax
⁻82/40→Ymin
82/40→Ymax
ClrDraw
Circle(0,0,1.2,BLUE)
TextColor(NAVY)
Text(2,72,"TITLE OF PROGRAM")
TextColor(DARKGRAY)
Text(132,40,"short subtitle  v1")
Text(148,70,"press ENTER to start")
TextColor(BLACK)
Pause 
```
Put the **version label** (v1, v2…) on the splash screen, and raise it every time you send a new file.

Keep the splash drawing between pixel rows 30 and 125, so it never touches the text at rows 2, 17, 132 and 148. Lint and the simulator cannot see overlaps, so look at the splash screenshot.

## 2. Main menu (in MOHR, Lbl 0)
```
Lbl 0
0→Z
0→J
Menu("TITLE ≤26","EXAM SOLVER",JM,"TOPIC STEPS",1,"DEFINITIONS",6,"FORMULAS + HELP",7,"QUIT",Q)
```
- Put **Exam Solver first**, then the step-by-step topics, definitions, the formula sheet with help, and Quit.
- Keep it to **9 items at most**, and never start an item with a number.

## 3. One teaching screen (step N of M)
```
ClrHome
Output(1,1,"STEP 3 OF 6: CENTER")
Output(2,1,"σc = (1/2)(σ₁₁ + σ₂₂)")
Output(3,3,"σc =")
Output(3,9,round(D,L))
Output(5,1,"Center = AVERAGE of the")
Output(6,1,"two normal values.")
Output(10,1,"         [ENTER] next ►")
Pause 
```
Every screen follows the same shape:
- **Row 1:** the step title.
- **Row 2:** the formula.
- **Rows 3–4:** the numbers plugged in. Each number gets its own `Output(`, rounded with the precision variable L.
- **Rows 5–9:** what it means, in plain words.
- **Row 10:** the footer.

The step order follows her notes exactly.

## 4. Input screen
```
ClrHome
Disp "ENTER YOUR STRESSES"
Disp "Same unit for all three"
Disp ""
Input "σ₁₁ = ",A
```
Always write header lines with **Disp, not Output**, before `Input`.

## 5. Exam Solver forms
Generate this section with `scripts/make_solver.py` (see its docstring). For each problem type on her past exams, give:
- a menu name
- the row labels with units (≤ 14 characters)
- the class example as defaults
- the label of your solve block

**Solve block pattern (Lbl K7):**
```
Lbl K7
ʟLIST(57)→N
ʟLIST(58)→P
...
If P≤0 or A=0
Goto KZ
(Q-P)/P→E
ClrHome
Output(1,1,"RESULT TITLE")
Output(2,1,"ε eng=ΔL/L₀ =")
Output(2,15,round(E,5))
...
Output(10,1,"         [ENTER] menu ►")
Pause 
Goto JM
```
Every solve block must:
- show the givens it used, each with its units (p = 13.3 kPa, r = 12 mm)
- guard every division
- show the **formula next to each answer**
- note the units
- go back to the solver menu at the end

## 6. Results menu after a walkthrough (Lbl R0)
```
Menu("WHAT NEXT?","DRAW THE CIRCLE",G1,"ANSWER SUMMARY",R1,"MATRIX VIEW",M1,"STEPS AGAIN",S1,"NEW NUMBERS",RN,"MAIN MENU",0)
```

## 7. Drawing a graph (Lbl G1)
- **Pick the scale** S (units per pixel) from the data with If checks, never list max/min:
  ```
  (Y-X)/190→S
  If 2R/90>S
  2R/90→S
  If S=0
  abs(D)/50+.05→S
  ```
- **Widen the window first, then set it:**
  ```
  ⁻1ᴇ50→Xmin
  1ᴇ50→Xmax
  ⁻1ᴇ50→Ymin
  1ᴇ50→Ymax
  M-132S→Xmin
  M+132S→Xmax
  ⁻82S→Ymin
  82S→Ymax
  ```
- **Draw the axes yourself** with `AxesOff` and `Line(`, the same way as the splash screen.
- **Text:** one value per `Text(` call. Content rows run 2 to 134. Keep columns ≤ 210 for labels.
- **Computed label positions:**
  ```
  (80S-C)/S-12→I
  If I<32
  32→I
  If I>118
  118→I
  iPart(I)→I
  ```

## 8. Matrix view (Lbl M1)
```
{2,2}→dim([J])
A→[J](1,1)
...
ClrHome
Disp "MATRIX VIEW"
Disp "Your matrix:"
Disp round([J],L)
Output(7,1,"Diagonal = normal values")
```

## 9. Guards every program needs
- **Sizes:** use `abs(` on widths, thicknesses and radii, and guard against 0 with `Goto` to a "CHECK YOUR NUMBERS" screen.
- **Ranges:** check positions like x in 0..L before using them.
- **ln( and √(:** check the argument first.
- **Strength values that differ by source** (for example bone 60/120 vs 140/200 MPa) are inputs, not constants.

## 10. Definitions, formula sheet and help pages
- **Definitions:** 7 or so pages. Every term is defined in plain words, starting from the core idea.
- **Formulas:** 3 or so pages, using her notation.
- **Help page:**
  - how to use the Exam Solver
  - negative numbers use the (−) key
  - "Error? Pick Quit, not Goto"
  - which modes the program changes

## 11. Quit
```
Lbl Q
DelVar ʟLISD
RecallGDB 9
ClrHome
Output(1,1,"Good luck on your exam!")
Output(5,1,"")
```
The empty `Output(` at the end hides "Done". The defaults list that make_solver uses is named from the first 4 letters of your list name plus D (list `ʟMOHR` gives `ʟMOHD`). Delete only that one on Quit, and keep `ʟMOHR` so her last givens are remembered.
