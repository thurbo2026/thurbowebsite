"""Maakt een vierkant PDF-portfolio (pagina's van 30 x 30 cm, als spreads) uit de inhoud van de site.

Wat erin komt, bepaal je in Pages CMS:
- per foto of tekening het vinkje "In portfolio" (projecten en Ander Werk);
- per project eventueel een korte portfoliotekst (anders de gewone Engelse projecttekst);
- het cv in portfolio/cv.json (onderdeel "Portfolio-cv").
Telefoonnummer en geboortedatum staan niet in de (openbare) repository maar komen uit
omgevingsvariabelen: TELEFOON en GEBOORTEDATUM (in GitHub: secrets).

Gebruik: python3 portfolio/maak_portfolio.py --wie Beau --uit portfolio.pdf
"""
import argparse, datetime, json, os, re, html, subprocess, shutil, tempfile
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--wie", default="Beau")
ap.add_argument("--uit", default="portfolio.pdf")
ap.add_argument("--taal", default="en", choices=["en", "nl"])
ap.add_argument("--chrome", default=shutil.which("google-chrome") or shutil.which("chromium") or "google-chrome")
args = ap.parse_args()

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = tempfile.mkdtemp(prefix="portfolio-")
WIE = args.wie
P, M, COL, GUT = 297, 10, 86, 9.5          # pagina, marge, kolom, goot (mm)
TOP, BOT = 22, 277                         # beeldvlak van de tekeningpagina's
cx = lambda i: M + i * (COL + GUT)
e = html.escape
strip = lambda t: re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t or "")
load = lambda f: json.load(open(os.path.join(REPO, f), encoding="utf-8"))

projecten = [p for p in load("content/projecten.json")["projecten"] if WIE in (p.get("ontworpen_door") or [])]
ander = load("content/ander-werk.json")["andere_werken"]
TAAL = args.taal
_cv = load("portfolio/cv.json").get(WIE.lower())
cv = dict(_cv, **_cv.get(TAAL, {})) if _cv else None
T = {
    "en": dict(year="Year", location="Location", brief="Brief", tutors="Tutors", team="Team", scale="drawn at scale",
               own="own work", photo="Photography", other="Other work", contents="CONTENTS", project="PROJECT", pages="pages",
               yr="year", sub1="CV &amp; SELECTED WORKS", sub2="ARCHITECTURE &amp; URBANISM", edu="EDUCATION", work="WORK EXPERIENCE",
               langs="LANGUAGES", extra="EXTRACURRICULAR ACTIVITIES", dob="DATE OF BIRTH", phone="PHONE", loc="LOCATION"),
    "nl": dict(year="Jaar", location="Locatie", brief="Opgave", tutors="Begeleiding", team="Team", scale="gemaakt op schaal",
               own="eigen werk", photo="Fotografie", other="Overig werk", contents="INHOUDS<br>OPGAVE", project="PROJECT", pages="pagina",
               yr="jaar", sub1="CV &amp; GESELECTEERDE WERKEN", sub2="ARCHITECTUUR &amp; STEDENBOUW", edu="OPLEIDINGEN", work="WERKERVARING",
               langs="TALEN", extra="EXTRACURRICULAIRE ACTIVITEITEN", dob="GEBOORTEDATUM", phone="TELEFOON", loc="WOONPLAATS"),
}[TAAL]
def veld(o, k):
    """Veld in de gekozen taal: Engels valt terug op Nederlands."""
    return (o.get(k + "_en") or o.get(k)) if TAAL == "en" else o.get(k)

# ---------- beelden ----------
_cache = {}
def img(entry):
    """entry: dict uit de CMS (beeld, bijsnijden, bijschrift_en). -> (pad, verhouding, bijschrift, schaal)"""
    key = entry["beeld"] + (entry.get("bijsnijden") or "")
    if key in _cache: return _cache[key]
    im = Image.open(os.path.join(REPO, entry["beeld"].lstrip("/"))).convert("RGB")
    code = (entry.get("bijsnijden") or "").split()
    if len(code) == 4:
        x1, y1, x2, y2 = map(float, code); w, h = im.size
        im = im.crop((round(w * x1 / 100), round(h * y1 / 100), round(w * x2 / 100), round(h * y2 / 100)))
    im.thumbnail((1600, 1600))                      # houdt de pdf onder de 10 MB
    out = os.path.join(WORK, f"{len(_cache):03d}.jpg")
    im.save(out, quality=72, optimize=True, progressive=True)
    cap = veld(entry, "bijschrift") or ""
    scale = ""
    m = re.search(r",\s*(1[:.]\s?\d+)\s*$", cap)
    if m:
        scale, cap = T["scale"] + " " + m.group(1).replace(".", ":"), cap[:m.start()]
    _cache[key] = (out, im.size[0] / im.size[1], cap, scale)
    return _cache[key]

