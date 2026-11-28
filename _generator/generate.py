#!/usr/bin/env python3
"""
Profile README asset generator (v2, monochrome / editorial).

    pip install fonttools uharfbuzz
    python3 generate.py          # writes ../assets/*.svg

All type is converted to outlines (HarfBuzz shaping + glyph paths), so it renders
identically on every device and needs no web fonts. All motion is SMIL inside the SVGs,
which GitHub renders inside <img> tags. No JavaScript anywhere.
"""
import math
import random
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

# ══════════════════════════ CONFIG ══════════════════════════
NAME_1, NAME_2 = "ASTITVA", "BANDIL"
HANDLE = "theyeeetguyyy"

# project plates: key, repo path, display name, line1, line2, language code, accent
PLATES = [
    ("aura", f"{HANDLE}/aura", "AURA", "audio-reactive visuals,", "straight in your browser.", "JS", "orange"),
    ("handsign", f"{HANDLE}/handsign", "HANDSIGN", "hand sign recognition,", "powered by computer vision.", "PY", "lime"),
    ("graphnotes", f"{HANDLE}/graphnotes", "GRAPHNOTES", "a notes app shaped like", "a graph, not a list.", "JS", "pink"),
    ("noesis", f"{HANDLE}/noesis", "NOESIS", "chat with your documents,", "ask a file, get answers.", "JS", "blue"),
    ("ceo_clone", f"{HANDLE}/ceo_clone", "CEO_CLONE", "a CEO clone,", "written in python.", "PY", "yellow"),
    ("adgen-erp", "adgenpharmacy/adgen-erp", "ADGEN-ERP", "ERP for adgen pharmacy,", "built in dart.", "DT", "orange"),
]

TICKER = ["AUDIO-REACTIVE VISUALS", "COMPUTER VISION", "DOCUMENT CHATBOTS", "FLUTTER APPS",
          "NOTES AS GRAPHS", "CREATIVE CODING", "LLM APPS"]

# (symbol, name, kind)
STACK = [("Js", "JavaScript", "language"), ("Py", "Python", "language"), ("Dt", "Dart", "language"),
         ("Fl", "Flutter", "framework"), ("Gl", "WebGL", "graphics"), ("Au", "Web Audio", "browser api"),
         ("Cv", "Computer Vision", "discipline"), ("Ml", "Machine Learning", "discipline"),
         ("Ll", "LLM apps", "discipline"), ("Rg", "RAG", "pattern"), ("Gt", "Git", "tooling"), ("Lx", "Linux", "os")]
# ═══════════════════════════════════════════════════════════

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
OUT.mkdir(parents=True, exist_ok=True)

BG, INK, MID, DIM, LINE = "#0b0b0a", "#f1efe9", "#8c8b86", "#55544f", "#262624"
ORANGE, LIME, PINK, BLUE, YELLOW = "#ff4a1c", "#c8ff2e", "#ff7ab6", "#4f7dff", "#ffd400"
ACC = {"orange": ORANGE, "lime": LIME, "pink": PINK, "blue": BLUE, "yellow": YELLOW}
PALETTE = [ORANGE, LIME, PINK, BLUE, YELLOW]


# ═════════════════════════ type engine ═════════════════════════
class Font:
    def __init__(self, key, file):
        self.key = key
        path = str(HERE / "fonts" / file)
        self.tt = TTFont(path)
        self.gs = self.tt.getGlyphSet()
        self.upem = self.tt["head"].unitsPerEm
        self.cmap = self.tt.getBestCmap()
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        self.paths = {}

    def layout(self, s):
        for ch in s:
            if ord(ch) not in self.cmap:
                raise ValueError(f"{self.key}: missing glyph {ch!r}")
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": False, "calt": False})
        x, out = 0, []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((info.codepoint, x + pos.x_offset))
            x += pos.x_advance
        return out, x

    def path(self, gid):
        if gid not in self.paths:
            pen = SVGPathPen(self.gs, ntos=lambda v: str(int(round(v))))
            self.gs[self.tt.getGlyphName(gid)].draw(pen)
            self.paths[gid] = pen.getCommands()
        return self.paths[gid]

    def gid(self, ch):
        return self.layout(ch)[0][0][0]


DISPLAY = Font("d", "display900.ttf")
DISPLAY8 = Font("e", "display800.ttf")
SERIF = Font("s", "serif.ttf")
SERIFI = Font("i", "serifi.ttf")
MONO = Font("m", "mono400.ttf")
MONOM = Font("n", "mono500.ttf")


def f(x):
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def kf(points, total):
    """[(t_seconds, value)] -> (values, keyTimes) for a SMIL animation of length `total`."""
    pts = sorted(points, key=lambda p: p[0])
    if pts[0][0] > 0:
        pts.insert(0, (0, pts[0][1]))
    if pts[-1][0] < total:
        pts.append((total, pts[-1][1]))
    out = []
    for t, v in pts:
        k = t / total
        if out and k <= out[-1][0]:
            k = out[-1][0] + 1e-4
        out.append([k, v])
    out[-1][0] = 1.0
    if len(out) > 1 and out[-2][0] >= 1.0:
        out[-2][0] = 1.0 - 1e-4
    return ";".join(str(v) for _, v in out), ";".join(f"{k:.4f}" for k, _ in out)


