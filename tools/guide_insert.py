"""Add calculator (MOHR) sections, a problem finder and back navigation to the study guide.

Usage: python3 tools/guide_insert.py <in.html> <out.html> <index.json>
"""
import json
import sys

src, dst, idx_path = sys.argv[1:4]
html = open(src, encoding="utf-8").read()
index = json.load(open(idx_path))

K = lambda k: f"<kbd>{k}</kbd>"  # noqa: E731
START = (f"Run the program: press {K('prgm')}, pick <b>MOHR</b>, press {K('enter')} {K('enter')}, "
         f"then {K('enter')} again on the title screen.")
SOLVER = "Pick <b>1:EXAM SOLVER</b>"
EDIT = (f"On the givens screen, use {K('▲')} {K('▼')} to move the ► arrow. Press {K('enter')} on a row, "
        f"type the number, press {K('enter')}. Negative numbers use the {K('(−)')} key, not minus.")
SOLVE = f"Arrow down to <b>SOLVE ►</b> and press {K('enter')}. Press {K('enter')} to go to the next screen."

PATH = {
    "block": f"{SOLVER}, then <b>2:FORCES ON A BLOCK</b>.",
    "stress": f"{SOLVER}, then <b>1:STRESS ELEMENT</b>.",
    "bend": f"{SOLVER}, then <b>5:BENDING (BONE/BEAM)</b>.",
    "true": f"{SOLVER}, then <b>7:TRUE VS ENGINEERING</b>.",
    "e2": f"{SOLVER}, then <b>8:MORE TYPES</b>, then <b>1:E FROM 2 POINTS (TOE)</b>.",
    "check": f"{SOLVER}, then <b>8:MORE TYPES</b>, then <b>2:σ AND ε CHECK (TENDON)</b>.",
    "lap": f"{SOLVER}, then <b>8:MORE TYPES</b>, then <b>3:LAPLACE (ANEURYSM)</b>.",
    "strain": "From the main menu pick <b>5:TISSUE TESTS</b>, then <b>2:STRAIN ε = ΔL/L₀</b>.",
}