def figure(entry, x, y, w, h, fit="contain", caption=True):
    f, a, cap, scale = img(entry)
    c = (f'<div class="cap" style="left:{x:.2f}mm;top:{y + h + 1.6:.2f}mm;width:{w:.2f}mm"><span>{e(cap)}</span>'
         f'<span>{e(scale)}</span></div>') if caption and (cap or scale) else ""
    return f'<img style="left:{x:.2f}mm;top:{y:.2f}mm;width:{w:.2f}mm;height:{h:.2f}mm;object-fit:{fit}" src="file://{f}">' + c

W_AREA, H_AREA, GAP, CAP = P - 2 * M, BOT - TOP, 8, 6
def row_heights(rows):
    return [(W_AREA - GAP * (len(r) - 1)) / sum(img(x)[1] for x in r) for r in rows]
def fit_scale(rows):
    fixed = CAP * len(rows) + GAP * (len(rows) - 1)
    return (H_AREA - fixed) / sum(row_heights(rows))

def rows_layout(rows):
    """Elke rij even hoog over de volle breedte; het geheel geschaald tot het past en verticaal gecentreerd."""
    hs = row_heights(rows)
    s = min(1, fit_scale(rows))
    total = s * sum(hs) + CAP * len(rows) + GAP * (len(rows) - 1)
    y = TOP + (H_AREA - total) / 2
    out = []
    for r, h in zip(rows, hs):
        h *= s; x = M
        for n in r:
            w = h * img(n)[1]
            out.append(figure(n, x, y, w, h)); x += w + GAP
        y += h + CAP + GAP
    return "".join(out)

def paginate(entries):
    """Staande beelden komen naast elkaar (max. 3), liggende alleen op een rij;
    rijen delen een pagina zolang alles nog groot genoeg blijft."""
    rows, cur = [], []
    for en in entries:
        a = img(en)[1]
        if a < 1.15 and (not cur or sum(img(x)[1] for x in cur) + a <= 2.4):
            cur.append(en); continue
        if cur: rows.append(cur); cur = []
        if a < 1.15: cur = [en]
        else: rows.append([en])
    if cur: rows.append(cur)
    pages = []
    for r in rows:
        if pages and len(pages[-1]) < 3 and fit_scale(pages[-1] + [r]) >= 0.8:
            pages[-1].append(r)
        else:
            pages.append([r])
    return pages

# ---------- pagina's ----------
pageno = [0]
def page(body, side, header=None, number=True, project=""):
    h = ""
    if header is not None:
        h = (f'<div class="hdr L"><b>{e(project.upper())}</b>&nbsp;&nbsp;|&nbsp;&nbsp;{e(header)}</div>' if side == "L" else
             f'<div class="hdr R">{e(header)}&nbsp;&nbsp;|&nbsp;&nbsp;<b>{e(project.upper())}</b></div>')
    naam = cv["naam"] if cv else WIE
    f = f'<div class="ftr"><b>PORTFOLIO</b>&nbsp;&nbsp;|&nbsp;&nbsp;{e(naam)}</div>' if side == "L" else ""
    n = ""
    if number:
        pageno[0] += 1
        n = f'<div class="pn">{pageno[0]}</div>'
    return f'<div class="half {side}">{h}{body}{f}{n}</div>'

def split_text(t):
    """Eerste ~40% (hele zinnen) naast de titel, de rest eronder."""
    paras = [p.strip() for p in strip(t).split("\n") if p.strip()]
    sents = [s for p in paras for s in re.split(r"(?<=[.!?])\s+", p)]
    total = sum(len(s.split()) for s in sents); acc = k = 0
    while k < len(sents) - 1 and acc < 0.4 * total:
        acc += len(sents[k].split()); k += 1
    return " ".join(sents[:k]), " ".join(sents[k:])

