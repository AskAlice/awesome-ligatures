"""Ninefold: a font whose shaping rules solve the 81-character Sudoku you type.

Every candidate (cell, digit) is a glyph in the text buffer. Each Sudoku rule is one
contextual lookup whose GDEF mark filtering set makes only its own candidates visible,
so glyphs hundreds of positions apart behave as neighbours: addressable memory.
"""
import os, sys
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.otlLib import builder as otl
from common import skeletons, stroke_path, tt

ROUNDS = int(os.environ.get('ROUNDS', 15))
LOCKED = set(map(int, os.environ.get('LOCKED', '3,6,9').split(',')))        # rounds that also run the 972 locked-candidate rules
UPM, CELL, MARGIN = 4096, 440, 68
SIDE = CELL * 9
DIG = '123456789'
RAW = ['raw0'] + ['raw' + d for d in DIG]
rc = lambda i: divmod(i, 9)
bx = lambda i: (i // 27) * 3 + (i % 9) // 3
A = lambda i, d: f'a{i}_{d}'      # alive candidate
P = lambda i, d: f'p{i}_{d}'      # digit placed by deduction
C = lambda i, d: f'c{i}_{d}'      # clue
Q = lambda i, d: f'q{i}_{d}'      # placed digit in conflict
K = lambda i, d: f'k{i}_{d}'      # clue in conflict
E, EX = (lambda i: f'e{i}'), (lambda i: f'ex{i}')
W = lambda i, v: f'w{i}_{v}'      # input character v that knows it is cell i
cells, digs = range(81), range(1, 10)

units = {f'r{n}': [i for i in cells if i // 9 == n] for n in range(9)}
units |= {f'c{n}': [i for i in cells if i % 9 == n] for n in range(9)}
units |= {f'b{n}': [i for i in cells if bx(i) == n] for n in range(9)}

order = ['.notdef', 'space', 'dead', 'end'] + RAW + ['frame', 'frame.done', 'frame.bad', 'gridthin', 'gridbold', 'paper']
for v in range(10):
    order += [f'clue{v}', f'ded{v}'] if v else []
order += [W(i, v) for i in cells for v in range(10)]
for f in (A, P, C, Q, K):
    order += [f(i, d) for i in cells for d in digs]
order += [E(i) for i in cells] + [EX(i) for i in cells]
gid = {g: n for n, g in enumerate(order)}
srt = lambda gs: sorted(gs, key=gid.get)

# ---------------------------------------------------------------- lookups
lookups, marksets, msidx = [], [], {}


def markset(gs):
    k = tuple(srt(gs))
    if k not in msidx:
        msidx[k] = len(marksets)
        marksets.append(list(k))
    return msidx[k]


def lookup(kind, subs, ms=None):
    L = ot.Lookup()
    L.LookupFlag, L.LookupType = 0, 7
    if ms is not None:
        L.LookupFlag, L.MarkFilteringSet = 0x10, markset(ms)
    L.SubTable = []
    for s in subs:
        x = ot.ExtensionSubst()
        x.Format, x.ExtensionLookupType, x.ExtSubTable = 1, kind, s
        L.SubTable.append(x)
    L.SubTableCount = len(subs)
    lookups.append(L)
    return L


def single(m):
    s = ot.SingleSubst(); s.mapping = m
    return lookup(1, [s])


def multi(m):
    s = ot.MultipleSubst(); s.mapping = m
    return lookup(2, [s])


def cdef(c, cls=ot.ClassDef):
    o = cls(); o.classDefs = dict(c)
    return o


def cov(gs):
    o = ot.Coverage(); o.glyphs = srt(gs)
    return o


def chain(back, inp, look, rules, ms=None):
    """One class-based chaining subtable. rules: [(back classes nearest-first, input class, look classes, lookup|None)]"""
    s = ot.ChainContextSubst()
    s.Format = 2
    s.Coverage = cov(inp)
    s.BacktrackClassDef, s.InputClassDef, s.LookAheadClassDef = (cdef(x) for x in (back, inp, look))
    n = max(inp.values()) + 1
    sets = [None] * n
    for b, i, l, act in rules:
        r = ot.ChainSubClassRule()
        r.Backtrack, r.BacktrackGlyphCount = list(b), len(b)
        r.Input, r.GlyphCount, r.InputGlyphCount = [], 1, 1
        r.LookAhead, r.LookAheadGlyphCount = list(l), len(l)
        r.SubstLookupRecord = []
        if act is not None:
            q = ot.SubstLookupRecord(); q.SequenceIndex, q.LookupListIndex = 0, act
            r.SubstLookupRecord = [q]
        r.SubstCount = len(r.SubstLookupRecord)
        if sets[i] is None:
            sets[i] = ot.ChainSubClassSet(); sets[i].ChainSubClassRule = []
        sets[i].ChainSubClassRule.append(r)
    for z in sets:
        if z: z.ChainSubClassRuleCount = len(z.ChainSubClassRule)
    s.ChainSubClassSet, s.ChainSubClassSetCount = sets, n
    return lookup(6, [s], ms)


kill = single({f(i, d): 'dead' for f in (A, P) for i in cells for d in digs})
place = single({A(i, d): P(i, d) for i in cells for d in digs})
clash = single({f(i, d): g(i, d) for f, g in ((P, Q), (C, K)) for i in cells for d in digs})
empty = single({E(i): EX(i) for i in cells})
expand = multi({W(i, v): (['frame'] if i == 0 else []) + ([C(i, v)] if v else [E(i)] + [A(i, d) for d in digs]) + (['end'] if i == 80 else [])
                for i in cells for v in range(10)})
fdone, fbad = single({'frame': 'frame.done'}), single({'frame': 'frame.bad'})

# 1. INDEX, right to left: only reverse chaining lets a glyph learn how much text follows it.
subs = []


def rev(m, look):
    s = ot.ReverseChainSingleSubst()
    s.Format, s.mapping = 1, m
    s.Coverage = cov(m)
    s.Substitute = [m[g] for g in s.Coverage.glyphs]; s.GlyphCount = len(m)
    s.BacktrackCoverage, s.BacktrackGlyphCount = [], 0
    s.LookAheadCoverage = [cov(look)] if look else []; s.LookAheadGlyphCount = len(s.LookAheadCoverage)
    subs.append(s)


for i in range(79, -1, -1):
    rev({RAW[v]: W(i, v) for v in range(10)}, [W(i + 1, v) for v in range(10)])
rev({g: g for g in RAW}, [W(0, v) for v in range(10)] + RAW)      # more than 81: refuse
rev({RAW[v]: W(80, v) for v in range(10)}, None)
index = lookup(8, subs)

# 2. EXPAND, left to right, only if cell 0 exists and nothing precedes it.
back = {g: 100 for g in RAW}
for i in cells:
    for g in [E(i)] + [f(i, d) for f in (A, C) for d in digs]:
        back[g] = i + 1
inp = {W(i, v): i + 1 for i in cells for v in range(10)}
expander = chain(back, inp, {}, [((100,), 1, (), None), ((), 1, (), expand)] +
                 [((i,), i + 1, (), expand) for i in range(1, 81)])
unindex = single({W(i, v): RAW[v] for i in cells for v in range(10)})

# 3. PROPAGATE
FENCE = {'frame': 3, 'end': 3}


def exactly_one(cands):
    """cands: [(i,d)]. Kill what sees a placed digit; place whatever is alone."""
    # HarfBuzz bills every *matching* rule for the distance it spans, so there are no "do nothing"
    # rules here: 'frame' and 'end' are bases, always visible, and turn "alone" into a positive match.
    c = {A(*x): 1 for x in cands} | {f(*x): 2 for f in (P, C) for x in cands}
    rules = [((2,), 1, (), kill)] + [((), 1, (1,) * k + (2,), kill) for k in range(8)]
    rules += [((3,), 1, (3,), place)]
    return chain(c | FENCE, {A(*x): 1 for x in cands}, c | FENCE, rules, ms=c)


def locked(keep, lose, d):
    """If digit d has no home in `keep`, it must sit in the shared cells, so `lose` is impossible."""
    c = {f(i, d): 1 for f in (A, P, C) for i in lose} | {f(i, d): 2 for f in (A, P, C) for i in keep}
    rules = [((1,) * k + (3,), 1, (1,) * m + (3,), kill) for k in range(6) for m in range(6 - k)]
    return chain(c | FENCE, {A(i, d): 1 for i in lose}, c | FENCE, rules, ms=c)


constraints = [exactly_one([(i, d) for i in u]) for u in units.values() for d in digs]
constraints += [exactly_one([(i, d) for d in digs]) for i in cells]     # last, so placed cells lose their pencil marks
lock = []
for b in range(9):
    for ln in [f'r{n}' for n in range(9)] + [f'c{n}' for n in range(9)]:
        B, L = set(units[f'b{b}']), set(units[ln])
        if B & L:
            for d in digs:
                lock += [locked(sorted(B - L), sorted(L - B), d), locked(sorted(L - B), sorted(B - L), d)]

# 4. CONTRADICTIONS and VERDICT
clashes = []
for u in units.values():
    for d in digs:
        c = {f(i, d): 1 for f in (P, C, Q, K) for i in u}
        clashes.append(chain(c, {f(i, d): 1 for f in (P, C) for i in u}, c,
                             [((1,), 1, (), clash), ((), 1, (1,), clash)], ms=c))
for i in cells:
    # one lookup for both: two digits forced into the cell, or none left (E sees the end sentinel)
    c = {f(i, d): 1 for f in (P, Q) for d in digs} | {A(i, d): 3 for d in digs}
    clashes.append(chain(c, {P(i, d): 1 for d in digs} | {E(i): 2}, c | {'end': 2},
                         [((1,), 1, (), kill), ((), 1, (1,), clash), ((), 2, (2,), empty)], ms=list(c) + [E(i)]))
badg = [f(i, d) for f in (Q, K) for i in cells for d in digs] + [EX(i) for i in cells]
alive = [A(i, d) for i in cells for d in digs]
bad = chain({}, {'frame': 1}, {g: 1 for g in badg}, [((), 1, (1,), fbad)], ms=badg)
done = chain({}, {'frame': 1}, {'end': 1}, [((), 1, (1,), fdone)], ms=alive)

all_lk = list(lookups)
where = {id(l): n for n, l in enumerate(all_lk)}
helpers = [kill, place, clash, empty, expand, fdone, fbad]
seq, feats = list(helpers), {}


def emit(tag, ls):
    feats.setdefault(tag, []).extend(range(len(seq), len(seq) + len(ls)))
    seq.extend(ls)


emit('ccmp', [index, expander, unindex])
purge = multi({'dead': []})
for r in range(1, ROUNDS + 1):
    emit(f'RN{r:02d}', constraints + (lock if r in LOCKED else []) + [purge])
emit('ccmp', clashes + [bad, done])
feats['calt'] = sorted(n for t, v in feats.items() if t[:2] == 'RN' for n in v)
hidx = {id(l): n for n, l in enumerate(helpers)}


def fix(L):
    for x in L.SubTable:
        for st in getattr(x.ExtSubTable, 'ChainSubClassSet', None) or []:
            for rr in (st.ChainSubClassRule if st else []):
                for q in rr.SubstLookupRecord:
                    q.LookupListIndex = hidx[id(q.LookupListIndex)]


for L in lookups: fix(L)


def gsub():
    t = ot.GSUB(); t.Version = 0x00010000
    t.LookupList = ot.LookupList(); t.LookupList.Lookup = seq; t.LookupList.LookupCount = len(seq)
    fl = ot.FeatureList(); fl.FeatureRecord = []
    for tag in sorted(feats):
        fr = ot.FeatureRecord(); fr.FeatureTag = tag
        f = fr.Feature = ot.Feature(); f.FeatureParams = None
        f.LookupListIndex, f.LookupCount = feats[tag], len(feats[tag])
        fl.FeatureRecord.append(fr)
    fl.FeatureCount = len(fl.FeatureRecord)
    t.FeatureList = fl
    sl = t.ScriptList = ot.ScriptList(); sl.ScriptRecord = []
    for tag in ('DFLT', 'latn'):
        sr = ot.ScriptRecord(); sr.ScriptTag = tag
        s = sr.Script = ot.Script(); s.LangSysRecord, s.LangSysCount = [], 0
        d = s.DefaultLangSys = ot.DefaultLangSys()
        d.LookupOrder, d.ReqFeatureIndex = None, 0xFFFF
        d.FeatureIndex, d.FeatureCount = list(range(fl.FeatureCount)), fl.FeatureCount
        sl.ScriptRecord.append(sr)
    sl.ScriptCount = 2
    return t


# ---------------------------------------------------------------- drawing
sk = skeletons()
glyphs = {g: Glyph() for g in order}
adv = {g: 0 for g in order}


def comp(base, scale, dx, dy):
    g = Glyph(); g.numberOfContours = -1
    c = GlyphComponent(); c.glyphName = base; c.x, c.y = round(dx), round(dy); c.flags = 0x0004
    if scale != 1: c.transform = [[scale, 0], [0, scale]]
    g.components = [c]
    return g


def boxes(rs):
    pen = TTGlyphPen(None)
    for x0, y0, x1, y1 in rs:
        pen.moveTo((round(x0), round(y0))); pen.lineTo((round(x0), round(y1)))
        pen.lineTo((round(x1), round(y1))); pen.lineTo((round(x1), round(y0))); pen.closePath()
    return pen.glyph()


BASE = -700                                # board bottom, so the board is roughly centred on the line
TOTAL = SIDE + 2 * MARGIN
SC = .40                                    # skeleton units -> cell units
for d in digs:
    w, s = sk[str(d)]
    for nm, rad in (('clue', 58), ('ded', 27)):
        glyphs[f'{nm}{d}'] = tt(stroke_path(s, rad), SC, -w * SC / 2, -280 * SC)     # centred on origin
        # raw digits: a ribbon of 81 characters exactly one board wide
    rw = TOTAL / 81
    glyphs[f'raw{d}'] = comp(f'clue{d}', .24, rw / 2, 60)
pen = TTGlyphPen(None)
glyphs['raw0'] = boxes([(rw / 2 - 7, 53, rw / 2 + 7, 67)])
for g in RAW: adv[g] = round(rw)
adv['space'] = 300
adv['.notdef'] = 300
x0 = MARGIN - TOTAL                         # marks are drawn back from the frame's right edge
cx = lambda i: x0 + (i % 9 + .5) * CELL
cy = lambda i: BASE + MARGIN + (8 - i // 9 + .5) * CELL
for i in cells:
    for d in digs:
        ox, oy = ((d - 1) % 3 - 1) * 132, (1 - (d - 1) // 3) * 132
        glyphs[A(i, d)] = comp(f'ded{d}', .36, cx(i) + ox, cy(i) + oy)
        glyphs[P(i, d)] = comp(f'ded{d}', 1, cx(i), cy(i))
        glyphs[Q(i, d)] = comp(f'ded{d}', 1, cx(i), cy(i))
        glyphs[C(i, d)] = comp(f'clue{d}', 1, cx(i), cy(i))
        glyphs[K(i, d)] = comp(f'clue{d}', 1, cx(i), cy(i))
    h = CELL / 2 - 12
    glyphs[EX(i)] = boxes([(cx(i) - h, cy(i) - h, cx(i) + h, cy(i) + h)])


def grid(which):
    out, a, b = [], MARGIN, MARGIN + SIDE
    for n in range(10):
        bold = n % 3 == 0
        if bold != which: continue
        t = 13 if bold else 3.5
        p = MARGIN + n * CELL
        out += [(p - t, BASE + a - t, p + t, BASE + b + t), (a - t, BASE + p - t, b + t, BASE + p + t)]
    return out


glyphs['gridthin'], glyphs['gridbold'] = boxes(grid(False)), boxes(grid(True))
glyphs['paper'] = boxes([(MARGIN, BASE + MARGIN, MARGIN + SIDE, BASE + MARGIN + SIDE)])
for f in ('frame', 'frame.done', 'frame.bad'):
    glyphs[f] = boxes(grid(True) + grid(False)); adv[f] = TOTAL

# palette: 0 deduced, 1 pencil, 2 conflict, 3 thin rule, 4 done tint, 5 bad tint
PAL = ['#E8590CFF', '#8A8F98FF', '#D6204EFF', '#8A8F9880', '#E8590C14', '#D6204E1F']
rgba = lambda h: tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5, 7))
INK = 0xFFFF
colr = {'frame': [('gridthin', 3), ('gridbold', INK)],
        'frame.done': [('paper', 4), ('gridthin', 3), ('gridbold', INK)],
        'frame.bad': [('paper', 5), ('gridthin', 3), ('gridbold', 2)]}
for i in cells:
    colr[EX(i)] = [(EX(i), 5)]
    for d in digs:
        for f, c in ((A, 1), (P, 0), (Q, 2), (K, 2)):
            colr[f(i, d)] = [(f(i, d), c)]


def main(out='dist/Ninefold'):
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({0x20: 'space', 0xA0: 'space', ord('.'): 'raw0', ord('0'): 'raw0', ord('_'): 'raw0'} | {ord(d): 'raw' + d for d in DIG})
    fb.setupGlyf(glyphs)
    gl = fb.font['glyf']
    fb.setupHorizontalMetrics({g: (adv[g], getattr(gl[g], 'xMin', 0) or 0) for g in order})
    asc, desc = BASE + TOTAL, -BASE
    fb.setupHorizontalHeader(ascent=asc, descent=-desc)
    fb.setupNameTable({'familyName': 'Ninefold', 'styleName': 'Regular', 'version': 'Version 1.000',
                       'description': 'Solves the Sudoku you type, inside GSUB.'})
    fb.setupOS2(sTypoAscender=asc, sTypoDescender=-desc, sTypoLineGap=0, usWinAscent=asc, usWinDescent=desc)
    fb.setupPost(keepGlyphNames=False)
    f = fb.font
    f['GSUB'] = newTable('GSUB'); f['GSUB'].table = gsub()
    f['GDEF'] = newTable('GDEF'); g = f['GDEF'].table = ot.GDEF()
    g.Version = 0x00010002
    g.AttachList = g.LigCaretList = g.MarkAttachClassDef = None
    base = {'end', 'frame', 'frame.done', 'frame.bad', 'space', '.notdef'} | set(RAW) | {W(i, v) for i in cells for v in range(10)}
    g.GlyphClassDef = cdef({n: 1 if n in base else 3 for n in order}, ot.GlyphClassDef)
    ms = g.MarkGlyphSetsDef = ot.MarkGlyphSetsDef()
    ms.MarkSetTableFormat = 1
    ms.Coverage = [cov(m) for m in marksets]; ms.MarkSetCount = len(marksets)
    f['COLR'] = buildCOLR(colr, version=0)
    f['CPAL'] = buildCPAL([[rgba(c) for c in PAL]])
    f.save(out + '.ttf')
    f.flavor = 'woff2'; f.save(out + '.woff2')
    print(f'{len(order)} glyphs, {len(seq)} lookup entries ({len(lookups)} distinct), {len(marksets)} mark sets')


if __name__ == '__main__':
    main(*sys.argv[1:])