# id: (anchor kind, anchor key, path, givens, what to read, extra note, extra shot ids)
C = {
    "l1": ("lesson", "Picking the Right Face Area", "block",
           "In the <b>Fx</b> row type the z-force, −500 (the push, so negative). Then Fy = 0, Fshear = 100, face a = 20, face b = 20",
           "σ₁₁ = −1.25 MPa is your σ<sub>zz</sub>, and σ₁₂ = 0.25 MPa is your τ<sub>zy</sub>.",
           "The calculator calls the two directions 1 and 2. Here 1 means z and 2 means y. The next screen also shows Mohr&rsquo;s circle values, which this question does not ask for.", []),
    "l2": ("lesson", "Real-World Rotation Angle", "stress",
           "σ₁₁ = 80, σ₂₂ = 20, σ₁₂ = 15",
           "σc = 50, r = 33.54 (= τmax), σ₁ = 83.54, σ₂ = 16.46, 2θp = 26.57° and θp = 13.28° (all kPa).",
           "Pick <b>1:DRAW THE CIRCLE</b> on the next menu to see the circle, or <b>4:STEPS AGAIN</b> for all 6 class steps.", []),
    "l3": ("lesson", "Spot the 3-Point Bending Trap", "bend",
           "F = 1000 (N), post span Lp = 400 (mm, NOT 500), r out = 15, r in = 10, rect width b = 0, rect thick t = 0, M if given = 0, fail σ = 60",
           "M = 100,000 N·mm, I = 31,907 mm⁴, σ = −47.0 MPa on top and +47.0 MPa on the bottom, and F to break = 1276 N = 1.28 kN.",
           "For the osteoporotic bone, change fail σ to 30. F to break becomes 638 N = 0.64 kN. To change one value, press enter until the <b>BONE RESULTS</b> menu, pick <b>3:MAIN MENU</b> (not 2:NEW NUMBERS), then 1:EXAM SOLVER, 5:BENDING again. Your numbers are still there. Change only that row, then SOLVE.", []),
    "l5": ("lesson", "Why Diameter Alone Misses Rupture Risk", "lap",
           "p = 13.3 (kPa), r = 12, wall h = 2",
           "σ wall = 39.9 kPa for the healthy aorta. Then change r to 25 and h to 1 for the aneurysm: σ wall = 166 kPa.",
           "r and h are both in mm, so they cancel and the answer stays in the unit of p. After the answer screen, press enter and you are back on the EXAM SOLVER menu. Pick 8:MORE TYPES and the same item again. Your numbers are still there, so change only the rows that differ.", ["l5b"]),
    "l6": ("lesson", "True Stress vs Engineering Stress", "true",
           "F = 1000 (mN), L₀ = 5, L now = 6.5, width₀ = 10, thick₀ = 3, width now = 9, thick now = 2.5",
           "ε eng = 0.30, ε true = 0.262, σ eng = 33.3 kPa, σ true = 44.4 kPa.",
           "The force is in mN, so the stresses come out in kPa. If a problem does not give the new width and thickness, put 0 for both and the calculator uses constant volume, A = A₀L₀/L.", []),
    "p1": ("prob", "1", "block",
           "Fx = 200, Fy = 350, Fshear = 0, face a = 20, face b = 2",
           "σ₁₁ = 5 MPa (σ<sub>xx</sub>), σ₂₂ = 8.75 MPa (σ<sub>yy</sub>), then τmax = r = 1.875 MPa.",
           "The summary shows θp = 90° because the bigger stress is along y (direction 2). The τmax plane is θp − 45 = 45° (or θp + 45 = 135°).", []),
    "p2": ("prob", "2", "strain",
           "L₀ = 2.0, L = 2.4",
           "ε = 0.20. Run it two more times: 2.0 to 2.7 gives 0.35, and 0.20 to 0.15 gives −0.25.",
           "Any length unit works as long as L₀ and L use the same one.", []),
    "p3": ("prob", "3", "bend",
           "F = 0, post span = 0, r out = 71.04, r in = 50, b = 0, t = 0, M if given = 150000 (N·mm), fail σ = 0",
           "|σ max| = 0.706 MPa for the hollow design. For the solid one, use r out = 50.46 and r in = 0: 1.49 MPa.",
           "M = 150 N·m = 150,000 N·mm. To change one value, press enter until the <b>BONE RESULTS</b> menu, pick <b>3:MAIN MENU</b> (not 2:NEW NUMBERS), then 1:EXAM SOLVER, 5:BENDING again. Your numbers are still there. Change only that row, then SOLVE.", []),
    "p4": ("prob", "4", "block",
           "Fx = 0, Fy = −200 (push), Fshear = 100, face a = 10, face b = 10",
           "σ₂₂ = −2 kPa, σ₁₂ = 1 kPa. Then σ₁ = +0.41 kPa and σ₂ = −2.41 kPa.",
           "The force is in mN on mm², so every stress is in kPa. This agrees with the corrected answer here, not the key&rsquo;s sign slip.", []),
    "p6": ("prob", "6", "check",
           "F = 100, diameter d = 5, E = 800 (MPa, since 0.80 GPa = 800 MPa), ult strain = 0.08",
           "Tendon: σ = 5.09 MPa, ε = 0.0064, SAFE. Then run it again for muscle: d = 60, E = 0.1, ult strain = 0.6 gives σ = 35.4 kPa, ε = 0.354, SAFE.",
           "Type the diameter. The calculator halves it for you. After the answer screen, press enter and you are back on the EXAM SOLVER menu. Pick 8:MORE TYPES and the same item again. Your numbers are still there, so change only the rows that differ.", ["p6b"]),
    "p7": ("prob", "7", "stress",
           "σ₁₁ = −50, σ₂₂ = −50, σ₁₂ = 0 (any p works, here p = 50)",
           "r = 0, so σ₁ = σ₂ = −50 and τmax = 0. The circle is a single point.",
           "Pick <b>1:DRAW THE CIRCLE</b> to see the single point at (−p, 0).", []),
    "p9": ("prob", "9", "bend",
           "F = 1, post span Lp = 100 (mm, NOT 150), r out = 10, r in = 7, b = 0, t = 0, M = 0, fail σ = 0",
           "M = 25 N·mm, I = 5968 mm⁴, σ = ±0.0419 MPa = ±42 kPa (bottom +, top −).",
           "r in = r out − wall = 10 − 3 = 7 mm.", []),
    "p10": ("prob", "10", "block",
            "Fx = 1000 (mN), Fy = 1500 (mN), Fshear = 0, face a = 10, face b = 2",
            "σ₁₁ = 50 kPa, σ₂₂ = 75 kPa, τmax = 12.5 kPa (at 45&deg;).",
            "Typing the forces in mN makes the answers come out in kPa. The summary shows θp = 90° because the bigger stress is along y. The τmax plane is θp − 45 = 45°.", []),
    "p12": ("prob", "12", "true",
            "F = 500 (mN), L₀ = 5, L now = 6.8, width₀ = 20, thick₀ = 0.5, width now = 18, thick now = 0.4",
            "ε eng = 0.36, ε true = 0.307, σ eng = 50 kPa, σ true = 69.4 kPa.", "", []),
    "p13": ("prob", "13", "e2",
            "ε₁ = 0.24, σ₁ = 45, ε₂ = 0.32, σ₂ = 73",
            "E = 350 kPa and the toe region ends at ε₀ = 0.111.", "", []),
    "p14": ("prob", "14", "block",
            "Fx = 800, Fy = 0, Fshear = 200, face a = 6, face b = 4",
            "σ₁₁ = 33.3 MPa (σ<sub>xx</sub>) and σ₁₂ = 8.33 MPa (σ<sub>xy</sub>). All other entries are 0.",
            "The calculator only does the 2D part. Write the 3&times;3 tensor yourself with zeros in the z row and column, and ignore the ANSWER SUMMARY screen. For the key&rsquo;s other accepted answer, use face a = 6 and face b = 80 to get σ₁₂ = 0.417 MPa.", []),
    "p15": ("prob", "15", "bend",
            "F = 300, post span = 25, r out = 0, r in = 0, rect width b = 6, rect thick t = 4, M = 0, fail σ = 250",
            "I = 32 mm⁴, c = 2 mm, σ = 117 MPa (holds). Change post span to 50: 234 MPa (still under 250, but close).",
            "The screw spacing L goes in the <b>post span Lp</b> row. When rect width b is more than 0, the calculator uses I = b t³/12 instead of the circle formula. The F to break line is not asked for here, so ignore it. To change one value, press enter until the <b>BONE RESULTS</b> menu, pick <b>3:MAIN MENU</b> (not 2:NEW NUMBERS), then 1:EXAM SOLVER, 5:BENDING again. Your numbers are still there. Change only that row, then SOLVE.", []),
    "p16": ("prob", "16", "e2",
            "ε₁ = 0, σ₁ = 0, ε₂ = 0.05, σ₂ = 0.12",
            "E = 2.4 MPa for muscle.",
            "Use (0, 0) as point 1 only when the line goes through the origin (no toe region), like muscle.", []),
}