def opener(p, imgs, side):
    t_en = veld(p, "titel")
    intro, rest = split_text(veld(p, "portfolio_tekst") or veld(p, "tekst"))
    facts = [(T["year"], p.get("jaar")), (T["location"], veld(p, "locatie")), (T["brief"], veld(p, "opgave")),
             (T["tutors"], strip(p.get("bureau_of_begeleiding"))),
             (T["team"], p.get("ontwerpteam") if "," in (p.get("ontwerpteam") or "") else None)]
    fx = "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in facts if v)
    figs = "".join(f'<div class="fi" style="flex:{1 / img(n)[1]:.3f} 1 0"><img src="file://{img(n)[0]}">'
                   f'<div class="c">{e(img(n)[2])}</div></div>' for n in imgs)
    body = (f'<div class="op-left" style="left:{cx(0)}mm;width:{COL}mm"><h1>{e(t_en.upper())}</h1>'
            f'<div class="txt">{e(rest)}</div><dl>{fx}</dl></div>'
            f'<div class="op-right" style="left:{cx(1)}mm;width:{2 * COL + GUT}mm">'
            f'<div class="txt intro" style="width:{COL}mm">{e(intro)}</div><div class="figs">{figs}</div></div>')
    return page(body, side, project=t_en)

halves, toc = [], []
def side(): return "R" if len(halves) % 2 else "L"

for p in projecten:
    fotos = [f for f in p.get("fotos") or [] if f.get("in_portfolio") and f.get("beeld")]
    tek = [f for f in p.get("tekeningen") or [] if f.get("in_portfolio") and f.get("beeld")]
    if not fotos and not tek: continue
    start = pageno[0] + 1
    first = (fotos or tek)[:1]
    rest = [x for x in fotos + tek if x is not first[0]]
    # tweede liggende foto mag mee op de openingspagina
    if len(fotos) > 1 and img(fotos[0])[1] >= 1.2 and img(fotos[1])[1] >= 1.2:
        first.append(fotos[1]); rest.remove(fotos[1])
    halves.append(opener(p, first, side()))
    t_en = veld(p, "titel")
    for rows in paginate(rest):
        hdr = img(rows[0][0])[2]
        halves.append(page(rows_layout(rows), side(), header=hdr[:1].lower() + hdr[1:], project=t_en))
    toc.append((t_en, start, pageno[0], p.get("jaar") or "", (fotos or tek)[0]))

