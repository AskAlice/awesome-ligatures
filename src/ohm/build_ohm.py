"""Ohm: type a circuit as text and the font draws the schematic.

  [r 10k]   a part lying on the wire, its value above      {r 10k}   the same part standing, wired up and down
  [npn<]    mirrored left to right                         [op^]     turned upside down
  --        wire          |   wire up and down             .  '      corners and tees, going down or up
  +  *      joined wires  -|- wires crossing, not joined   o--       terminal

     .====NE555====.        a box: "=" edges with an optional title, "!" walls, pin names inside, pin numbers outside.
  --2!TRIG      DIS!7--     "~" draws a bar over a name, "o" at a wall a bubble, ">" or "<" at a wall a clock mark,
     '======+======'        "+" in an edge a pin leaving up or down

Every token stays exactly as wide as its text, so things on different lines keep their columns and join up.
Reading (GSUB): boxes first, so a pin called D[d] or V- stays a name: "!" and corners are judged by what is outside them, paired
along the line, then names hug their wall. Then parts: "[name]" or "[name " becomes a key glyph -> the key counts the value's
characters up to "]" and turns into the drawing (or back into text) -> the value shrinks -> "]" pads out the width -> wires, then
corners, look at their neighbours.
"""
import json, os, shutil, sys
sys.path[:0] = ['src/ohm', 'src/ember', 'src']
import pathops
from fontTools import subset
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.otlLib import builder as otl
from build_ember import chain, fetch, lookup, multi, single, solid
from common import poly, stroke_path, tt
from symbols import *
from symbols import W, ROW

MID, RAD, E = 600, 62, ROW / 2                          # height of a wire, half its thickness, half a line
SMALL, SW, KMAX = .42, 504, 10                          # value text: scale, advance, longest
BASE = dict(up=1390, dn=-660, hi=880, **{'in': 311})    # baselines of values above and below a part, above a wire, and beside a part
VALUE = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,%+-/:_=#&~*°Ωµ'
WIDEST = 26                                             # cells in a part: coordinates end at 32767
NAME, NW, NMAX, UMAX = .5, 600, 24, 26                  # pin names: scale, advance, longest that hugs its wall, steps it can move
INSIDE = ''.join(map(chr, range(34, 127))) + '°Ωµ−'     # what a name in a box may hold: all but "!"
TITLESIZE = .8
SUFFIX = {'': (0, 0), '<': (1, 0), '^': (0, 1), '<^': (1, 1), '^<': (1, 1)}


def reverse(gid, back, m, ahead):
    s = ot.ReverseChainSingleSubst(); s.Format = 1; c = lambda q: [otl.buildCoverage(x, gid) for x in q]; order = sorted(m, key=gid.get)
    s.Coverage, s.BacktrackCoverage, s.LookAheadCoverage, s.Substitute = otl.buildCoverage(order, gid), c(back), c(ahead), [m[g] for g in order]
    s.BacktrackGlyphCount, s.LookAheadGlyphCount, s.GlyphCount = len(back), len(ahead), len(order); return s