PRE = {"p3": "Before you start MOHR, find r out on the home screen. Use mm: A = 80 cm² = 8000 mm². Hollow: √(8000/π + 50²) = 71.04. Solid: √(8000/π) = 50.46."}


def shots(ids):
    figs = []
    for cid in ids:
        for f in index[cid]:
            figs.append(
                f'<figure class="shot"><button type="button" class="zoom" aria-label="Enlarge calculator screen">'
                f'<img src="calc/{f}" alt="MOHR calculator screen" loading="lazy"></button></figure>')
    return '<div class="shots calc-shots">' + "".join(figs) + "</div>"


def block(cid):
    _, _, path, givens, read, note, extra = C[cid]
    steps = ([PRE[cid]] if cid in PRE else []) + [START, PATH[path]]
    if path != "strain":
        steps += [EDIT, f"Type these givens: {givens}.", SOLVE]
    else:
        steps += [f"Type the givens when asked: {givens}."]
    steps += [f"Read the answers: {read}"]
    li = "".join(f"<li>{s}</li>" for s in steps)
    n = f'<p class="calc-note">{note}</p>' if note else ""
    return (f'\n<details class="calc-details"><summary>Use your calculator to solve this (MOHR)</summary>'
            f'<div class="calc-inner"><ol class="calc-steps">{li}</ol>{n}{shots([cid] + extra)}</div></details>\n')