photos = [w for w in ander if w.get("in_portfolio") and w.get("beeld") and (not w.get("door") or WIE in w["door"])][:12]
if photos:
    cols = 4 if len(photos) > 6 else 3
    nrows = -(-len(photos) // cols)
    w = (W_AREA - (cols - 1) * 10) / cols; h = min(w * 4 / 3, (H_AREA - (nrows - 1) * 10) / nrows)
    y0 = TOP + (H_AREA - nrows * h - (nrows - 1) * 10) / 2
    figs = "".join(figure(f, cx(0) + (i % cols) * (w + 10), y0 + (i // cols) * (h + 10), w, h, fit="cover", caption=False)
                   for i, f in enumerate(photos))
    halves.append(page(figs, side(), header=T["own"], project=T["photo"]))
    toc.append((T["photo"], pageno[0], pageno[0], "", photos[0]))
if len(halves) % 2:
    halves.append('<div class="half"></div>')

# ---------- cover, cv, inhoud ----------
naam = (cv["naam"] if cv else WIE).upper()
cover = (f'<div class="single"><div class="cov"><span class="cl">PORTFOLIO {datetime.date.today().year}</span><span class="b">{e(naam)}</span>'
         f'<span class="cl b">{T["sub1"]}</span><span>{T["sub2"]}</span></div></div>')
back = (f'<div class="single"><div class="cov"><span class="cl b">PORTFOLIO {datetime.date.today().year}</span><span>{e(naam)}</span>'
        f'<span class="cl">{T["sub1"]}</span><span class="b">{T["sub2"]}</span></div></div>')

def entries(lst):
    return "".join(f'<div class="ent"><div class="eh"><b>{e(x["naam"].upper())}</b><span>{e(x.get("periode", ""))}</span></div>'
                   f'<i>{e(x.get("rol", ""))}</i>' + "".join(f"<div>{e(l)}</div>" for l in (x.get("regels") or "").split("\n") if l.strip())
                   + "</div>" for x in lst)
def bars(lst, grouped):
    out, g = "", None
    for x in lst:
        if grouped and x.get("groep") != g:
            g = x.get("groep"); out += f'<div class="bh">{e(g)}</div>'
        out += (f'<div class="bar"><span>{e(x["naam"])}</span><span class="track"><span style="width:{float(x.get("niveau") or 0):.0f}%">'
                f'</span></span><span class="lv">{e(x.get("label") or "")}</span></div>')
    return out

spreads = []
if cv:
    details = [(T["dob"], os.environ.get("GEBOORTEDATUM")), (T["phone"], os.environ.get("TELEFOON")), ("EMAIL", cv.get("email")),
               ("WEBSITE", cv.get("website")), (T["loc"], cv.get("woonplaats"))]
    portret = (f'<img style="left:{cx(1)}mm;top:{M}mm;width:{COL}mm;height:{COL}mm;object-fit:cover" '
               f'src="file://{img({"beeld": cv["portret"]})[0]}">') if cv.get("portret") else ""
    cv_left = (f'<div style="position:absolute;left:{cx(0)}mm;top:70mm;width:{COL}mm"><h1 class="r">CV</h1>'
               f'<div class="txt">{e(cv.get("intro", ""))}</div></div>{portret}'
               f'<div style="position:absolute;left:{cx(1)}mm;top:106mm;width:{COL}mm"><h2>{e(naam)}</h2><dl class="det">'
               + "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in details if v) + "</dl></div>")
    cv_right = (f'<div class="cvc" style="left:{M}mm;top:{M}mm;width:118mm"><h2>{T["edu"]}</h2>{entries(cv.get("opleidingen", []))}'
                f'<h2 class="gap">{T["work"]}</h2>{entries(cv.get("werk", []))}</div>'
                f'<div class="cvc" style="left:150mm;top:{M}mm;width:137mm"><h2>SOFTWARE</h2>{bars(cv.get("software", []), True)}'
                f'<h2 class="gap">{T["langs"]}</h2>{bars(cv.get("talen", []), False)}'
                f'<h2 class="gap">{T["extra"]}</h2>{entries(cv.get("nevenactiviteiten", []))}</div>')
    spreads.append((page(cv_left, "L", number=False), page(cv_right, "R", number=False)))

if len(toc) > 5:   # vijf plekken: de eerste vier projecten en de rest als "Other work"
    rest = toc[4:]
    jaren = sorted(j for *_, j, _ in rest if j)
    toc = toc[:4] + [(T["other"], rest[0][1], rest[-1][2], f"{jaren[0]} – {jaren[-1]}" if jaren else "", rest[0][4])]
slots = [("L", 1), ("L", 2), ("R", 0), ("R", 1), ("R", 2)]
tl = tr = ""
for (s, col), (name, a, b, yr, th) in zip(slots, toc):
    blk = (f'<img style="left:{cx(col)}mm;top:106mm;width:{COL}mm;height:{COL}mm;object-fit:cover" src="file://{img(th)[0]}">'
           f'<div class="tl" style="left:{cx(col)}mm;width:{COL}mm"><b>{e(name.upper())}</b><div>{a}{f" – {b}" if b != a else ""}</div>'
           f'<div class="g">{e(yr)}</div></div>')
    if s == "L": tl += blk
    else: tr += blk
toc_left = (f'<h1 class="r" style="position:absolute;left:{cx(0)}mm;width:{COL}mm;top:166mm">{T["contents"]}</h1>'
            f'<div class="tl r" style="left:{cx(0)}mm;width:{COL}mm"><b>{T["project"]}</b><div>{T["pages"]}</div><div class="g">{T["yr"]}</div></div>' + tl)
spreads.append((page(toc_left, "L", number=False), page(tr, "R", number=False)))
spreads += [tuple(halves[i:i + 2]) for i in range(0, len(halves), 2)]
body = cover + "".join(f'<div class="spread">{"".join(s)}</div>' for s in spreads) + back

F = os.path.join(REPO, "portfolio", "fonts")
css = f"""
@font-face{{font-family:PortfolioSans;font-weight:300;src:url('file://{F}/Poppins-Light.ttf')}}
@font-face{{font-family:PortfolioSans;font-weight:300;font-style:italic;src:url('file://{F}/Poppins-LightItalic.ttf')}}
@font-face{{font-family:PortfolioSans;font-weight:700;src:url('file://{F}/Poppins-Bold.ttf')}}
@page cover{{size:{P}mm {P}mm;margin:0}} @page spread{{size:{2 * P}mm {P}mm;margin:0}}
*{{box-sizing:border-box;margin:0;padding:0;hyphens:none;-webkit-hyphens:none}}
body{{font-family:"Futura PT",Futura,PortfolioSans,sans-serif;font-weight:300;color:#111;font-size:9.6pt;line-height:1.62}}
b,h1,h2,.b{{font-weight:700}}
.single{{page:cover;width:{P}mm;height:{P}mm;position:relative;break-after:page}}
.spread{{page:spread;width:{2 * P}mm;height:{P}mm;display:flex;break-after:page}}
.half{{width:{P}mm;height:{P}mm;position:relative;overflow:hidden}}
.half img{{position:absolute;display:block}}
.hdr{{position:absolute;top:9mm;font-size:10.5pt}} .hdr.L{{left:{M}mm}} .hdr.R{{right:{M}mm}}
.ftr{{position:absolute;left:{M}mm;bottom:9mm;font-size:10.5pt;color:#8a8a8a}}
.pn{{position:absolute;right:{M}mm;bottom:9mm;font-size:10.5pt;font-weight:700;color:#8a8a8a}}
.cap{{position:absolute;display:flex;justify-content:space-between;font-size:7.6pt;line-height:1.2;color:#333;gap:4mm}}
.cap span:first-child{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}} .cap span:last-child{{white-space:nowrap}}
h1{{font-size:31pt;line-height:1.02}} .r{{text-align:right}}
h2{{font-size:12.5pt;line-height:1.2;margin-bottom:3.5mm}} h2.gap{{margin-top:11mm}}
.txt{{text-align:justify;text-align-last:left}}
.op-left{{position:absolute;top:62mm}} .op-left h1{{text-align:right;margin-bottom:10mm}}
.op-left dl{{display:grid;grid-template-columns:17mm 1fr;gap:.8mm 3mm;margin-top:8mm;font-size:7.8pt;line-height:1.35;color:#555}}
.op-left dt{{font-weight:700;color:#111}}
.op-right{{position:absolute;top:26mm;bottom:20mm;display:flex;flex-direction:column}}
.op-right .intro{{margin-bottom:9mm}}
.figs{{flex:1;display:flex;flex-direction:column;gap:6mm;min-height:0}}
.fi{{display:flex;flex-direction:column;min-height:0}}
.fi img{{position:static;flex:1;min-height:0;width:100%;object-fit:contain;object-position:left top}}
.fi .c{{font-size:7.6pt;color:#333;margin-top:1.4mm;line-height:1.2}}
.cov{{position:absolute;left:0;right:0;top:136mm;display:grid;grid-template-columns:1fr 1fr;column-gap:12mm;row-gap:6mm;font-size:14pt;line-height:1.2}}
.cov .cl{{text-align:right}}
.det{{display:grid;grid-template-columns:auto 1fr;gap:2mm 4mm;font-size:9pt}} .det dt{{font-weight:700}} .det dd{{text-align:right}}
.cvc{{position:absolute;font-size:8.6pt;line-height:1.45}}
.ent{{margin-bottom:3.6mm}} .ent .eh{{display:flex;justify-content:space-between}} .ent i{{display:block;font-style:italic}}
.bh{{font-weight:700;margin-top:1.2mm}}
.bar{{display:grid;grid-template-columns:34mm 48mm 10mm;align-items:center;column-gap:6mm}}
.track{{height:.5mm;background:#ddd;position:relative}} .track span{{position:absolute;left:0;top:-.15mm;height:.8mm;background:#111}}
.lv{{text-align:right}}
.tl{{position:absolute;top:198mm;text-align:center;font-size:9.6pt;line-height:1.7}} .tl.r{{text-align:right}} .g{{color:#999}}
"""
doc = f"<!doctype html><html lang={TAAL}><head><meta charset=utf-8><style>{css}</style></head><body>{body}</body></html>"
hp = os.path.join(WORK, "portfolio.html"); open(hp, "w", encoding="utf-8").write(doc)
subprocess.run([args.chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                "--allow-file-access-from-files", f"--print-to-pdf={os.path.abspath(args.uit)}", "file://" + hp],
               check=True, capture_output=True)
print(f"{args.uit}: {pageno[0]} projectpagina's, {os.path.getsize(args.uit) / 1e6:.1f} MB")
