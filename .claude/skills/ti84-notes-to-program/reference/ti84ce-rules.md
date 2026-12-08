# TI-84 Plus CE rules

What is proven to work on the student's real TI-84 Plus CE, and what broke on it. The lint and the simulator enforce these rules.

## Screen sizes
- **Home screen:** 10 rows × 26 columns. `Output(row,col,…)` uses row 1–10 and column 1–26. Text that passes column 26 wraps onto the next row and writes over it.
- **Graph screen:** 265 × 165 pixels. `Text(row,col,…)` takes whole numbers only.
  - **Rows:** row 152 crashed with ERR:DOMAIN and row 148 worked. Rows 149–151 are untested. Use rows 2–134 for content and 148 at most.
  - **Columns:** constant text at column 230 or less, computed label positions at column 210 or less. Allow about 9 px per character, so the text must end before column 264. In v4 the 2θp value was moved from column 175 to 150 to be safe.
  - **Positions must be whole numbers.** Round them with `iPart(` after clamping.
- **Round circles:** ΔX must equal ΔY. Use `Xmin=M−132S`, `Xmax=M+132S`, `Ymin=−82S`, `Ymax=82S`, where S is the units per pixel.

## Proven safe on the real calculator (MOHR v5)
- `Output(`, `Disp`, `Input "text",V`, `Pause `, `ClrHome`.
- `Menu(` with up to 9 items, title of 26 characters or less, items of 24 characters or less.
- `Repeat`/`For(`/`If`-`Then`-`Else`-`End`, and `getKey` loops (25 up, 34 down, 105 enter, 45 clear).
- Custom lists `ʟMOHR`, `88→dim(ʟMOHR)`, list literals stored to a list (`{90,⁻60,20}→ʟMOHD`).
- Matrices: `{2,2}→dim([J])`, `[H]*[J]*[H]ᵀ`, `Disp round([J],4)`.
- Drawing:
  - `Circle(X,Y,r,COLOR)`
  - `Line(X1,Y1,X2,Y2,1,COLOR)`
  - `Pt-On(x,y,mark 1–3,COLOR)`
  - `TextColor(COLOR)`
  - `Text(row,col,"string")`
  - `Text(row,col,round(x,n))` with one value per call
- Functions: `R►Pθ(` (correct quadrant, follows Degree mode), `round(`, `abs(`, `iPart(`, `ln(`, `√(`, `cos(`, `sin(`.
- Characters inside strings: σ τ ε γ Δ θ μ, subscripts ₀–₉, ² ³ ᵀ ° ≤ ≥ ≠ × ↑ ↓ ► and lowercase letters.

## Broke on the real calculator (never use)

| Construct | Error | Where it happened | Use instead |
|---|---|---|---|
| `Text(152,…)` | ERR:DOMAIN | v1 circle drawing | rows ≤ 138 for content, ≤ 148 maximum |
| `int(max({32,min({118,x})}))` (list-style max/min) | ERR:DOMAIN | v3 circle labels | `x→I`, `If I<32`, `32→I`, `If I>118`, `118→I`, `iPart(I)→I` |
| `sub(Str3,14X-13,14)` | ERR:INVALID DIM | v4 True vs Engineering form | an `Output(` per label, or an If-chain that stores the label in `Str5` |
| `AxesOn` (no trailing space) and `Pause`, `FnOff`, `PlotsOff` without their space | stored as lowercase letters, so ERR:SYNTAX | caught by build check | write `AxesOn `, `Pause `, `FnOff `, `PlotsOff ` (the build refuses lowercase letters outside strings) |

## Never write these (TI-BASIC rules)
- **`→` inside a string** ends the string.
- **`"` inside a string** is not possible.
- **`±` and `≈`** are not tokens. Write "+/-", "or" or "about".
- **`·` and `÷`** do not tokenize. Use `×`, `/` or a space. The lint tries to tokenize every string, so it agrees with the build.
- **Window changes:** if Xmin ≥ Xmax at any moment, the result is ERR:WINDOW RANGE. Store `⁻1ᴇ50→Xmin`, `1ᴇ50→Xmax`, `⁻1ᴇ50→Ymin`, `1ᴇ50→Ymax` first, then the real window (fixed in MOHR v3).
- **Unary minus must be `⁻`**, the (−) key. `-5` is ERR:SYNTAX.
- **Goto or Menu( inside If-Then, For(, While or Repeat** leaks memory and ends in ERR:MEMORY. Put the jump after `End`, or use a single-line `If cond` followed by `Goto X`.
- **Menu items starting with "1 …"**: the calculator adds `1:` itself, so the screen would show `1:1 …`.
- **Input after `ClrHome` + `Output(1,…)`**: Input writes at the Disp cursor (row 1) and covers your header. Use `Disp` for header lines before `Input`.
- **`Disp` of a matrix after `Output(` rows**: the matrix starts at the Disp cursor. Use `Disp` for the header, then `Disp` the matrix, then `Output(` below it.
- **`toString(` and `eval(`** need OS 5.2+. Avoid them.
- **Labels** are 1–2 characters (A–Z, 0–9, θ) and must be unique.

## Tokenizer notes (tivars)
- **Tokenizer:** `pip install tivars`, using `TIProgram` and `TI_84PCE`. Use smart mode.
- **π, √ and ⁻¹ inside strings** need stand-ins, which build.py swaps in and out.
- **In code,** write `pi` for π and `sqrt(` for √(.
- **Commands with a trailing space** in the token table:
  - `Pause `, `FnOff `, `PlotsOff `, `AxesOn `
  - `If `, `Goto `, `Lbl `, `Disp `, `Input `, `Repeat `, `DelVar `, `StoreGDB `, `RecallGDB `
- **Statement per line, no leading `:`.**

## Modes to set at the start
Her calculator was in a+bi mode and could be in FRAC, Sci or Par mode. Set these at the start:

`Degree`, `Normal`, `Real`, `Func`, `DEC`, `Float`, `Full`

Also save her graph settings with `StoreGDB 9` and restore them on Quit with `RecallGDB 9`. Tell her the program leaves Degree and Real on.

## Numbers on screen
- **Values far from 1 (strain ~1E-4):** `round(x,4)` shows 4ᴇ⁻4 or 0. Use a precision variable, for example `4→L`, `If K=2`, `7→L`, then `round(x,L)`.
- **Long numbers** wrap past column 26. Start numbers at column 17 or less, or round them.

## Safety
Pure TI-BASIC cannot damage the calculator or its OS. The worst case is an error screen.
- **Tell the student:** pick **1:Quit**, never 2:Goto, unless you ask for a Goto photo.
- **The program uses:**
  - the letter variables A–Z and θ
  - `Str1`–`Str5`
  - the matrices `[H] [I] [J]`
  - `ʟMOHR`, which keeps the last givens, and `ʟMOHD`, which is deleted on Quit
  - the graph slot `GDB9`