def build():
    fetch(); f = TTFont('vendor/FiraCodeNerdFont-Regular.ttf')
    o = subset.Options(); o.layout_features = []; o.drop_tables += ['GSUB', 'GPOS', 'GDEF', 'PfEd', 'FFTM']; o.hinting = False; o.notdef_outline = True; o.name_IDs = ['*']; o.glyph_names = True
    s = subset.Subsetter(o); s.populate(unicodes=[*range(32, 127), *range(0xA0, 0x180), 0x3A9, 0x3BC, 0x3C0, 0x2126, 0x2212, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026]); s.subset(f)
    cm = f.getBestCmap(); gl, hm = f['glyf'], f['hmtx']; order = list(f.getGlyphOrder()); gs = f.getGlyphSet(); base = dict(cm); typedglyphs = set(order)
    for t in f['cmap'].tables:
        if t.isUnicode(): t.cmap[0xA0], t.cmap[0x3BC] = cm[32], cm[0xB5]
    CH = {c: base[ord(c)] for c in map(chr, range(32, 127))}; ch = lambda c: base[ord(c)]

    def add(n, adv, g):
        assert adv >= 0, (n, adv)
        if n not in gl.glyphs: order.append(n); gl.glyphs[n] = g; g.recalcBounds(gl)
        hm.metrics[n] = (round(adv), getattr(g, 'xMin', 0) if g.numberOfContours else 0); return n
    def letter(s, k, dx=0, dy=0):                       # one character, scaled, as an outline
        q = pathops.Path(); gs[ch(s)].draw(q.getPen(glyphSet=gs)); q.simplify(fix_winding=True); return tt(q, k, dx, dy)
    def text(s, x, y, k):                               # a word, or a waveform, centred on x,y
        if s in WAVE: return stroke_path([poly([(x + k * u, y + k * v) for u, v in w]) for w in WAVE[s]], RAD * .85)
        p = pathops.Path(); [gs[ch(c)].draw(TransformPen(p.getPen(glyphSet=gs), (1, 0, 0, 1, W * i * .96, 0))) for i, c in enumerate(s)]
        a, b, c, d = p.bounds; q = pathops.Path(); p.draw(TransformPen(q.getPen(), (k, 0, 0, k, x - k * (a + c) / 2, y - k * (b + d) / 2))); return q
    def ink(body, txt=(), turn=0, fx=0, fy=0):          # stand the part up first, then flip it as seen on the page; text only moves
        out = pathops.Path(); put = lambda x, y: ((-1) ** fx * (y if turn else x), (-1) ** fy * (-x if turn else y))
        for full, s in body: out = pathops.op(out, solid(s) if full else stroke_path([s], RAD), pathops.PathOp.UNION)
        if turn or fx or fy: q = pathops.Path(); a, b = put(1, 0); c, d = put(0, 1); out.draw(TransformPen(q.getPen(), (a, b, c, d, 0, 0))); q.simplify(fix_winding=True); out = q
        for s, x, y, k in txt:
            u, v = put(x, y)
            if turn and s in ('-t°', '+t°', 'U'): a, _, c, _ = text(s, 0, 0, k).bounds; u = (520 + (c - a) / 2) * (1 if u > 0 else -1)      # clear of the body it stands beside
            out = pathops.op(out, text(s, u, v, k), pathops.PathOp.UNION)
        out.simplify(fix_winding=True); return out
    def piece(n, *a, **k): return n if n in gl.glyphs else add(n, 0, tt(ink(*a, **k)))
    def wire(n, up=0): return piece(f'{"up" if up else "to"}:{round(n)}', [line((0, 0), (0, n) if up else (n, 0))])
    def glyph(n, adv, *parts):                          # parts: (glyph, x, y)
        if n in gl.glyphs: return n
        if not parts: return add(n, adv, Glyph())
        p = TTGlyphPen({q[0]: None for q in parts}); [p.addComponent(g, (1, 0, 0, 1, round(x), round(y))) for g, x, y in parts]; g = p.glyph(dropImpliedOnCurves=False); g.components[0].flags |= 0x400; return add(n, adv, g)
    def flat(a, b):                                     # do two drawings look the same?
        q = pathops.op(a, b, pathops.PathOp.XOR); q.simplify(); return abs(q.area) < .01 * abs(a.area)

    # ---- glyphs for every part, by width T, column mid and value length n
    mini = {}
    for w in ('in', 'up', 'dn', 'hi'): mini[w] = {ch(c): add('in.' + ch(c), SW, letter(c, SMALL, 0, BASE['in'])) if w == 'in' else glyph(f'{w}.{ch(c)}', SW, ('in.' + ch(c), 0, BASE[w] - BASE['in'])) for c in VALUE}
    S, iec, seen = {}, {}, {}                           # S: glyph -> dict(k, rest, look, left, right, one)
    def canon(k, stand, fx, fy):                        # drop flips that change nothing
        kind = KIND[k]
        if kind == 'gate': return fx, 0
        if kind != 'two' or not (fx or fy): return fx, fy
        q = (k, stand, fx, fy)
        if q not in seen:
            b, body, txt = TWO[k]; draw = lambda *a: ink(body, txt, stand, *a); me = draw(fx, fy); seen[q] = next((v for v in ((0, 0), (1, 0), (0, 1)) if v != (fx, fy) and (k not in TAP or v[1 - stand] == q[3 - stand]) and sum(v) <= fx + fy and flat(draw(*v), me)), (fx, fy))
        return seen[q]
    def part(k, m, short, n, stand, fx=0, fy=0):        # m: letters typed, short: without < and ^
        fx, fy = canon(k, stand, fx, fy); T = (m + 2 + (n + 1 if n else 0)) * W; kind = KIND[k]; col = ((short + 2) // 2 + .5) * W
        mid = W / 2 if stand else col if kind in ('side', 'op', 'bridge') or k in TAP else T / 2; F = f'{"<" * fx}{"^" * fy}'; V = ':v' if stand else ''
        name = f's:{k}:{T // W}:{round(mid)}:{n}{V}{F}'; look, start, left, right, alt, size = 'up', mid - SW * n / 2, 1, 1, None, SW * n
        if name in S: return name
        if kind == 'two':
            b, body, txt = TWO[k]; at = lambda pre, bd, tx: (piece(f'{pre}:{k}{V}{F}', bd, tx, turn=stand, fx=fx, fy=fy), mid, MID)
            if stand:
                frame = [(wire(E - b, 1), mid, MID + b), (wire(E - b, 1), mid, MID - E)]; look, left, right = 'in', 0, 0; start = {'led': 1580, 'photo': 1700, 'ldr': 1700, 'solar': 1780}.get(k, 1430 if b == 576 else 1330) if not fx else {'ntc': 2400, 'ptc': 2400, 'mov': 1720}.get(k, 1430 if b == 576 else 1330)
                if k in TAP:
                    left, right = 1 - fx, fx
                    if fx: frame.append((wire(T - W), W, MID)); look, start = 'hi', 1400
            else:
                frame = [(wire(mid - b), 0, MID), (wire(T - mid - b), mid + b, MID)]
                if k in TAP: frame.append((wire(E - 600, 1), mid, MID + 600 if fy else MID - E))
                if fy == (k in TAP or k not in BELOW) and (k in TAP or k in BELOW): look = 'dn'
                if fy and k in ('ntc', 'ptc', 'mov'): look = 'dn'
            parts = [at('B', body, txt), *frame]
            if k in RES: alt = [at('E', IEC + RES[k][0], RES[k][1]), *frame]
        elif kind == 'one':
            up, body = ONE[k]; parts = [(piece('B:' + k, body), mid, MID)]
            if stand: lift = 450 if up < 0 else -450; look, start, left, right = 'in', 1330, 0, 0; parts = [(piece('B:' + k, body), mid, MID + lift), (wire(E - 450, 1), mid, MID + 450 if up < 0 else MID - E)]
        elif kind == 'side':
            b, body, free = SIDE[k]; parts = [(piece(f'B:{k}{F}', body, fx=fx, fy=fy), mid, MID)]; look, start, left, right = 'in', mid + free, 1 - fx, fx
            if k in NOBASE: left = right = 0; start = mid + (b + 150 if fx else free)
            elif fx: parts.append((wire(T - mid - b), mid + b, MID)); look, start = 'hi', mid + b + 150
            else: parts.append((wire(mid - b), 0, MID))
        elif kind in ('gate', 'op'):
            e, r, body, txt = (GATE | OP)[k]; lim = 3 if k in ('ota', 'or', 'nor', 'xor', 'xnor') else 4; look, start = 'in', mid + (-1) ** fx * (-200 if kind == 'op' else 120 if lim == 3 else 0) - size / 2; left, right = fx, 1 - fx; far = n > lim
            if far: look, start = ('in', mid + (1500 if e > -1350 else 100 - e)) if fx else ('in', mid + 1550) if k == 'fda' else ('hi', mid + r + 150) if kind == 'gate' else ('up', mid + 420)
            if k == 'schmitt': txt = txt + [('loop', -480, 640, 200) if n and not far else ('loop', -330, 0, 300)]
            parts = [(piece(f'B:{k}{F}{":l" if k == "schmitt" and n and not far else ""}', body, txt, fx=fx, fy=fy), mid, MID)]; run = (T - mid if fx else mid) + e
            pin = lambda y, s=1: line(*[(s * u, v) for u, v in ((0, y * ROW), (min(330, run / 2), y * ROW), (min(330, run / 2), y * 800), (run, y * 800))])
            parts.append((piece(f'P:{round(run)}{"<" * fx}', [pin(y, -1 if fx else 1) for y in (1, -1)]), T if fx else 0, MID))
            if k == 'fda': out = (mid if fx else T - mid); left = right = 0; parts.append((piece(f'O:{round(out)}{"<" * fx}', [line((219, y * 700), (800, y * 700), (800, y * ROW), (out, y * ROW)) for y in (1, -1)], fx=fx), mid, MID))
            else: parts.append((wire(mid - r), 0, MID) if fx else (wire(T - mid - r), mid + r, MID))
            if k == 'oprail': parts.append((piece('B:rail', RAIL), mid, MID))
            if k == 'ota': parts.append((piece('B:bias' + '<' * fx, BIAS, fx=fx), mid, MID))
        elif kind == 'quad':
            xl, xr, body, free, top = QUAD[k]; look, start, left, right = 'in', mid + free, 0, 0; coilish = k != 'opto'
            if fx: xl, xr = -xr, -xl
            if coilish: body = body + [dot(960, -1060 if fy else 1060, 120)]
            parts = [(piece(f'B:{k}{F}', body, fx=fx, fy=0 if coilish else fy), mid, MID), (piece(f'Q:{round(mid)}:{xl}:{xr}:{top}', [line((s * (T - mid), y * ROW), (x, y * ROW), (x, y * top)) for y in (1, -1) for s, x in ((-1, xl), (1, xr))]), mid, MID)]
            if k == 'xfmrct': left, right = fx, 1 - fx; parts.append((wire(mid - 640), 0, MID) if fx else (wire(T - mid - 640), mid + 640, MID)); look = 'in' if fx else 'hi'
        elif kind == 'spdt':
            left, right = 1 - fx, fx; look, start = ('hi', mid + 950) if fx else ('in', mid + 1250); parts = [(piece('B:spdt' + F, SPDT, fx=fx, fy=fy), mid, MID), (wire(T - mid - 820), mid + 820, MID) if fx else (wire(mid - 820), 0, MID)]
            parts.append((piece(f'C:{round(mid)}{"<" * fx}', [line((1050, y * ROW), (mid, y * ROW)) for y in (1, -1)], fx=fx), mid, MID))
        elif kind == 'bridge': parts = [(piece('B:bridge' + '<' * fx, BRIDGE, BRIDGETXT, fx=fx), mid, MID), (wire(mid - 1900), 0, MID), (wire(T - mid - 1900), mid + 1900, MID)]; start = mid + 1450
        else: look = 'in'; parts = [(piece(f'I:{T}', [box(mid - 500, 760)]), mid, MID), (wire(500), 0, MID), (wire(500), T - 500, MID)]
        start = max(100, start)
        S[name] = dict(n=n, rest=round(T - start - size), look=look, left=left, right=right, one=kind == 'one' and not stand, mid=mid, stand=stand, k=k)
        glyph(name, start if n else T, *parts)
        if alt: iec[name] = glyph(name + '.iec', start if n else T, *alt)
        return name
    typed, wait, other = {}, {}, {}                     # "[r]" -> drawing;  "[r " -> key glyph, waiting for a value;  transistor -> its mirror image
    for nm, k in NAMES.items():
        for stand in (0, 1) if stands(k) else (0,):
            for suf, (fx, fy) in SUFFIX.items() if KIND[k] not in ('one', 'ic') else [('', (0, 0))]:
                a, z = '{}' if stand else '[]'; m = len(nm + suf); key = add(f'k:{"v" if stand else "h"}:{nm}{suf}', 0, Glyph())
                for s in dict.fromkeys((nm, nm.upper())):
                    q = key if s == nm else add(key + ':C', 0, Glyph()); wait[q] = (k, m, len(nm), stand, fx, fy, a + s + suf + ' ')
                    T = lambda t: tuple(CH[c] for c in t); typed[T(a + s + suf + z)] = part(k, m, len(nm), 0, stand, fx, fy); typed[T(a + s + suf + ' ')] = q
                if KIND[k] == 'side' and k not in NOBASE and not fx:
                    for n in range(min(KMAX, WIDEST - 3 - m) + 1): other[part(k, m, len(nm), n, 0, 0, fy)] = part(k, m, len(nm), n, 0, 1, fy)
    sized = {n: {q: part(k, m, short, n, v, fx, fy) for q, (k, m, short, v, fx, fy, _) in wait.items() if m + 3 + n <= WIDEST} for n in range(1, KMAX + 1)}
    # ends: "]" pads the token to its typed width
    rests = {}
    for g, d in S.items():
        if d['n']: rests.setdefault((d['n'], d['rest'], d['look'], d['right'], d['one'], d['stand']), []).append(g)
    end = {q: glyph(f'e:{q[1]}:{int(q[3])}{int(q[4])}', q[1]) for q in rests}
    endwire = {}                                        # the wire leaving to the right of a ground or supply
    for (k, rest, *_ , one, v), e in end.items():
        if one: endwire.setdefault(k, {})[e] = glyph(f'{e}:{k}:w', rest, (wire(rest + SW * k / 2), -SW * k / 2, MID))
    ones = {'L': {}, 'R': {}, 'B': {}}
    for g, d in list(S.items()):
        if d['one']:
            c = [(q.glyphName, q.x, q.y) for q in gl.glyphs[g].components]; a, b = (wire(d['mid']), 0, MID), (wire(d['mid']), d['mid'], MID)
            for v, x in (('L', [a]), ('R', [b]), ('B', [a, b])):
                if v == 'L' or not d['n']: ones[v][g] = glyph(f'{g}.{v}', hm[g][0], *c, *x)
    # wires and joints: arms left, right, up, down; j a dot
    def joint(n, arms, dot=0, *more):
        p = [(wire(W / 2), 0, MID)] * ('l' in arms) + [(wire(W / 2), W / 2, MID)] * ('r' in arms) + [(wire(E, 1), W / 2, MID)] * ('u' in arms) + [(wire(E, 1), W / 2, MID - E)] * ('d' in arms)
        if dot: p.append((piece('T:dot', [(1, circ(0, 0, 175))]), W / 2, MID))
        return glyph(n, W, *p, *more)
    wh, wv, wx = joint('w:h', 'lr'), joint('w:v', 'ud'), joint('w:x', 'lrud')
    J = {'.': [joint('j:td', 'lrd', 1), joint('j:dr', 'dr'), joint('j:dl', 'dl')], "'": [joint('j:tu', 'lru', 1), joint('j:ur', 'ur'), joint('j:ul', 'ul')], '+': [joint('j:+' + a, 'ud' + a, 1) for a in ('lr', 'r', 'l')], '*': [joint('j:*' + a, a, 1) for a in ('lr', 'r', 'l')]}
    rg = piece('T:ring', [ring(0, 0, 230)]); J['o'] = [glyph('j:o' + a, W, (rg, W / 2, MID), *[(wire(W / 2 - 230), 0, MID)] * ('l' in a), *[(wire(W / 2 - 230), W / 2 + 230, MID)] * ('r' in a)) for a in ('lr', 'r', 'l')]

    # ---- glyphs for boxes. Walls: none, s (a pin touches it), b (a bubble touches it)
    blank = lambda n: glyph(n, W)
    alias = {n: glyph(n, W, (CH[c], 0, 0)) for n, c in {'!x': '!', '!a': '!', '!n': '!', '.l': '.', '.r': '.', "'l": "'", "'r": "'", '[x': '[', '{x': '{'}.items()}
    WL = [joint('b:L', 'ud'), joint('b:Ls', 'udl'), glyph('b:Lb', W, (wv, 0, 0))]; WR = [joint('b:R', 'ud'), joint('b:Rs', 'udr'), glyph('b:Rb', W, (wv, 0, 0))]
    TL, TR, BL, BR = [joint('b:' + a, a) for a in ('rd', 'ld', 'ru', 'lu')]
    bub = piece('T:bub', [ring(0, 0, 200)]); oL, oR = glyph('b:oL', W, (bub, 1538, MID), (wire(1338), 0, MID)), glyph('b:oR', W, (bub, -338, MID), (wire(W + 138), -138, MID))
    dig, cap = '0123456789', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'; D = {q: {ch(c): glyph(f'pin{q}.{ch(c)}', W, (wh, 0, 0), ('in.' + ch(c), (W - SW) / 2 - q * (W - SW) / 2, 429)) for c in dig + cap} for q in range(-2, 3)}   # q: cells left of it minus cells right of it
    small = {ch(c): add('nm.' + ch(c), NW, letter(c, NAME, 0, MID - 345)) for c in INSIDE}; lab = set(small)
    LN = [{g: glyph(f'L{u}.{g}', W, (s, -400 - NW * u, 0)) for g, s in small.items()} for u in range(UMAX)]
    RN = [{g: glyph(f'R{v}.{g}', W, (s, 1000 + NW * v, 0)) for g, s in small.items()} for v in range(UMAX)]
    MN = {q: {g: glyph(f'M{q}.{g}', W, (s, (W - NW) / 2 - q * (W - NW) / 2, 0)) for g, s in small.items()} for q in range(1 - NMAX, NMAX)}
    over = lambda n: piece(f'T:over{n}', [line((70, 0), (NW * n - 70, 0))]); high = MID - 345 + 689 + 170; BAR = 16
    LB = {(u, n): glyph(f'LB{u}.{n}', W, (over(n), -400 - NW * u, high)) for u in range(BAR) for n in range(1, BAR + 1)}
    RB = {(v, n): glyph(f'RB{v}.{n}', W, (over(n), 2200 + NW * v, high)) for v in range(BAR + 4) for n in range(1, BAR + 1) if n <= v + 1}
    MB = {(r, n): glyph(f'MB{r}.{n}', W, (over(n), (W - NW) / 2 + r * (W - NW) / 2 + NW, high)) for r in range(1, BAR + 1) for n in range(1, r + 1)}
    wedge = piece('T:wedge', [line((0, 260), (420, 0), (0, -260))]); LC, RC = glyph('b:>', W, (wedge, -600, MID)), glyph('b:<', W, (piece('T:wedge<', [line((0, 260), (-420, 0), (0, -260))]), W + 600, MID))
    isp, DV = blank('b:sp'), [glyph('b:div' + n, W, (wire(b - a), a, MID)) for n, a, b in (('l', -600, W), ('m', 0, W), ('r', 0, W + 600))]
    title = {ch(c): add('ti.' + ch(c), 0, letter(c, TITLESIZE, 0, 0)) for c in INSIDE if c != '='}; tx = (W - W * TITLESIZE) / 2
    edges = []                                          # top, bottom: line, pin, title letters, pin digits
    for t, up, y, dy in ('t', 'u', MID + 290, 0), ('b', 'd', MID - 170 - 1378 * TITLESIZE, -2 * 150 - 580):
        edges.append((joint(f'b:{t}', 'lr'), joint(f'b:{t}+', 'lr' + up), {CH[' ']: joint(f'b:{t}sp', 'lr'), **{g: glyph(f'{t}t.{g}', W, (wh, 0, 0), (s, tx, y)) for g, s in title.items()}},
                      {q: {ch(c): glyph(f'{t}p{q}.{ch(c)}', W, (wh, 0, 0), ('in.' + ch(c), (W - SW) / 2 - q * (W - SW) / 2, 429 + dy)) for c in dig} for q in range(-2, 3)}))

    # ---- rules. Backtracks are written nearest first
    f.setGlyphOrder(order); gl.glyphOrder = order; gid = {n: i for i, n in enumerate(order)}
    main, acts = [], []; NMAIN = 20
    def act(m): acts.append(lookup(1, [single(m)])); return NMAIN + len(acts) - 1
    def rule(back, inp, ahead, m=None): return chain(gid, back, set(inp), ahead, m if m is None or isinstance(m, int) else act(m))
    C = lambda s: {CH[c] for c in s}; digits, caps, walls, wl, wr = C(dig), C(cap), {CH['!'], *alias} - set(". '".split()), set(WL), set(WR); bang, every = CH['!'], typedglyphs
    # 0, 1: may this "!" open a box, may it close one? Judged by what is outside it: number, bubble, then an end, space, wire, part or joint
    wordy = {g for c, g in base.items() if chr(c).isalnum()}
    def corner(c):                                      # may this corner start an edge, may it end one?
        q, l, r, me = C(c), {CH[c]: c + 'l'}, {CH[c]: c + 'r'}, [CH[c]]; starts = ([eq], [C('+'), eq], *([digits] * k + [C('+'), eq] for k in (1, 2, 3))); ends_ = ([eq], *([C('+')] + [digits] * k + [eq] for k in range(4))); near = [q, eq]
        return [x for k in (1, 2, 3) for x in (rule([badl], me, [eq] * k + [q, wordy]), rule([], me, [eq] * k + [q, wordy], l))] + [rule([], me, [eq] * k + [q]) for k in (1, 2, 3)] \
            + [x for a in starts for x in (rule(near, me, a, l), rule([badl], me, a), rule([], me, a, l))] + [x for b in ends_ for x in (rule(b, me, near, r), rule(b, me, [badr]), rule(b, me, [], r))]
    def outside(flip):
        out = []; put = (lambda q: (q, [])) if not flip else (lambda q: ([], q)); near = C(' -]}+*|' if not flip else ' -[{+*|'); far = near | C(".'o")
        for b in (0, 1):
            for k in (1, 2): out.append((put([C('o')] * b + ([caps] + [digits] * k if flip else [digits] * k + [caps]) + [C('-')]), 0))
            for k in (1, 2, 3): out.append((put([C('o')] * b + [digits] * k + [C(".'"), wordy]), 1))      # 3.3! is no pin
            for k in range(4): out.append((put([C('o')] * b + [digits] * k + [every - (far if b or k else near) - (digits if k < 3 else set()) - (C('o') if not (b or k) else set()) - (C(".'") if not (b or k) else set())]), 1))
        # a corner right at the wall: "." unless a word goes on behind it, "'" only with a wire behind it, so that '!' stays text
        return out + [(put([C('.'), wordy | C('.')]), 1), (put([C("'"), C('-')]), 0), (put([C("'")]), 1)]
    badl, badr, eq = every - C(' -|]}'), every - C(' -|[{'), C('=')
    main.append(lookup(6, [rule([{bang}], [bang], [], {bang: '!n'}), rule([], [bang], [{bang}], {bang: '!n'})] + [rule(b, [bang], a, {bang: '!x'} if no else None) for (b, a), no in outside(0)]
                + [r for c in ".'" for r in corner(c)]))
    noclose = act({bang: '!a', '!x': '!n'}); main.append(lookup(6, [rule(b, [bang, '!x'], a, noclose if no else None) for (b, a), no in outside(1)]))
    # 2: pair them along the line. This lookup skips every other glyph (GDEF base), so width does not matter
    closers = {bang, '!x'}; main.append(lookup(6, [rule([wl], closers, [], {g: WR[0] for g in closers}), rule([], [bang, '!a'], [closers], {bang: WL[0], '!a': WL[0]})]
                + [r for c, l, r_ in ((".", TL, TR), ("'", BL, BR)) for r in (rule([], [c + 'l'], [{c + 'r'}], {c + 'l': l}), rule([{l}], [c + 'r'], [], {c + 'r': r_}))])); main[-1].LookupFlag = 2
    # 3: what was not paired is text again; walls touched by a pin or bubble
    text_ = {n: CH[n[0]] for n in alias if n[1] != 'x' or n[0] == '!'}; one = C(''.join(n for n in NAMES if len(n) == 1) + ''.join(n.upper() for n in NAMES if len(n) == 1))
    main.append(lookup(6, [rule([], text_, [], text_), rule([C('o')], [WL[0]], [], {WL[0]: WL[2]}), rule([digits | C("-]+*.'")], [WL[0]], [], {WL[0]: WL[1]}), rule([], [WR[0]], [C('o')], {WR[0]: WR[2]}), rule([], [WR[0]], [digits | caps | C("-[+*.'")], {WR[0]: WR[1]}), rule([], C('<'), [wr], {CH['<']: RC})]))
    # 4: pin numbers, bubbles, edges, names at the left wall and in the middle
    r4 = []; dset = {g for q in D.values() for g in q.values()}; dact = {q: act(D[q]) for q in D}
    r4 += [rule([], C('o'), [{WL[2]}], {CH['o']: oL}), rule([{WR[2]}], C('o'), [], {CH['o']: oR})]
    for i in (2, 1, 0):
        for r in range(2 - i, -1, -1):
            inp = digits | (caps if not i and r else set())
            for tail in ([{WL[1]}], [C('o'), {WL[2]}]): r4.append(rule([dset] * i, inp, [digits] * r + tail, dact[i - r]))
            for start in ([{WR[1]}], [{oR}]): r4.append(rule([dset] * i + start, inp, [digits] * r, dact[i - r]))
    for (ln, pin, let, num), first, last in zip(edges, (TL, BL), (TR, BR)):
        nums = {g for q in num.values() for g in q.values()}; state = {first, ln, pin, *let.values(), *nums}; na = {q: act(num[q]) for q in num}
        r4 += [rule([{first, ln, pin} | nums], C('+'), [digits] * k + [C('=+') | {last}], {CH['+']: pin}) for k in range(4)]
        for i in (2, 1, 0):
            for r in range(2 - i, -1, -1): r4 += [rule([nums] * i + [{first, ln}], digits, [digits] * r + [C('+'), C('=+') | digits | {last}], na[i - r]), rule([nums] * i + [{pin}], digits, [digits] * r + [C('=+') | {last}], na[i - r])]
        r4 += [rule([state], eq, [], {CH['=']: ln}), rule([state], set(let), [], let)]
    wlp, wlu, wrp, wru = {WL[1], WL[2]}, {WL[0]}, {WR[1], WR[2]}, {WR[0]}; alnum = {g for c, g in base.items() if chr(c).isalnum() and g in lab} | C('_'); ends = wr | {RC}; stop = (lab - alnum) | {CH[' ']} | ends
    ma = {q: act(MN[q]) for q in MN}; la = [act(x) for x in LN]; mall = {g for q in MN.values() for g in q.values()} | set(MB.values()); lall = {g for x in LN for g in x.values()} | {LC} | set(LB.values()); inner = mall | lall | {isp, *DV}
    barred = lambda a, b, r: [rule([a], C('~'), [alnum] * n + ([lab - alnum] + [lab] * (r - n - 1) if n < r else []) + [b], {CH['~']: MB[r, n]}) for n in range(1, r + 1)] if r <= BAR else []
    r4 += [rule([wl], eq, [eq, eq], {CH['=']: DV[0]}), rule([set(DV)], eq, [wr], {CH['=']: DV[2]}), rule([set(DV)], eq, [], {CH['=']: DV[1]}), rule([wl | inner], C(' '), [], {CH[' ']: isp}), rule([wl], C('>'), [lab | C(' ')], {CH['>']: LC})]
    for r in range(NMAX):                               # one word touching both walls: it goes to the side with a pin, or to the middle
        r4 += [rule([wlu], lab, [lab] * r + [wrp]), rule([wl], lab, [lab] * r + [{RC}])]
        for a, b in ((wlp, wrp), (wlu, wru)): r4 += barred(a, b, r) + [rule([a], lab, [lab] * r + [b], ma[-r])]
    r4 += [rule([mall] * i + [wl | {isp}], lab, [lab] * r + [wr | C(' ')], ma[i - r]) for i in range(NMAX - 1, 0, -1) for r in range(NMAX - i)]
    came = lambda u: wl if not u else set(LN[u - 1].values()) | ({LC} if u == 1 else set()) | {g for (x, _), g in LB.items() if x == u - 2}
    for u in range(UMAX):
        if u < BAR: r4 += [rule([came(u)], C('~'), [alnum] * n + [stop], {CH['~']: LB[u, n]}) for n in range(1, BAR + 1)]
        r4.append(rule([came(u)], lab, [], la[u]))
    r4.append(rule([came(UMAX)], lab, [], la[-1]))                                    # too long: the rest keeps the last step
    r4 += [rule([], lab, [lab] * r + [ends]) for r in range(UMAX + 6)]
    r4 += [q for r in range(1, BAR + 1) for q in barred({isp}, C(' '), r)] + [rule([{isp}], lab, [lab] * r + [C(' ')], ma[-r]) for r in range(NMAX)] + [rule([inner], lab, [], ma[0])]
    main.append(lookup(6, r4))
    # 5: names at the right wall, read from the wall backwards
    rall = {g for x in RN for g in x.values()}; ralnum = {x[g] for x in RN for g in alnum}
    r5 = [reverse(gid, [], {CH['~']: g}, [{RN[v][q] for q in alnum}] + [ralnum] * (n - 1) + [(rall - ralnum) | wr | {RC, *RB.values()}]) for (v, n), g in RB.items()]
    r5 += [reverse(gid, [], RN[0], [wr])] + [reverse(gid, [], RN[v], [set(RN[v - 1].values()) | ({RC} if v == 1 else set()) | {g for (x, _), g in RB.items() if x == v - 3}]) for v in range(1, UMAX)] + [reverse(gid, [], RN[-1], [set(RN[-1].values())])]
    main.append(lookup(8, r5))

    # x[i] and arr[v] are code, not parts. Pin names are drawn by now, so they are not affected
    main.append(lookup(6, [rule([wordy | C('_$"')], C(a), [one, C(z)], {CH[a]: a + 'x'}) for a, z in ('[]', '{}')]))
    # 7-9: parts
    value = {ch(c) for c in VALUE}; opn = {v: {q for q, d in wait.items() if d[3] == v} for v in (0, 1)}; keys = list(typed)
    main.append(lookup(4, [otl.buildLigatureSubstSubtable({q: typed[q] for q in keys[i:i + 1200]}) for i in range(0, len(keys), 1200)]))
    main.append(lookup(6, [rule([], opn[v] & set(sized[n]), [value] * n + [C('}' if v else ']')], a) for n, a in ((n, act(sized[n])) for n in sized) for v in (0, 1)]))
    main.append(lookup(2, [multi({'[x': [CH['[']], '{x': [CH['{']], **{q: [CH[c] for c in d[-1]] for q, d in wait.items()}})]))
    # 10: a transistor with a wire on its right only turns round
    outs0 = {g for g, d in S.items() if d['right'] and not d['n']}; joins = C(".'+*o-") | {g for g, d in S.items() if d['left']} | dset | {WL[1], oL}; side = {g for g, d in S.items() if d['stand'] and d['right'] and d['n']}; byn = {n: [g for g in other if S[g]['n'] == n] for n in range(KMAX + 1)}; turnit = act(other)
    main.append(lookup(6, [rule([C(".'+*o-]") | outs0 | dset | wr | {oR}], other, [])] + [rule([C('}')] + [value] * n + [side], other, []) for n in range(1, KMAX + 1)] + [rule([], byn[n], [value] * n + ([C(']')] if n else []) + [joins], turnit) for n in byn]))
    # 11, 12: values shrink, "]" pads
    due = {w: {g for g, d in S.items() if d['n'] and d['look'] == w} for w in mini}
    units = {g for g, d in S.items() if d['n'] and d['k'] in {*RES, 'c', 'cp', 'cvar', 'ctrim', 'l', 'lcore', 'lfer', 'cell', 'bat', 'solar', 'vdc', 'vac', 'vsq', 'vtri', 'vpulse', 'idc', 'vcvs', 'vccs', 'amp', 'volt', 'xtal', 'crd'}}
    main.append(lookup(6, [rule([{mini[w][ch(c)] for c in dig}] + [set(mini[w].values())] * j + [units], C('u'), [], {CH['u']: mini[w][ch('µ')]}) for w in mini for j in range(KMAX - 1)] + [rule([due[w] | set(mini[w].values())], value, [], mini[w]) for w in mini]))
    main.append(lookup(6, [rule([set(mini[q[2]].values())] * q[0] + [gg], C('}' if q[5] else ']'), [], {CH['}' if q[5] else ']']: end[q]}) for q, gg in rests.items()]))
    # 13: a wall beside a part is touched only if the part has a wire there.  14, 15: wires, then joints
    letters = wordy; outs = {end[q] for q in rests if q[3]} | outs0 | {WR[1], oR} | dset; ins = {g for g, d in S.items() if d['left']} | {WL[1], oL} | dset
    drawn = set(S) | set(end.values()); main.append(lookup(6, [rule([drawn - outs], [WL[1]], [], {WL[1]: WL[0]}), rule([outs - dset], [WL[0]], [], {WL[0]: WL[1]}), rule([], [WR[1]], [set(S) - ins], {WR[1]: WR[0]}), rule([], [WR[0]], [set(S) & ins], {WR[0]: WR[1]})]))
    hy, turnc = CH['-'], C(".'+*|"); toW = act({hy: wh})
    main.append(lookup(6, [rule([{hy, wh} | outs], [hy], [], toW), rule([], [hy], [{hy} | ins], toW), rule([turnc], [hy], [turnc], toW), rule([turnc], [hy], [C('o'), letters]), rule([C('o'), letters], [hy], [turnc]), rule([C('o'), letters], [hy], [C('o')]), rule([C('o')], [hy], [C('o'), letters]),
                           rule([turnc | C('o')], [hy], [turnc | C('o')], toW), rule([], [hy], [C('|'), {hy}], toW), rule([C('|'), {hy, wh}], [hy], [], toW)]))
    L, R = {wh} | outs, {wh} | ins
    three = [act({CH[c]: v[i] for c, v in J.items() if c != 'o'}) for i in range(3)]; ro = [act({CH['o']: J['o'][i]}) for i in range(3)]; inp = {CH[c] for c in J if c != 'o'}; O, P = C('o'), C('|')
    main.append(lookup(6, [rule([L], inp, [R], three[0]), rule([], inp, [R], three[1]), rule([L], inp, [], three[2]), rule([L], O, [R], ro[0]), rule([letters], O, []), rule([], O, [R], ro[1]), rule([], O, [letters]), rule([L], O, [], ro[2]), rule([L], P, [R], {CH['|']: wx}), rule([], P, [], {CH['|']: wv})]))
    # 16, 17: wires that end in a ground or supply
    al = {v[i] for v in J.values() for i in (0, 2)} | {wx, wh}; ar = {v[i] for v in J.values() for i in (0, 1)} | {wx, wh}      # joints with an arm to the left, to the right
    A, B = ar | outs, al | ins; plain = set(ones['R'])
    main.append(lookup(6, [rule([A], plain, [B], ones['B']), rule([A], ones['L'], [], ones['L']), rule([], plain, [B], ones['R'])]))
    main.append(lookup(6, [rule([set(mini['up'].values())] * k, m, [B], m) for k, m in sorted(endwire.items(), reverse=True)]))
    main.append(lookup(1, [single(iec)])); main.append(lookup(1, [single({CH['!']: CH['!']})])); assert len(main) == NMAIN, len(main)
    G = ot.GSUB(); G.Version = 0x10000; G.LookupList = ot.LookupList(); G.LookupList.Lookup = main + acts; G.LookupList.LookupCount = len(main + acts); G.FeatureList = ot.FeatureList(); G.FeatureList.FeatureRecord = []
    for tag, use in ('liga', list(range(NMAIN - 2))), ('ss01', [NMAIN - 2]): r = ot.FeatureRecord(); r.FeatureTag = tag; r.Feature = ot.Feature(); r.Feature.FeatureParams = None; r.Feature.LookupListIndex, r.Feature.LookupCount = use, len(use); G.FeatureList.FeatureRecord.append(r)
    G.FeatureList.FeatureCount = 2; G.ScriptList = ot.ScriptList(); G.ScriptList.ScriptRecord = []
    for t in ('DFLT', 'grek', 'latn'):
        r = ot.ScriptRecord(); r.ScriptTag = t; r.Script = ot.Script(); y = r.Script.DefaultLangSys = ot.DefaultLangSys(); y.ReqFeatureIndex, y.FeatureIndex, y.FeatureCount = 0xFFFF, [0, 1], 2; r.Script.LangSysRecord, r.Script.LangSysCount = [], 0; G.ScriptList.ScriptRecord.append(r)
    G.ScriptList.ScriptCount = 3; f['GSUB'] = newTable('GSUB'); f['GSUB'].table = G
    gd = ot.GDEF(); gd.Version = 0x10000; gd.GlyphClassDef = ot.GlyphClassDef(); marks = {CH['!'], *alias, *WL, *WR, TL, TR, BL, BR}; gd.GlyphClassDef.classDefs = {g: 1 for g in order if g not in marks}
    gd.AttachList = gd.LigCaretList = gd.MarkAttachClassDef = None; f['GDEF'] = newTable('GDEF'); f['GDEF'].table = gd
    # ---- the rest
    f['maxp'].numGlyphs = len(order); f['post'].formatType = 3.0; nm = f['name']; nm.names = [q for q in nm.names if q.nameID in (0, 7, 8, 9, 11, 12, 13, 14) and q.platformID == 3]
    for i, s in {1: 'Ohm', 2: 'Regular', 3: 'Ohm-Regular 1.100', 4: 'Ohm', 5: 'Version 1.100; letters from Fira Code 6.002', 6: 'Ohm-Regular', 10: 'Draws circuit diagrams from text such as [r 10k]--[led]. A modified version of Fira Code.'}.items(): nm.setName(s, i, 3, 1, 0x409)
    f['head'].fontRevision = 1.1; f.recalcTimestamp = False; f['head'].modified = f['head'].created; f.save('dist/Ohm.ttf'); f.flavor = 'woff2'; f.save('dist/Ohm.woff2'); shutil.copy('vendor/LICENSE', 'dist/OHM-LICENSE.txt')
    json.dump([[g, [[k, t, [n for n in NAMES if NAMES[n] == k], int(stands(k)), KIND[k]] for k, t, _ in v]] for g, v in GROUPS.items()], open('dist/Ohm.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'Ohm: {len(KIND)} symbols, {len(NAMES)} names, {len(order)} glyphs, {os.path.getsize("dist/Ohm.woff2") >> 10} KB woff2, GSUB {len(f["GSUB"].compile(f)) >> 10} KB')
    return S, order


if __name__ == '__main__': build()