count = 0
for cid, (kind, key, *_rest) in C.items():
    if kind == "lesson":
        marker = f'<div class="check-box">\n<h4>Check Question &mdash; {key}'
        assert html.count(marker) == 1, cid
        html = html.replace(marker, block(cid) + marker)
    else:
        h = f"<h3>Problem {key}</h3>"
        assert html.count(h) == 1, cid
        i = html.index(h)
        j = html.index('<details class="solution-box">', i)
        k = html.index("</details>", j) + len("</details>")
        html = html[:k] + block(cid) + html[k:]
    count += 1

# Problem finder card at the top of the Battle Plan tab
rows = [
    ("Stress tensor from forces on a cube or square", "Lesson 1, Problems 1, 4, 10, 14", "Exam Solver, 2:FORCES ON A BLOCK"),
    ("Mohr&rsquo;s circle from a stress matrix", "Lesson 2, Problem 7", "Exam Solver, 1:STRESS ELEMENT"),
    ("Stress on a plane turned by &theta;", "Any rotation question", "Exam Solver, 4:TURN BY ANGLE &theta;"),
    ("3-point bending, hollow or solid bone, plate", "Lesson 3, Problems 3, 9, 15", "Exam Solver, 5:BENDING (BONE/BEAM)"),
    ("Engineering vs true stress and strain", "Lesson 6, Problem 12", "Exam Solver, 7:TRUE VS ENGINEERING"),
    ("Young&rsquo;s modulus from points, toe region", "Problems 13, 16", "Exam Solver, 8:MORE TYPES, 1"),
    ("Stress and strain check (tendon, muscle)", "Problem 6", "Exam Solver, 8:MORE TYPES, 2"),
    ("Aneurysm wall stress, Laplace", "Lesson 5", "Exam Solver, 8:MORE TYPES, 3"),
    ("Simple strain &Delta;L/L<sub>0</sub>", "Problem 2", "Main menu, 5:TISSUE TESTS, 2"),
    ("Concept questions (curves, fractures, Wolff, Marfan)", "Lessons 4, 7, Problems 5, 8, 11, 17", "No calculator, use the lessons"),
]
tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td><strong>{c}</strong></td></tr>" for a, b, c in rows)
finder = f'''<div class="card calc-finder" id="calc-finder">
<h2>Which Problems Use Your Calculator</h2>
<p>Your TI-84 program <b>MOHR</b> solves these problem types. Open any problem below and click the purple <b>Use your calculator to solve this</b> bar for the exact keys and screens. Use the <b>EXAM SOLVER</b> on test day: type the givens, then SOLVE.</p>
<div class="table-wrap"><table><thead><tr><th>Problem type</th><th>Where in this guide</th><th>MOHR menu</th></tr></thead><tbody>{tr}</tbody></table></div>
<p class="calc-note">Stuck on a calculator screen? On a givens screen press <kbd>clear</kbd> to go back. On any menu pick the last item (MAIN MENU or BACK). To quit completely press <kbd>on</kbd>, then 1:Quit.</p>
</div>
'''
m = '<section id="tab-plan" class="tab-panel active">\n'
assert html.count(m) == 1
html = html.replace(m, m + "\n" + finder)

# Back button in the tab bar
m = '<nav class="tab-nav" role="tablist" aria-label="Study Guide Sections">\n'
assert html.count(m) == 1
html = html.replace(m, m + '<button class="tab-back" id="tabBack" type="button" hidden>&larr; Back</button>\n')