class Doc:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.defs, self.body, self._g, self._n = [], [], {}, 0

    def uid(self, p="u"):
        self._n += 1
        return f"{p}{self._n}"

    def glyph(self, font, gid):
        key = (font.key, gid)
        if key not in self._g:
            gid_name = f"{font.key}{gid}"
            self._g[key] = gid_name
            self.defs.append(f'<path id="{gid_name}" d="{font.path(gid)}"/>')
        return self._g[key]

    def measure(self, s, font, size, track=0.0):
        glyphs, total = font.layout(s)
        k = size / font.upem
        return (total + track * font.upem * max(len(glyphs) - 1, 0)) * k

    def text(self, x, y, s, font, size, fill, track=0.0, anchor="start", attrs=""):
        glyphs, total = font.layout(s)
        k = size / font.upem
        tr = track * font.upem
        wpx = (total + tr * max(len(glyphs) - 1, 0)) * k
        x0 = x - (wpx if anchor == "end" else wpx / 2 if anchor == "middle" else 0)
        uses = []
        for i, (gid, gx) in enumerate(glyphs):
            if not font.path(gid):
                continue
            uses.append(f'<use xlink:href="#{self.glyph(font, gid)}" x="{int(round(gx + tr * i))}"/>')
        return (f'<g transform="translate({f(x0)} {f(y)}) scale({k:.5f} {-k:.5f})" fill="{fill}" {attrs}>'
                + "".join(uses) + "</g>"), wpx

    def t(self, *a, **kw):
        return self.text(*a, **kw)[0]

    def render(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-label="{self.title}">\n'
                f'<defs>{"".join(self.defs)}</defs>\n' + "\n".join(self.body) + "\n</svg>\n")

    def save(self, name):
        s = self.render()
        (OUT / name).write_text(s, encoding="utf-8")
        print(f"  {name:26s} {len(s) / 1024:6.1f} KB")