css = '''
.calc-details{margin:12px 0;border:1px solid var(--indigo-border);border-radius:12px;background:var(--indigo-soft)}
.calc-details>summary{cursor:pointer;padding:10px 14px;font-weight:700;color:var(--indigo);list-style-position:inside}
.calc-inner{padding:0 14px 14px}
.calc-steps{margin:6px 0 10px 20px}
.calc-steps li{margin-bottom:6px}
.calc-note{font-size:.9rem;color:var(--text-muted);margin:6px 0 10px}
.calc-shots{grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr))}
kbd{display:inline-block;font:700 .8rem ui-monospace,monospace;padding:1px 6px;border:1px solid var(--border-strong);border-bottom-width:2px;border-radius:5px;background:var(--surface);color:var(--text)}
.tab-back{border:1px solid var(--border-strong);background:var(--surface);color:var(--text);font-weight:700;font-size:.86rem;padding:8px 13px;border-radius:var(--radius-sm);cursor:pointer}
.to-top{position:fixed;right:max(16px,env(safe-area-inset-right,0px));bottom:calc(16px + env(safe-area-inset-bottom,0px));z-index:60;border:0;border-radius:999px;padding:10px 14px;font-weight:700;background:var(--teal);color:#fff;box-shadow:var(--shadow);cursor:pointer}
'''
m = "@media (min-width:860px){.shots.two{grid-template-columns:repeat(2,minmax(0,1fr))}}\n</style>"
assert html.count(m) == 1
html = html.replace(m, m.replace("</style>", css + "</style>"))

js = '''
<button class="to-top" id="toTop" type="button" hidden>&uarr; Top</button>
<script>
{
const names={"tab-plan":"plan","tab-formulas":"formulas","tab-lessons":"lessons","tab-mohr":"mohr","tab-practice":"practice","tab-tracker":"tracker"};
const ids={};Object.keys(names).forEach(k=>{ids[names[k]]=k;});
const back=document.getElementById("tabBack"),top=document.getElementById("toTop"),lbox=document.getElementById("lightbox");
let depth=0,lbPushed=false;
function show(id){document.querySelectorAll(".tab-btn").forEach(b=>b.classList.toggle("active",b.dataset.tab===id));document.querySelectorAll(".tab-panel").forEach(p=>p.classList.toggle("active",p.id===id));}
function fromHash(){const h=location.hash.slice(1);if(ids[h]){show(ids[h]);return;}if(/^lesson-\\d$/.test(h)){show("tab-lessons");const el=document.getElementById(h);if(el)setTimeout(()=>el.scrollIntoView(),0);return;}if(h==="calc-finder"){show("tab-plan");return;}show("tab-plan");}
function sync(){back.hidden=depth<=0;}
document.querySelectorAll(".tab-btn").forEach(b=>b.addEventListener("click",()=>{const n=names[b.dataset.tab];if(location.hash.slice(1)!==n){try{history.pushState(null,"","#"+n);depth++;}catch(e){}}sync();}));
document.querySelectorAll(".jump-pill").forEach(a=>a.addEventListener("click",e=>{e.preventDefault();try{history.pushState(null,"",a.hash);depth++;}catch(e2){}fromHash();sync();}));
back.addEventListener("click",()=>{if(depth>0){history.back();}else{show("tab-plan");}});
window.addEventListener("popstate",()=>{if(lbPushed){lbox.hidden=true;lbPushed=false;return;}depth=Math.max(0,depth-1);fromHash();sync();window.scrollTo(0,0);});
document.addEventListener("click",e=>{if(e.target.closest(".zoom")){try{history.pushState({lb:1},"",location.href);lbPushed=true;}catch(e2){}}});
lbox.addEventListener("click",e=>{if((e.target===lbox||e.target.id==="lbClose")&&lbPushed){e.stopPropagation();history.back();}},true);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&lbPushed&&!lbox.hidden){e.stopPropagation();history.back();}},true);
window.addEventListener("scroll",()=>{top.hidden=window.scrollY<600;},{passive:true});
top.addEventListener("click",()=>window.scrollTo({top:0,behavior:"smooth"}));
if(location.hash)fromHash();
}
</script>
'''
m = "\n</body></html>"
assert html.count(m) == 1
html = html.replace(m, js + m)

open(dst, "w", encoding="utf-8").write(html)
print("inserted", count, "calculator sections")