def frame(d, w, h, ticks=True):
    d.body.append(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="{BG}" stroke="{LINE}"/>')
    if ticks:
        a = 8
        d.body.append(
            f'<path d="M12 {h - 12 - a}V{h - 12}H{12 + a} M{w - 12 - a} {h - 12}H{w - 12}V{h - 12 - a}" '
            f'fill="none" stroke="{DIM}" stroke-width="1"/>'
        )


def plus(x, y, r=3, col=DIM):
    return f'<path d="M{f(x - r)} {f(y)}H{f(x + r)}M{f(x)} {f(y - r)}V{f(y + r)}" stroke="{col}" stroke-width="1" fill="none"/>'


def slide_once(d, inner, x, y, w, h, begin, dur=0.95):
    cid = d.uid("c")
    d.defs.append(f'<clipPath id="{cid}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"/></clipPath>')
    return (f'<g clip-path="url(#{cid})"><g transform="translate(0 {f(h)})">'
            f'<animateTransform attributeName="transform" type="translate" from="0 {f(h)}" to="0 0" begin="{begin}s" '
            f'dur="{dur}s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".16 1 .3 1"/>{inner}</g></g>')


def slide_loop(d, inner, x, y, w, h, begin, total, hold_end, dur=0.9):
    cid = d.uid("c")
    d.defs.append(f'<clipPath id="{cid}"><rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}"/></clipPath>')
    pts = [(0, f"0 {f(h)}"), (begin, f"0 {f(h)}"), (begin + dur, "0 0"), (hold_end, "0 0"), (hold_end + 0.5, f"0 {f(h)}"), (total, f"0 {f(h)}")]
    vals, kts = kf(pts, total)
    n = len(vals.split(";")) - 1
    splines = ";".join([".16 1 .3 1"] * n)
    return (f'<g clip-path="url(#{cid})"><g transform="translate(0 {f(h)})">'
            f'<animateTransform attributeName="transform" type="translate" values="{vals}" keyTimes="{kts}" calcMode="spline" '
            f'keySplines="{splines}" dur="{total}s" repeatCount="indefinite"/>{inner}</g></g>')


def blink(dur=1.0):
    return f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="{dur}s" repeatCount="indefinite"/>'


def cycler(d, x, y, font, size, fill, n, dur):
    k = size / font.upem
    uses = []
    for dgt in range(n):
        gid = d.glyph(font, font.gid(str(dgt)))
        vals = ";".join("1" if i == dgt else "0" for i in range(n))
        kt = ";".join(f"{i / n:.4f}" for i in range(n))
        uses.append(f'<use xlink:href="#{gid}" opacity="0"><animate attributeName="opacity" calcMode="discrete" '
                    f'values="{vals}" keyTimes="{kt}" dur="{dur}s" repeatCount="indefinite"/></use>')
    return f'<g transform="translate({f(x)} {f(y)}) scale({k:.5f} {-k:.5f})" fill="{fill}">{"".join(uses)}</g>'


def led(d, x0, y0, cols, rows, pitch, sq, seed, steps=16, step_dur=0.25, lit=INK, peak=ORANGE, dim="#1c1c1a", bias=1.4):
    ybase = y0 + rows * pitch
    off = (pitch - sq) / 2
    pd, pl = d.uid("pd"), d.uid("pl")
    for pid, col in ((pd, dim), (pl, lit)):
        d.defs.append(
            f'<pattern id="{pid}" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse" patternTransform="translate({x0} {y0})">'
            f'<rect x="{f(off)}" y="{f(off)}" width="{sq}" height="{sq}" fill="{col}"/></pattern>'
        )
    rnd = random.Random(seed)
    out = [f'<rect x="{x0}" y="{y0}" width="{cols * pitch}" height="{rows * pitch}" fill="url(#{pd})"/>']
    total = steps * step_dur
    kt = ";".join(f"{i / steps:.4f}" for i in range(steps))
    for c in range(cols):
        envc = 0.3 + 0.7 * (1 - c / cols) ** bias
        lv = []
        for i in range(steps):
            t = i / steps
            m = 0.5 + 0.5 * math.sin(2 * math.pi * t + c * 0.31) * math.cos(2 * math.pi * 3 * t - c * 0.17)
            m = 0.2 + 0.8 * abs(m) + rnd.uniform(-0.12, 0.12)
            lv.append(max(0, min(rows, round(rows * envc * m * 1.15))))
        pk, pks = 0.0, []
        for v in lv + lv:  # run twice so the decay is steady-state across the loop
            pk = max(v, pk - 0.34)
            pks.append(max(1, math.ceil(pk - 0.001)))
        pks = pks[steps:]
        ys = ";".join(str(ybase - v * pitch) for v in lv)
        hs = ";".join(str(v * pitch) for v in lv)
        py = ";".join(f(ybase - p * pitch + off) for p in pks)
        pv = ";".join("1" if p > v else "0" for p, v in zip(pks, lv))  # peak only shows when it floats above the bar
        cx = x0 + c * pitch
        out.append(
            f'<rect x="{cx}" y="{ybase}" width="{pitch}" height="0" fill="url(#{pl})">'
            f'<animate attributeName="y" calcMode="discrete" values="{ys}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/>'
            f'<animate attributeName="height" calcMode="discrete" values="{hs}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/></rect>'
            f'<rect x="{f(cx + off)}" y="{ybase}" width="{sq}" height="{sq}" fill="{peak}">'
            f'<animate attributeName="y" calcMode="discrete" values="{py}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" calcMode="discrete" values="{pv}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/></rect>'
        )
    return "".join(out)


# ═══════════════════════════ HERO ═══════════════════════════
def hero():
    w, h = 1000, 560
    d = Doc(w, h, "Astitva Bandil, developer. Monochrome portfolio banner with a level meter.")
    frame(d, w, h)
    B = d.body

    # ruler
    ruler = []
    for k in range(93):
        x = 40 + k * 10
        ln = 12 if k % 10 == 0 else 7 if k % 5 == 0 else 4
        ruler.append(f"M{x} 34V{34 - ln}")
    B.append(f'<path d="{"".join(ruler)}" stroke="{MID}" stroke-width="1" fill="none"/>')
    B.append(f'<path d="M32 34.5H968" stroke="{LINE}" stroke-width="1"/>')
    for k in range(0, 93, 10):
        B.append(d.t(40 + k * 10 + 3, 20, f"{k * 10:03d}", MONO, 8, DIM, track=0.05))

    # playhead: caret on the ruler + faint line down to the meter
    B.append(
        f'<g><animateTransform attributeName="transform" type="translate" values="40 0;960 0" dur="18s" repeatCount="indefinite"/>'
        f'<path d="M0 34V488" stroke="{ORANGE}" stroke-opacity=".28" stroke-width="1"/>'
        f'<path d="M-4 24H4L0 33Z" fill="{ORANGE}"/></g>'
    )

    # meta row
    for i, c in enumerate(PALETTE):
        B.append(f'<rect x="{32 + i * 11}" y="55" width="7" height="7" fill="{c}"/>')
    B.append(d.t(97, 62, "ASTITVA BANDIL / PORTFOLIO / 2026", MONO, 10, INK, track=0.1))
    B.append(d.t(916, 62, "SESSION", MONO, 10, MID, track=0.12, anchor="end"))
    tx = 968 - 6.6 * 6
    adv = 6.6
    B.append(cycler(d, tx, 62, MONO, 11, INK, 10, 600))
    B.append(d.t(tx + adv, 62, ":", MONO, 11, MID))
    B.append(cycler(d, tx + adv * 2, 62, MONO, 11, INK, 6, 60))
    B.append(cycler(d, tx + adv * 3, 62, MONO, 11, INK, 10, 10))
    B.append(d.t(tx + adv * 4, 62, ".", MONO, 11, MID))
    B.append(cycler(d, tx + adv * 5, 62, MONO, 11, ORANGE, 10, 1))
    B.append(f'<path d="M32 76.5H968" stroke="{LINE}"/>')

    # name
    size, base1, base2 = 176, 226, 372
    t1, w1 = d.text(28, base1, NAME_1, DISPLAY, size, INK, track=0.0)
    t2, w2 = d.text(28, base2, NAME_2, DISPLAY, size, INK, track=0.0)
    dot, wd = d.text(28 + w2 + 4, base2, ".", DISPLAY, size, ORANGE)
    B.append(slide_once(d, t1, 20, base1 - 140, 620, 150, 0.1))
    B.append(slide_once(d, t2 + dot, 20, base2 - 140, 620, 150, 0.3))
    B.append(f'<path d="M640.5 104V372" stroke="{LINE}"/>')

    # spec table
    rows = [("ROLE", "developer", None), ("FOCUS", "audio-reactive web", None), ("ALSO", "vision / ml / llm apps", None),
            ("NOW", "aura v2", ORANGE), ("LANG", "js / py / dart", None), ("STATUS", "building", LIME),
            ("FIND", f"github.com/{HANDLE}", None)]
    for i, (lab, val, dotc) in enumerate(rows):
        y = 104 + i * 32
        begin = 0.7 + i * 0.12
        g = [f'<path d="M660 {y + .5}H968" stroke="{LINE}"/>',
             d.t(660, y + 20, lab, MONO, 10, MID, track=0.14)]
        vx = 740
        if dotc:
            g.append(f'<rect x="740" y="{y + 12}" width="7" height="7" fill="{dotc}">'
                     f'<animate attributeName="opacity" values="1;1;.15;1" keyTimes="0;.6;.8;1" dur="{1.6 if dotc == LIME else 1.0}s" repeatCount="indefinite"/></rect>')
            vx = 754
        g.append(d.t(vx, y + 20, val, MONOM, 12, INK))
        B.append(f'<g opacity="0">{"".join(g)}<animate attributeName="opacity" from="0" to="1" begin="{f(begin)}s" dur=".5s" fill="freeze"/></g>')
    B.append(f'<path d="M660 {104 + 7 * 32 + .5}H968" stroke="{LINE}"/>')

    # level meter
    B.append(d.t(32, 408, "FIG. 00 / LEVEL", MONO, 9, MID, track=0.14))
    B.append(f'<rect x="866" y="400" width="6" height="6" fill="{ORANGE}"/>')
    B.append(d.t(968, 408, "PEAK HOLD", MONO, 9, MID, track=0.14, anchor="end"))
    B.append(led(d, 32, 416, 78, 6, 12, 8, seed=4))
    ticks = []
    for c in range(0, 79, 6):
        ticks.append(f"M{32 + c * 12} 492V{497 if c % 24 else 500}")
    B.append(f'<path d="{"".join(ticks)}" stroke="{DIM}" fill="none"/>')
    for x, s, a in ((32, "20 HZ", "start"), (32 + 24 * 12, "200", "middle"), (32 + 48 * 12, "2K", "middle"), (968, "20 KHZ", "end")):
        B.append(d.t(x, 512, s, MONO, 8, MID, track=0.12, anchor=a))

    # footer strip
    B.append(f'<path d="M32 524.5H968" stroke="{LINE}"/>')
    B.append(d.t(32, 545, "AUDIO-REACTIVE VISUALS / COMPUTER VISION / LLM APPS", MONO, 9, MID, track=0.14))
    B.append(d.t(944, 545, "SCROLL", MONO, 9, INK, track=0.14, anchor="end"))
    B.append(f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 3;0 0" dur="1.6s" repeatCount="indefinite"/>'
             + d.t(950, 545, "↓", MONO, 10, ORANGE) + "</g>")
    d.save("hero.svg")


# ═══════════════════════════ TICKER ═══════════════════════════
def ticker():
    w, h = 1000, 40
    d = Doc(w, h, "Scrolling list: audio-reactive visuals, computer vision, document chatbots")
    d.body.append(f'<rect width="{w}" height="{h}" fill="{BG}"/><path d="M0 .5H{w}M0 {h - .5}H{w}" stroke="{LINE}"/>')
    # one set
    seq, x = [], 0
    for i, item in enumerate(TICKER):
        s, wi = d.text(x, 25, item, MONO, 11, INK, track=0.16)
        seq.append(s)
        x += wi + 22
        c = PALETTE[i % len(PALETTE)]
        seq.append(d.t(x, 26, "×", MONO, 14, c))
        x += 8.4 + 22
    set_w = x
    reps = 2
    while set_w * reps < 912 + set_w:
        reps += 1
    sets = "".join(f'<g transform="translate({f(r * set_w)} 0)">{"".join(seq)}</g>' for r in range(reps))
    d.defs.append(f'<clipPath id="tk"><rect x="52" y="0" width="916" height="{h}"/></clipPath>')
    d.body.append(
        f'<g clip-path="url(#tk)"><g transform="translate(52 0)"><animateTransform attributeName="transform" type="translate" '
        f'from="52 0" to="{f(52 - set_w)} 0" dur="{f(set_w / 38)}s" repeatCount="indefinite"/>{sets}</g></g>'
    )
    d.body.append(f'<rect x="32" y="16" width="8" height="8" fill="{ORANGE}">{blink(1.0)}</rect>')
    d.save("ticker.svg")


# ═══════════════════════ SECTION HEADERS ═══════════════════════
def section(idx, key, label, meta, color):
    w, h = 1000, 44
    d = Doc(w, h, f"Section {idx:02d}: {label}")
    d.body.append(f'<rect width="{w}" height="{h}" fill="{BG}"/>')
    d.body.append(f'<rect x="32" y="19" width="6" height="6" fill="{color}"/>')
    d.body.append(d.t(48, 26, f"({idx:02d})", MONO, 11, MID, track=0.08))
    lt, lw = d.text(100, 31, label, DISPLAY, 26, INK, track=0.06)
    d.body.append(lt)
    x1 = 100 + lw + 18
    d.body.append(f'<path d="M{f(x1)} 22.5H880" stroke="{LINE}"/>')
    d.body.append(
        f'<rect x="{f(x1)}" y="21.5" width="36" height="2" fill="{color}">'
        f'<animate attributeName="x" values="{f(x1)};{880 - 36};{f(x1)}" keyTimes="0;.5;1" calcMode="spline" keySplines=".6 0 .4 1;.6 0 .4 1" dur="6s" repeatCount="indefinite"/></rect>'
    )
    d.body.append(d.t(968, 26, meta, MONO, 10, MID, track=0.14, anchor="end"))
    d.save(f"h-{key}.svg")


# ═══════════════════════════ ABOUT ═══════════════════════════
def about():
    w, h = 1000, 440
    d = Doc(w, h, "About: I make software that reacts to sound, to hands, to documents, to people.")
    frame(d, w, h)
    B = d.body
    B.append(f'<rect x="32" y="39" width="6" height="6" fill="{ORANGE}"/>')
    B.append(d.t(46, 46, "INTRO", MONO, 11, MID, track=0.16))
    hi, hiw = d.text(30, 100, "HI", DISPLAY, 58, INK, track=0.02)
    B.append(hi)
    B.append(d.t(30 + hiw + 2, 100, ".", DISPLAY, 58, ORANGE))
    B.append(f'<path d="M240.5 24V416" stroke="{LINE}"/>')

    # scope
    sx, sy, sw, sh = 32, 292, 176, 84
    B.append(d.t(32, 282, "FIG. 01 / RESPONSE", MONO, 9, MID, track=0.14))
    B.append(f'<rect x="{sx + .5}" y="{sy + .5}" width="{sw}" height="{sh}" fill="none" stroke="{LINE}"/>')
    grid = "".join(f"M{sx + i * 22} {sy}v{sh}" for i in range(1, 8))
    B.append(f'<path d="{grid}M{sx} {sy + sh / 2}h{sw}" stroke="{DIM}" stroke-opacity=".5" stroke-dasharray="2 3" fill="none"/>')
    frames, cy = 10, sy + sh / 2
    trace, dots = [], []
    for k in range(frames + 1):
        ph = -2 * math.pi * k / frames
        pts = []
        for x in range(0, sw + 1, 2):
            env = math.sin(math.pi * x / sw) ** 1.2
            y = cy + 30 * env * (0.62 * math.sin(2 * math.pi * x / 66 + ph) + 0.38 * math.sin(2 * math.pi * x / 24 + 2 * ph))
            pts.append(f"{sx + x},{f(y)}")
        trace.append("M" + " L".join(pts))
        xd = 130
        env = math.sin(math.pi * xd / sw) ** 1.2
        dots.append(f(cy + 30 * env * (0.62 * math.sin(2 * math.pi * xd / 66 + ph) + 0.38 * math.sin(2 * math.pi * xd / 24 + 2 * ph))))
    B.append(f'<path d="{trace[0]}" fill="none" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round">'
             f'<animate attributeName="d" values="{";".join(trace)}" dur="3.4s" repeatCount="indefinite"/></path>')
    B.append(f'<rect x="{sx + 127}" y="{f(cy)}" width="6" height="6" fill="{ORANGE}" transform="translate(0 -3)">'
             f'<animate attributeName="y" values="{";".join(dots)}" dur="3.4s" repeatCount="indefinite"/></rect>')

    # statement (serif)
    sz, total = 56, 16.0
    cx = 272
    def run(parts, y):
        out, x = [], cx
        for txt, font, col in parts:
            s, wi = d.text(x, y, txt, font, sz, col)
            out.append(s)
            x += wi
        return "".join(out), x
    l1, _ = run([("I make software that", SERIF, INK)], 124)
    l2, _ = run([("reacts", SERIFI, INK), (" — to ", SERIF, INK), ("sound", SERIFI, ORANGE), (", to ", SERIF, INK),
                 ("hands", SERIFI, LIME), (",", SERIF, INK)], 188)
    l3, x3 = run([("to ", SERIF, INK), ("documents", SERIFI, BLUE), (", to ", SERIF, INK), ("people", SERIFI, PINK), (".", SERIF, INK)], 252)
    B.append(slide_loop(d, l1, cx - 4, 70, 700, 70, 0.2, total, 13.0))
    B.append(slide_loop(d, l2, cx - 4, 134, 700, 70, 0.45, total, 13.0))
    B.append(slide_loop(d, l3, cx - 4, 198, 700, 70, 0.7, total, 13.0))
    B.append(f'<rect x="{f(x3 + 8)}" y="218" width="20" height="40" fill="{ORANGE}">{blink(0.9)}</rect>')

    # facts
    B.append(f'<path d="M272 286.5H968" stroke="{LINE}"/>')
    cols = [(272, "DISCIPLINE", ["creative coding", "computer vision", "llm apps"]),
            (512, "CURRENTLY", ["aura v2:", "audio-reactive visuals", "in the browser"]),
            (752, "ALSO SHIPPED", ["handsign, graphnotes,", "noesis, adgen-erp,", "ceo_clone"])]
    for x, lab, ls in cols:
        B.append(d.t(x, 310, lab, MONO, 9, MID, track=0.16))
        for i, s in enumerate(ls):
            B.append(d.t(x, 336 + i * 18, s, MONO, 12, INK))
    B.append(d.t(968, 414, "02 / 05", MONO, 9, DIM, track=0.14, anchor="end"))
    d.save("about.svg")


# ═══════════════════════ PROJECT PLATE ARTWORK ═══════════════════════
def art_aura(d, a):
    rnd = random.Random(3)
    o = [f'<path d="M-200 0H-84M84 0H200" stroke="{DIM}" stroke-dasharray="2 3"/>']
    for i in range(-200, -83, 16):
        o.append(f'<path d="M{i} -3V3" stroke="{DIM}"/>')
    for i in range(100, 201, 16):
        o.append(f'<path d="M{i} -3V3" stroke="{DIM}"/>')
    n = 64
    for i in range(n):
        ang = 360 / n * i
        vals = ";".join(f"1 {rnd.uniform(.12, 1):.2f}" for _ in range(6))
        vals += ";" + vals.split(";")[0]
        o.append(f'<g transform="rotate({f(ang)}) translate(0 -42)"><rect x="-.7" y="-28" width="1.4" height="28" fill="{INK}">'
                 f'<animateTransform attributeName="transform" type="scale" values="{vals}" dur="{f(rnd.uniform(.8, 1.6))}s" repeatCount="indefinite"/></rect></g>')
    o.append(f'<circle r="38" fill="none" stroke="{DIM}"/><circle r="24" fill="none" stroke="{INK}" stroke-width="1.2"/>')
    o.append(f'<path d="M-8 0H8M0 -8V8" stroke="{INK}"/>')
    o.append(f'<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="6s" repeatCount="indefinite"/>'
             f'<path d="M0 0V-38" stroke="{a}" stroke-width="1.4"/><rect x="-3" y="-41" width="6" height="6" fill="{a}"/></g>')
    return "".join(o)


def art_hand(d, a):
    J = {"w": (0, 55), "t1": (-20, 40), "t2": (-34, 26), "t3": (-46, 12), "t4": (-54, 0),
         "i1": (-18, 8), "i2": (-20, -14), "i3": (-21, -30), "i4": (-22, -44),
         "m1": (-4, 4), "m2": (-4, -20), "m3": (-4, -38), "m4": (-4, -54),
         "r1": (10, 8), "r2": (12, -14), "r3": (13, -30), "r4": (14, -44),
         "p1": (23, 16), "p2": (27, -2), "p3": (29, -14), "p4": (30, -26)}
    chains = [["w", "t1", "t2", "t3", "t4"], ["w", "i1", "i2", "i3", "i4"], ["m1", "m2", "m3", "m4"],
              ["r1", "r2", "r3", "r4"], ["w", "p1", "p2", "p3", "p4"], ["i1", "m1", "r1", "p1"], ["t1", "i1"]]
    o = ['<g transform="translate(10 4) scale(.98)">']
    o.append('<g><animateTransform attributeName="transform" type="rotate" values="-2 0 55;2 0 55;-2 0 55" dur="5s" repeatCount="indefinite"/>')
    for ch in chains:
        o.append(f'<polyline points="{" ".join(f"{J[k][0]},{J[k][1]}" for k in ch)}" fill="none" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round" stroke-linecap="round"/>')
    for k, (x, y) in J.items():
        if k.endswith("4"):
            o.append(f'<rect x="{x - 2.5}" y="{y - 2.5}" width="5" height="5" fill="{a}"/>')
        else:
            o.append(f'<circle cx="{x}" cy="{y}" r="2.4" fill="{BG}" stroke="{INK}" stroke-width="1"/>')
    o.append("</g></g>")
    bx0, by0, bx1, by1 = -66, -66, 76, 70
    o.append(f'<path d="M{bx0} {by0 + 12}V{by0}H{bx0 + 12} M{bx1 - 12} {by0}H{bx1}V{by0 + 12} M{bx1} {by1 - 12}V{by1}H{bx1 - 12} M{bx0 + 12} {by1}H{bx0}V{by1 - 12}" stroke="{MID}" fill="none"/>')
    o.append(f'<rect x="{bx0}" y="{by0}" width="{bx1 - bx0}" height="1" fill="{a}"><animate attributeName="y" values="{by0};{by1};{by0}" dur="3.2s" repeatCount="indefinite"/></rect>')
    o.append(d.t(bx0, by0 - 4, "HAND / 0.98", MONO, 8, a, track=0.14))
    o.append(f'<path d="M-200 0H{bx0 - 14}M{bx1 + 14} 0H200" stroke="{DIM}" stroke-dasharray="2 3"/>')
    return "".join(o)


def art_graph(d, a):
    nodes = [(0, 0), (-130, -40), (-70, 50), (-60, -55), (80, -45), (130, 30), (60, 55), (170, -20), (-175, 20)]
    edges = [(0, 3), (0, 2), (0, 4), (0, 6), (3, 1), (2, 1), (2, 8), (1, 8), (4, 7), (5, 7), (6, 5), (0, 5)]
    rnd = random.Random(9)
    K, dur = 6, 8
    series = []
    for j, (x, y) in enumerate(nodes):
        ph = rnd.uniform(0, 2 * math.pi)
        ax, ay = (2, 2) if j == 0 else (rnd.uniform(3, 6), rnd.uniform(3, 6))
        series.append(([x + ax * math.cos(2 * math.pi * k / K + ph) for k in range(K + 1)],
                       [y + ay * math.sin(2 * math.pi * k / K + ph) for k in range(K + 1)]))
    V = lambda arr: ";".join(f(v) for v in arr)
    o = []
    for p, q in edges:
        o.append(f'<line x1="{nodes[p][0]}" y1="{nodes[p][1]}" x2="{nodes[q][0]}" y2="{nodes[q][1]}" stroke="{MID}" stroke-width="1">'
                 f'<animate attributeName="x1" values="{V(series[p][0])}" dur="{dur}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="y1" values="{V(series[p][1])}" dur="{dur}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="x2" values="{V(series[q][0])}" dur="{dur}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="y2" values="{V(series[q][1])}" dur="{dur}s" repeatCount="indefinite"/></line>')
    for i, n in enumerate((1, 4, 5, 8)):
        o.append(f'<rect width="4" height="4" x="-2" y="-2" fill="{INK}"><animate attributeName="x" values="{nodes[0][0] - 2};{nodes[n][0] - 2}" dur="2.6s" begin="-{i * .65}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="y" values="{nodes[0][1] - 2};{nodes[n][1] - 2}" dur="2.6s" begin="-{i * .65}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.15;.85;1" dur="2.6s" begin="-{i * .65}s" repeatCount="indefinite"/></rect>')
    for j, (xs, ys) in enumerate(series):
        if j == 0:
            o.append(f'<circle r="7" fill="{a}"><animate attributeName="cx" values="{V(xs)}" dur="{dur}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="cy" values="{V(ys)}" dur="{dur}s" repeatCount="indefinite"/></circle>')
        else:
            o.append(f'<circle r="4" fill="{BG}" stroke="{INK}" stroke-width="1.2"><animate attributeName="cx" values="{V(xs)}" dur="{dur}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="cy" values="{V(ys)}" dur="{dur}s" repeatCount="indefinite"/></circle>')
    for b in (0, 1.4):
        o.append(f'<circle r="7" fill="none" stroke="{a}"><animate attributeName="r" values="7;30" dur="2.8s" begin="{b}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values=".8;0" dur="2.8s" begin="{b}s" repeatCount="indefinite"/></circle>')
    return "".join(o)


def art_noesis(d, a):
    o = [f'<path d="M-170 -52h42l18 18v76h-60z M-128 -52v18h18" fill="none" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round"/>']
    for i, wd in enumerate([38, 44, 30, 42, 34, 40]):
        o.append(f'<rect x="-160" y="{-24 + i * 11}" width="{wd}" height="3" fill="{DIM}"/>')
    o.append(f'<rect x="-163" y="-27" width="48" height="9" fill="{a}" fill-opacity=".85"><animate attributeName="y" calcMode="discrete" values="-27;-16;-5;6;17;-16;28" dur="6.3s" repeatCount="indefinite"/></rect>')
    o.append(f'<path d="M-104 -6H-38" stroke="{MID}" stroke-dasharray="3 3"/><rect x="-4" y="-4" width="8" height="8" fill="{a}"><animate attributeName="x" values="-104;-40" dur="1.8s" repeatCount="indefinite"/><animate attributeName="y" values="-10;-10" dur="1.8s" repeatCount="indefinite"/></rect>')
    o.append(f'<rect x="-30.5" y="-52.5" width="100" height="26" fill="none" stroke="{INK}"/><rect x="-20" y="-44" width="46" height="3" fill="{DIM}"/><rect x="-20" y="-36" width="28" height="3" fill="{DIM}"/>')
    o.append(f'<rect x="-30.5" y="-14.5" width="170" height="62" fill="none" stroke="{a}"/>')
    for i, wd in enumerate([140, 150, 96]):
        wv, wt = kf([(0, 0), (1.0 + i * 1.0, 0), (2.0 + i * 1.0, wd), (5.6, wd), (5.8, 0), (6.5, 0)], 6.5)
        o.append(f'<rect x="-20" y="{-4 + i * 14}" width="0" height="3" fill="{INK}"><animate attributeName="width" values="{wv}" keyTimes="{wt}" dur="6.5s" repeatCount="indefinite"/></rect>')
    for i in range(3):
        o.append(f'<rect x="{-30 + i * 10}" y="58" width="5" height="5" fill="{a}"><animate attributeName="opacity" values="1;.2;1;1" keyTimes="0;.3;.6;1" dur="1.2s" begin="{i * .2}s" repeatCount="indefinite"/></rect>')
    return "".join(o)


def art_ceo(d, a):
    bust = '<circle cx="0" cy="-30" r="18"/><path d="M-40 42Q-40 -2 0 -2Q40 -2 40 42Z"/>'
    d.defs.append(f'<clipPath id="bustclip"><g transform="translate(-80 0)">{bust}</g></clipPath>')
    o = []
    o.append(f'<g transform="translate(-80 0)" fill="none" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round">{bust}</g>')
    o.append('<g clip-path="url(#bustclip)">')
    for i in range(-2, 8):
        o.append(f'<path d="M-130 {i * 14}H-30" stroke="{MID}" stroke-width="1" stroke-opacity=".7"><animateTransform attributeName="transform" type="translate" values="0 0;0 -14" dur="1.4s" repeatCount="indefinite"/></path>')
    o.append("</g>")
    o.append(f'<g fill="none" stroke="{a}" stroke-width="1.2" stroke-dasharray="3 3" stroke-linejoin="round">'
             f'<g transform="translate(80 0)">{bust}'
             f'<animateTransform attributeName="transform" type="translate" values="80 0;80 0;86 -2;74 1;80 0;80 0" keyTimes="0;.72;.76;.8;.84;1" dur="3.4s" repeatCount="indefinite"/></g></g>')
    o.append(f'<path d="M-34 6H34" stroke="{MID}" stroke-dasharray="2 3"/><rect x="-3" y="3" width="6" height="6" fill="{a}"><animate attributeName="x" values="-34;28" dur="1.6s" repeatCount="indefinite"/></rect>')
    o.append(d.t(-80, 64, "ORIGINAL", MONO, 8, MID, track=0.16, anchor="middle"))
    o.append(d.t(80, 64, "CLONE", MONO, 8, a, track=0.16, anchor="middle"))
    return "".join(o)


def art_erp(d, a):
    o = [f'<path d="M-150 -62V56H160" fill="none" stroke="{MID}"/>']
    for gy in (-30, 0, 28):
        o.append(f'<path d="M-150 {gy}H160" stroke="{DIM}" stroke-dasharray="2 4"/>')
    for gy, s in ((-62, "100"), (-3, "50"), (56, "0")):
        o.append(d.t(-158, gy + 3, s, MONO, 8, DIM, anchor="end"))
    hs = [26, 40, 34, 56, 48, 70, 62, 84, 76]
    for i, hh in enumerate(hs):
        x = -138 + i * 31
        wv, wt = kf([(0, "1 0"), (0.18 * i, "1 0"), (0.18 * i + 0.9, "1 1"), (5.2, "1 1"), (5.8, "1 0"), (6.2, "1 0")], 6.2)
        o.append(f'<g transform="translate({x} 56)"><g><animateTransform attributeName="transform" type="scale" values="{wv}" keyTimes="{wt}" dur="6.2s" repeatCount="indefinite"/>'
                 f'<rect x=".5" y="{-hh + .5}" width="19" height="{hh - 1}" fill="{INK}" fill-opacity=".12" stroke="{INK}"/></g></g>')
    pts = [(-128, 20), (-97, 8), (-66, 14), (-35, -6), (-4, 0), (27, -22), (58, -14), (89, -40), (120, -52)]
    dpath = "M" + " L".join(f"{x},{y}" for x, y in pts)
    o.append(f'<path d="{dpath}" pathLength="1" fill="none" stroke="{a}" stroke-width="1.6" stroke-linejoin="round" stroke-dasharray="1" stroke-dashoffset="1">'
             f'<animate attributeName="stroke-dashoffset" values="1;0;0;1" keyTimes="0;.4;.9;1" dur="6.2s" repeatCount="indefinite"/></path>')
    o.append(f'<rect x="{pts[-1][0] - 3}" y="{pts[-1][1] - 3}" width="6" height="6" fill="{a}"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;.36;.4;.9;1" dur="6.2s" repeatCount="indefinite"/></rect>')
    o.append(f'<path d="M172 -46H184M178 -52V-40" stroke="{a}" stroke-width="2"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path>')
    return "".join(o)


ARTS = {"aura": art_aura, "handsign": art_hand, "graphnotes": art_graph, "noesis": art_noesis, "ceo_clone": art_ceo, "adgen-erp": art_erp}


def plate(i, key, repo, name, l1, l2, lang, accent):
    w, h = 480, 320
    a = ACC[accent]
    d = Doc(w, h, f"{name.lower()} repository: {l1} {l2}")
    frame(d, w, h, ticks=False)
    B = d.body
    B.append(f'<rect x="20" y="0" width="28" height="3" fill="{a}"/>')
    B.append(d.t(20, 26, f"{i + 1:02d}", MONO, 10, MID, track=0.14))
    B.append(d.t(460, 26, lang, MONO, 10, INK, track=0.14, anchor="end"))
    B.append(f'<rect x="{460 - d.measure(lang, MONO, 10, 0.14) - 14}" y="19" width="6" height="6" fill="{a}"/>')
    B.append(f'<path d="M0 38.5H{w}M0 204.5H{w}" stroke="{LINE}"/>')
    for px, py in ((20, 50), (460, 50), (20, 194), (460, 194)):
        B.append(plus(px, py, 3))
    B.append(f'<g transform="translate(240 122)">{ARTS[key](d, a)}</g>')
    nsz = min(58, 58 * 262 / d.measure(name, DISPLAY, 58, 0.01))  # long names shrink so they never touch the repo text
    B.append(d.t(20, 258, name, DISPLAY, nsz, INK, track=0.01))
    B.append(d.t(20, 282, l1, MONO, 11, MID))
    B.append(d.t(20, 298, l2, MONO, 11, MID))
    B.append(d.t(460, 228, "REPO", MONO, 8, DIM, track=0.18, anchor="end"))
    B.append(d.t(460, 244, repo, MONO, 10, INK, anchor="end"))
    B.append(d.t(426, 296, "OPEN", MONO, 10, a, track=0.16, anchor="end"))
    B.append(f'<g><animateTransform attributeName="transform" type="translate" values="0 0;3 0;0 0" dur="1.5s" repeatCount="indefinite"/>'
             f'<path d="M434 292H458M452 287L458 292L452 297" stroke="{a}" fill="none" stroke-width="1.4"/></g>')
    d.save(f"plate-{key}.svg")


# ═══════════════════════════ STACK ═══════════════════════════
def stack():
    cw, ch, x0, y0 = 156, 120, 32, 20
    w, h = 1000, y0 + 2 * ch + 24
    d = Doc(w, h, "Technology stack as a periodic table")
    d.body.append(f'<rect width="{w}" height="{h}" fill="{BG}"/>')
    B = d.body
    n = len(STACK)
    order = [0, 7, 3, 10, 5, 1, 8, 4, 11, 2, 9, 6]
    slot_of = {cell: s for s, cell in enumerate(order)}
    step = 1.15
    total = step * n
    kt = ";".join(f"{i / n:.4f}" for i in range(n))
    def hl(cell, on, off, attr):
        vals = ";".join(on if slot_of[cell] == s else off for s in range(n))
        return f'<animate attributeName="{attr}" calcMode="discrete" values="{vals}" keyTimes="{kt}" dur="{f(total)}s" repeatCount="indefinite"/>'
    for i, (sym, nm, kind) in enumerate(STACK):
        r, c = divmod(i, 6)
        x, y = x0 + c * cw, y0 + r * ch
        B.append(f'<rect x="{x + 1}" y="{y + 1}" width="{cw - 1}" height="{ch - 1}" fill="{INK}" opacity="0">{hl(i, "1", "0", "opacity")}</rect>')
        B.append(f'<g>{d.t(x + 12, y + 20, f"{i + 1:02d}", MONO, 9, MID, track=0.14)}'.replace('<g transform', '<g transform', 1))
        B[-1] = f'<g fill="{MID}">{hl(i, "#55544f", MID, "fill")}' + d.t(x + 12, y + 20, f"{i + 1:02d}", MONO, 9, "inherit", track=0.14) + "</g>"
        B.append(f'<rect x="{x + cw - 18}" y="{y + 13}" width="6" height="6" fill="{PALETTE[i % 5]}"/>')
        B.append(f'<g fill="{INK}">{hl(i, BG, INK, "fill")}' + d.t(x + 10, y + 82, sym, DISPLAY, 66, "inherit") + "</g>")
        B.append(f'<g fill="{INK}">{hl(i, BG, INK, "fill")}' + d.t(x + 12, y + 102, nm, MONOM, 11, "inherit") + "</g>")
        B.append(f'<g fill="{MID}">{hl(i, "#55544f", MID, "fill")}' + d.t(x + 12, y + 114, kind, MONO, 8, "inherit", track=0.16) + "</g>")
    # grid lines + intersection marks
    gl = []
    for c in range(7):
        gl.append(f"M{x0 + c * cw + .5} {y0}V{y0 + 2 * ch}")
    for r in range(3):
        gl.append(f"M{x0} {y0 + r * ch + .5}H{x0 + 6 * cw}")
    B.append(f'<path d="{"".join(gl)}" stroke="{LINE}" fill="none"/>')
    for r in range(3):
        for c in range(7):
            B.append(plus(x0 + c * cw + .5, y0 + r * ch + .5, 4, MID))
    B.append(d.t(968, h - 6, "03 / 05", MONO, 9, DIM, track=0.14, anchor="end"))
    B.append(d.t(32, h - 6, "ELEMENTS OF MY STACK, SCANNED ONE AT A TIME", MONO, 8, DIM, track=0.16))
    d.save("stack.svg")


# ═══════════════════════════ FOOTER ═══════════════════════════
def footer():
    w, h = 1000, 312
    d = Doc(w, h, "Keep the volume up. Hand-built SVG, no JavaScript, no widgets.")
    frame(d, w, h)
    B = d.body
    B.append(f'<rect x="32" y="29" width="6" height="6" fill="{ORANGE}"/>')
    B.append(d.t(46, 36, "(END)", MONO, 11, MID, track=0.08))
    B.append(d.t(968, 36, "05 / 05", MONO, 9, DIM, track=0.14, anchor="end"))
    B.append(f'<path d="M32 50.5H968" stroke="{LINE}"/>')
    sz = 118
    t1, w1 = d.text(28, 166, "KEEP THE", DISPLAY, sz, INK)
    t2, w2 = d.text(28, 282, "VOLUME UP", DISPLAY, sz, INK)
    dt, _ = d.text(28 + w2 + 4, 282, ".", DISPLAY, sz, ORANGE)
    B.append(t1)
    B.append(t2)
    B.append(f'<g>{dt}{blink(1.1)}</g>')
    B.append(led(d, 728, 70, 20, 3, 12, 8, seed=21, bias=0.6))
    B.append(f'<path d="M728 118.5H968" stroke="{LINE}"/>')
    lines = [("(C) 2026 ASTITVA BANDIL", INK), (f"GITHUB.COM/{HANDLE.upper()}", MID), ("HAND-BUILT SVG / 0 JS / 0 WIDGETS", MID),
             ("BEST WITH THE SOUND ON", MID)]
    for i, (s, c) in enumerate(lines):
        B.append(d.t(728, 240 + i * 14, s, MONO, 9, c, track=0.12))
    d.save("footer.svg")


# ═══════════════════════════ RUN ═══════════════════════════
if __name__ == "__main__":
    print(f"writing to {OUT}")
    hero()
    ticker()
    section(1, "about", "ABOUT", "WHO / WHAT", ORANGE)
    about()
    section(2, "projects", "PROJECTS", f"{len(PLATES):02d} ITEMS", LIME)
    for i, p in enumerate(PLATES):
        plate(i, *p)
    section(3, "stack", "STACK", f"{len(STACK):02d} ELEMENTS", PINK)
    stack()
    section(4, "activity", "ACTIVITY", "LAST 12 MONTHS", BLUE)
    footer()
    print("done")
