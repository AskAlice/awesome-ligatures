"""Valence: type SMILES, get the molecule.

The text is parsed by GSUB. Every atom becomes five marks: A (tree role), G (geometry as a parent),
B (bond), L (label), X (horizontal extent). GDEF mark filtering sets hide deeper branches, so a parent
and its child look adjacent however much text separates them. GPOS mark-to-mark then builds the tree.
"""
import json, math, os, sys
from itertools import product
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.otlLib import builder as otl
from common import skeletons, stroke_path, overlay, poly, rect, tt

UPM, BOND, MID = 1000, 600, 250
STEP, NH = 6, 60                       # headings are multiples of 6 degrees
EXO = 0                                # 1 = side chains lean back towards the ring start; collided more often in tests
DEPTH, SIZES, LEVELS = 4, (3, 5, 6), 3
XU = BOND * math.sqrt(3) / 12          # horizontal grid: exact for 30 and 90 degree bonds
XMIN, XMAX = -48, 200
IGNORE_BASE, IGNORE_MARKS = 2, 8

order, seen, base = [], set(), set()


def g(name, is_base=False):
    if name not in seen:
        seen.add(name); order.append(name)
        if is_base: base.add(name)
    return name


g('.notdef', True); g('space', True)
SK = skeletons()
SK['['] = (110, [poly([(110, 640), (0, 640), (0, -80), (110, -80)])])
SK[']'] = (110, [poly([(0, 640), (110, 640), (110, -80), (0, -80)])])
SK['#'] = (340, [poly([(80, 60), (130, 500)]), poly([(220, 60), (270, 500)]), poly([(0, 190), (330, 190)]), poly([(10, 370), (340, 370)])])
SK['@'] = (460, [rect(130, 130, 330, 370, 95), poly([(330, 370), (330, 140), (460, 140, 60), (460, 520, 200), (0, 520, 200), (0, -20, 200), (380, -20)])])
SK['\\'] = (300, [poly([(0, 600), (300, -40)])])
SK['%'] = (400, [rect(0, 330, 160, 560, 78), rect(240, 0, 400, 230, 78), poly([(40, 0), (360, 560)])])
SK['*'] = (240, [poly([(120, 330), (120, 570)]), poly([(16, 390), (224, 510)]), poly([(16, 510), (224, 390)])])
CHARS = sorted(SK)
T = {c: g(f't{ord(c):02X}', True) for c in CHARS}
k = lambda c: g(f'k{ord(c):02X}')
KS = [k(c) for c in CHARS]
V, VBAD, END, GO = g('V'), g('Vbad'), g('END'), g('go')

# ---------------------------------------------------------------- lookup assembly
main_l, helpers, marksets, msidx = [], [], [], {}


class Lk:
    def __init__(s, kind, flag=0, ms=None): s.kind, s.flag, s.ms, s.subs = kind, flag, ms, []


def markset(gs):
    key = frozenset(gs)
    if key not in msidx: msidx[key] = len(marksets); marksets.append(key)
    return msidx[key]


def helper(m):
    """First helper lookup this mapping can join without contradiction (keeps the lookup count low)."""
    kind = 2 if any(isinstance(v, (list, tuple)) for v in m.values()) else 1
    for h in helpers:
        if h.kind == kind and all(h.map.get(a, b) == b for a, b in m.items()):
            h.map.update(m); return h
    h = Lk(kind); h.map = dict(m); helpers.append(h)
    return h


def ctx(rules, ms=None, flag=IGNORE_BASE):
    """rules: (backtrack sets nearest first, {glyph: replacement or None}, lookahead sets). First match wins."""
    rules = [r for r in rules if r[1] and all(r[0]) and all(r[2])]
    if not rules: return
    L = Lk(6, flag | (0x10 if ms is not None else 0), ms and markset(ms)); L.subs = rules
    L.acts = [helper(r[1]) if any(v is not None for v in r[1].values()) else None for r in rules]
    main_l.append(L)


def subst(m):
    L = Lk(2 if any(isinstance(v, list) for v in m.values()) else 1); L.map = m; main_l.append(L)


# ---------------------------------------------------------------- 0. compound names
# A whole-word name in any letter case becomes one ligature. That ligature turns into the SMILES text the
# passes below lay out, or, for cages and giant rings they cannot lay out, it is itself a stored drawing.
NAMES = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'valence-names.json')))
NM = {n: g('nm_' + n.lower().replace(' ', '_'), True) for n in NAMES}
DRAWN = {NM[n]: v for n, v in NAMES.items() if 'atoms' in v}
tc = lambda c: 'space' if c == ' ' else T[c]
LOWER = Lk(1); LOWER.map = {T[c]: T[c.lower()] for c in CHARS if c.isupper()}
LIGA = Lk(4); LIGA.map = {tuple(tc(c) for c in n.lower()): NM[n] for n in NAMES}
helpers += [LOWER, LIGA]
Lk_names = Lk('names'); Lk_names.subs = []
ts = list(T.values())
either = lambda c: sorted({tc(c.lower()), tc(c.upper()) if c.isalpha() else tc(c)})
Lk_names.subs.append(([ts], [ts], [], []))                                   # not at the start of a word
for n in sorted(NAMES, key=lambda n: (-len(n), n)):
    seq = [either(c) for c in n]
    Lk_names.subs.append(([], seq, [ts], []))                                # the word goes on: not this name
    Lk_names.subs.append(([], seq, [], [(i, LOWER) for i, c in enumerate(n) if c.isalpha()] + [(0, LIGA)]))
main_l.append(Lk_names)
subst({NM[n]: [T[c] for c in v['smiles']] for n, v in NAMES.items() if 'smiles' in v})

# ---------------------------------------------------------------- 1. duplicate text, mark both ends
# (a ring atom such as c or n alone is not a molecule, so it stays a letter)
ctx([((ts,), {T[c]: [T[c], k(c)] for c in CHARS}, ()), ((), {T[c]: [V, T[c], k(c)] for c in CHARS}, (ts,)), ((), {T[c]: None for c in 'cnos'}, ()),
     ((), {T[c]: [V, T[c], k(c)] for c in CHARS}, ())], flag=IGNORE_MARKS)
ctx([((), {x: None for x in KS}, (ts,)), ((), {x: [x, END] for x in KS}, ())], flag=0)

# ---------------------------------------------------------------- 2. tokens -> atoms
VAL = {'N': 3, 'O': 2, 'S': 2, 'P': 3, 'B': 3, 'C': 4}
ORG = ['C', 'N', 'O', 'S', 'P', 'F', 'I', 'B', 'Cl', 'Br', 'c', 'n', 'o', 's']
CH = {'': '', '+': 'p', '-': 'm'}
at = lambda e: g(f'at_{e}')                     # organic-subset atom; explicit ones are at_N_h1p etc.
EXPL = [f'{e}_h{h}{c}' for e in ('N', 'O', 'S', 'n') for h in range(4) for c in ('', 'p', 'm')] + ['Cb', 'cb']
DEL = g('del')
ctx([((), {k('C'): at('Cl')}, ([k('l')],)), ((), {k('B'): at('Br')}, ([k('r')],))])
ctx([(([at('Cl')],), {k('l'): DEL}, ()), (([at('Br')],), {k('r'): DEL}, ())])
br = lambda e: g(f'br_{e}')
ctx([(([k('[')],), {k(e): br(e) for e in 'CNOSnc'}, ())])
rules = []
for nat, h, c in sorted(product(range(3), range(4), CH), key=lambda r: -(r[0] + (r[1] > 0) + (r[1] > 1) + bool(r[2]))):
    seq = [[k('@')]] * nat + ([[k('H')]] if h else []) + ([[k(str(h))]] if h > 1 else []) + ([[k(c)]] if c else []) + [[k(']')]]
    m = {br(e): at(f'{e}_h{h}{CH[c]}') for e in 'NOSn'}
    if not c: m |= {br('C'): at('Cb'), br('c'): at('cb')}
    rules.append(((), m, seq))
ctx(rules)
INB = g('inb')
inner = [k(c) for c in '@H123+-]']
ctx([(([at(e) for e in EXPL] + [INB],), {x: INB if x != k(']') else DEL for x in inner}, ())])
subst({INB: [], DEL: []})
ctx([((), {k('['): DEL}, ([at(e) for e in EXPL],))])
subst({k(e): at(e) for e in ORG if len(e) == 1} | {k(c): DEL for c in '-:/\\'})     # stereo marks are not drawn
subst({DEL: []})
ATOMS = [at(e) for e in ORG + EXPL]
lab = lambda e: e not in ('C', 'c', 'Cb', 'cb')
aro = lambda e: e[0] in 'cnos'

# ---------------------------------------------------------------- 3. expand atoms; bond orders
A0 = lambda o: g(f'A_{o}')
G0 = lambda l, a: g(f'G_{l}{a}')
B0 = lambda o: g(f'B_{o}')
L0 = lambda e: g(f'L_{e}')
X0 = g('X')
exp = lambda o: {at(e): [A0(o), G0(int(lab(e)), int(aro(e))), B0(o), L0(e), X0] for e in ORG + EXPL}
ctx([(([k('=')],), exp(2), ()), (([k('#')],), exp(3), ()), ((), exp(1), ())])
As = [A0(o) for o in (1, 2, 3)]
# a bond sign must lead to an atom; at the very end of the text it is just unfinished typing
ctx([((), {k('='): DEL, k('#'): DEL}, (As + [END],))])
subst({DEL: []})

# ---------------------------------------------------------------- 4. bracket depth, branch index
P = lambda d, j=1: g(f'P{d}{j}')
Q = lambda d, j=1: g(f'Q{d}{j}')
Dn = range(1, DEPTH)
ctx([(([P(d)],), {k('('): P(d + 1) for _ in [0] if d + 1 < DEPTH} | {k(')'): Q(d)}, ()) for d in Dn] +
    [(([Q(d)],), {k('('): P(d)} | ({k(')'): Q(d - 1)} if d > 1 else {}), ()) for d in Dn] +
    [((KS,), {k('('): None}, ()), ((), {k('('): P(1)}, ())],
    ms=[P(d) for d in Dn] + [Q(d) for d in Dn] + [k('('), k(')')])
F = ('r', 0, 1, 2, 3)
A = lambda d, f, o: g(f'A{d}{f}_{o}')
Ad = lambda d, fs=F: [A(d, f, o) for f in fs for o in (1, 2, 3) if f != 'r' or d == 0]
AA = [x for d in range(DEPTH) for x in Ad(d)]
allP, allQ = [P(d) for d in Dn], [Q(d) for d in Dn]
ctx([(([P(d)],), {A0(o): A(d, 1, o) for o in (1, 2, 3)}, ()) for d in Dn] +
    [((Ad(d) + ([Q(d + 1)] if d + 1 < DEPTH else []),), {A0(o): A(d, 0, o) for o in (1, 2, 3)}, ()) for d in range(DEPTH)] +
    [((), {A0(o): A(0, 'r', o) for o in (1, 2, 3)}, ())], ms=allP + allQ + AA + As)
for d in Dn:
    Pj, Qj = [P(d, j) for j in (1, 2, 3)], [Q(d, j) for j in (1, 2, 3)]
    ctx([(([Q(d, j)],), {P(d): P(d, j + 1)}, ()) for j in (1, 2)] + [(([P(d, j)],), {Q(d): Q(d, j)}, ()) for j in (2, 3)] +
        [(([Q(d, 3)],), {P(d): g('BADbranch')}, ())], ms=Pj + Qj + Ad(d - 1))
    ctx([(([P(d, j)],), {A(d, 1, o): A(d, j, o) for o in (1, 2, 3)}, ()) for j in (2, 3)], ms=Pj + Ad(d, (1, 2, 3)))

# ---------------------------------------------------------------- 5. rings become nested brackets with a level
KD = range(1, 10)
ro, rc = (lambda n: g(f'ro{n}')), (lambda n: g(f'rc{n}'))
for n in KD:
    ctx([(([ro(n)],), {k(str(n)): rc(n)}, ()), ((), {k(str(n)): ro(n)}, ())], ms=[ro(n), rc(n), k(str(n))])
Lv = range(1, LEVELS + 1)
RO = lambda l, n: g(f'RO{l}{n}')
RC = lambda l, n: g(f'RC{l}{n}')
ROl = lambda l: [RO(l, n) for n in KD]
RCl = lambda l: [RC(l, n) for n in KD]
allR = [x for l in Lv for x in ROl(l) + RCl(l)]
raw = [ro(n) for n in KD] + [rc(n) for n in KD]
after = lambda l: (ROl(l) if l else []) + (RCl(l + 1) if l < LEVELS else [])      # tokens leaving us at level l
rules = []
for l in range(LEVELS + 1):
    m = ({ro(n): RO(l + 1, n) for n in KD} if l < LEVELS else {}) | ({rc(n): RC(l, n) for n in KD} if l else {})
    rules.append(((after(l),), m, ()))
ctx(rules + [((raw,), {ro(1): None}, ()), ((), {ro(n): RO(1, n) for n in KD}, ())], ms=allR + raw)
# closers must match the opener of their level; two closers on one atom may come in either order
RX = lambda l, n: g(f'RX{l}{n}')
RY = lambda l, n: g(f'RY{l}{n}')
for l in Lv:
    ctx([(([RO(l, n)],), {RC(l, n): None}, ()) for n in KD] + [((), {RC(l, n): RX(l, n) for n in KD}, ())], ms=ROl(l) + RCl(l))
for l in (3, 2):
    xs, ys, lo = [RX(l, n) for n in KD], [RY(l, n) for n in KD], [RX(l - 1, n) for n in KD]
    ctx([(([RO(l - 1, n)],), {RX(l, n): RY(l, n)}, ()) for n in KD], ms=ROl(l - 1) + xs)
    ctx([((), {y: None for y in ys}, (lo,)), ((), {RY(l, n): RX(l, n) for n in KD}, ())], ms=ys + allR + lo + AA)
    ctx([(([RO(l, n)],), {RX(l - 1, n): RC(l - 1, n)}, ()) for n in KD], ms=ROl(l) + lo)
    ctx([((), {RY(l, n): RC(l, n) for n in KD}, (RCl(l - 1),))], ms=ys + allR + lo + AA)

# ---------------------------------------------------------------- 6. every atom: depth, level before and after
G1 = lambda l, a, d: g(f'G{l}{a}{d}')
allG0 = [G0(l, a) for l in (0, 1) for a in (0, 1)]
ctx([((Ad(d),), {G0(l, a): G1(l, a, d) for l in (0, 1) for a in (0, 1)}, ()) for d in range(DEPTH)])
G2 = lambda l, a, d, i, o: g(f'G{l}{a}{d}_{i}{o}')
LA = list(product((0, 1), (0, 1)))
la_d = [(l, a, d) for l, a in LA for d in range(DEPTH)]
G2all = lambda i=None, o=None: [G2(l, a, d, p, q) for l, a, d in la_d for p in range(4) for q in range(4) if i in (None, p) and o in (None, q)]
G1all = [G1(*x) for x in la_d]
rules = [((G2all(o=lv) + after(lv),), {G1(*x): G2(*x, lv, lv) for x in la_d}, ()) for lv in range(4)]
ctx(rules + [((), {G1(*x): G2(*x, 0, 0) for x in la_d}, ())], ms=G1all + G2all() + allR)
opens, closes = [x for l in Lv for x in ROl(l)], [x for l in Lv for x in RCl(l)]
GMIX = g('BADmix')
mk = lambda dv: {G2(*x, lv, lv): G2(*x, lv, lv + dv) for x in la_d for lv in range(4) if 0 <= lv + dv <= 3}
mixm = {G2(*x, lv, lv): GMIX for x in la_d for lv in range(4)}
rules = [((), mixm, (opens, closes)), ((), mixm, (closes, opens)), ((), mixm, (closes, closes, opens)), ((), mixm, (opens, opens, closes))]
for n in (3, 2, 1): rules += [((), mk(n), (opens,) * n), ((), mk(-n), (closes,) * n)]
ctx(rules, ms=G2all() + allR + AA)

# ---------------------------------------------------------------- 7. ring sizes, aromatic rings
RS = lambda l, s, w: g(f'RS{l}{s}{w}')                    # sized opener; w = opener atom carries a label
RZ = lambda l, s, a, w: g(f'RZ{l}{s}{a}{w}')              # sized closer
for l, d in product(Lv, range(DEPTH)):
    mem = [(b, a, i, o) for b, a in LA for i in range(4) for o in range(4) if min(i, o) <= l <= max(i, o)]
    M = [G2(b, a, d, i, o) for b, a, i, o in mem]
    Mar = [G2(b, a, d, i, o) for b, a, i, o in mem if a]
    Mw = [[G2(b, a, d, i, o) for b, a, i, o in mem if b == w] for w in (0, 1)]
    rsl = [RS(l, s, w) for s in SIZES for w in (0, 1)]
    ms = M + ROl(l) + RCl(l) + rsl
    ctx([((Mw[w],), {x: RS(l, s, w) for x in ROl(l)}, (M,) * (s - 1) + (RCl(l),)) for s in SIZES for w in (0, 1)], ms=ms)
    rules = []
    for s, w in product(SIZES, (0, 1)):
        rules.append(((Mar,) * (s - 1) + ([RS(l, s, w)], Mar), {x: RZ(l, s, 1, w) for x in RCl(l)}, ()))
        rules.append(((M,) * (s - 1) + ([RS(l, s, w)],), {x: RZ(l, s, 0, w) for x in RCl(l)}, ()))
    ctx(rules, ms=ms)
RSl = lambda l, s: [RS(l, s, w) for w in (0, 1)]
RSa = lambda l: [x for s in SIZES for x in RSl(l, s)]

# ---------------------------------------------------------------- 8. implicit hydrogens, while bond orders are still visible
LH = lambda e, h: g(f'LH_{e}_{h}')
Ld = lambda e, d, r=0: g(f'Ld_{e}{d}{r}')            # r = ring digits written on this atom
VE = list(VAL)
ctx([((Ad(d),), {L0(e): Ld(e, d) for e in VE}, ()) for d in range(DEPTH)], ms=AA + [L0(e) for e in VE])
RT = opens + closes + [x for l in Lv for x in RSa(l)] + [RZ(l, s, a, w) for l in Lv for s in SIZES for a in (0, 1) for w in (0, 1)]
ctx([((), {Ld(e, d): Ld(e, d, n) for e in VE for d in range(DEPTH)}, (RT,) * n) for n in (2, 1)], ms=RT + AA + [Ld(e, d) for e in VE for d in range(DEPTH)])
for d in range(DEPTH):
    kinds = {('M', o): [A(d, 0, o)] for o in (1, 2, 3)}
    if d + 1 < DEPTH: kinds |= {('B', o): [A(d + 1, f, o) for f in (1, 2, 3)] for o in (1, 2, 3)}
    ins = {o: [A(d, f, o) for f in (0, 1, 2, 3)] for o in (1, 2, 3)}
    if d == 0: ins[0] = [A(0, 'r', o) for o in (1, 2, 3)]
    rules = []
    for v in (2, 3):
        es = [e for e in VE if VAL[e] == v]
        for i, iset in ins.items():
            def grow(seq, used):
                rules.append((len(seq), ((iset,), {Ld(e, d, n): LH(e, max(0, v - used - n)) for e in es for n in range(3)}, tuple(kinds[q] for q in seq))))
                if used >= v or (seq and seq[-1][0] == 'M'): return
                rank = 'BM'
                for q in kinds:
                    if not seq or rank.index(q[0]) >= rank.index(seq[-1][0]): grow(seq + [q], used + q[1])
            grow([], i)
    rules = [r for _, r in sorted(rules, key=lambda r: -r[0])]
    if d == 0:       # a lone carbon is methane; every other carbon is an unlabelled vertex
        rules += [((ins[0],), {Ld('C', 0): None}, (q,)) for q in kinds.values()] + [((ins[0],), {Ld('C', 0): LH('C', 4)}, ())]
    ctx(rules, ms=Ad(d) + [x for q in kinds.values() for x in q] + [Ld(e, d, n) for e in VE for n in range(3)] +
        ([Q(d, j) for j in (1, 2, 3)] if d else []))
subst({Ld(e, d, n): LH(e, 0) for e in VE for d in range(DEPTH) for n in range(3)})
for e in ORG:
    if e not in VAL: LH(e, 0)
subst({L0(e): LH(e, 0) for e in ORG if e not in VAL} | {L0(e): LH('C', 0) for e in ('Cb', 'cb')} |
      {L0(e): g(f'LH_{e}') for e in EXPL if e[1] == '_'})
LABEL = {}                                                 # glyph -> (element, H count, charge)
for e in ORG:
    for h in range(5):
        if f'LH_{e}_{h}' in seen: LABEL[LH(e, h)] = (e.upper() if len(e) == 1 else e, h, '')
for e in EXPL:
    if e[1] == '_': LABEL[f'LH_{e}'] = (e[0].upper(), int(e[3]), e[4:])
for x in [x for x in LABEL if LABEL[x][0] == 'C' and not LABEL[x][1]]: LABEL.pop(x)

# ---------------------------------------------------------------- 9. geometry type of each atom as a parent
GT = lambda l, d, t: g(f'GT{l}{d}_{t}')
G3 = lambda l, d, i, o, si, so: g(f'g{l}{d}_{i}{o}_{si}{so}')
ld = list(product((0, 1), range(DEPTH)))
S0 = (0,) + SIZES
subst({G2(l, a, d, i, o): G3(l, d, i, o, 0 if not i else 'x', 0 if not o else 'x') for l, a, d in la_d for i in range(4) for o in range(4)})
for l in Lv:             # size of the ring we arrive in: nearest opener of that level behind us
    pend = [(q, i, o, y) for q in ld for i, o in product(range(4), repeat=2) for y in (0, 'x') if i == l and y == (0 if not o else 'x')]
    ctx([((RSl(l, s),), {G3(*q, i, o, 'x', y): G3(*q, i, o, s, s if i == o else y) for q, i, o, y in pend}, ()) for s in SIZES] +
        [((ROl(l),), {G3(*q, i, o, 'x', y): G3(*q, i, o, 0, 0 if i == o else y) for q, i, o, y in pend}, ())],
        ms=RSa(l) + ROl(l) + [G3(*q, i, o, 'x', y) for q, i, o, y in pend])
for l in Lv:             # size of the ring we leave along
    for up in (True, False):
        pend = [(q, i, o, s) for q in ld for i, o, s in product(range(4), range(4), S0) if o == l and i != o and (o > i) == up]
        ms = RSa(l) + ROl(l) + [G3(*q, i, o, s, 'x') for q, i, o, s in pend]
        rules = []
        for s2, st in [(s, RSl(l, s)) for s in SIZES] + [(0, ROl(l))]:
            m = {G3(*q, i, o, s, 'x'): G3(*q, i, o, s, s2) for q, i, o, s in pend}
            rules.append(((), m, (st,)) if up else ((st,), m, ()))
        ctx(rules, ms=ms)


def kind(i, o, si, so):
    if not si and not so: return 'c'
    if not si: return f'op{so}'
    if not so: return f'cl{si}'
    return f'in{si}' if i == o else f'fu{si}{so}'


KIND = ['c'] + [f'{t}{s}' for t in ('op', 'cl', 'in') for s in SIZES] + [f'fu{a}{b}' for a in SIZES for b in SIZES]
subst({G3(*q, i, o, si, so): GT(*q, kind(i, o, si, so)) for q in ld for i, o, si, so in product(range(4), range(4), S0, S0)
       if (si == 0 or i) and (so == 0 or o) and g(G3(*q, i, o, si, so))})
for d in range(DEPTH):   # refine by number of branches, main continuation, linear centres, root
    br_ = [A(d + 1, f, o) for f in (1, 2, 3) for o in (1, 2, 3)] if d + 1 < DEPTH else []
    main_ = lambda *o: [A(d, 0, x) for x in (o or (1, 2, 3))]
    own = lambda *o: [A(d, f, x) for f in (0, 1, 2, 3) for x in (o or (1, 2, 3))]
    root = [A(0, 'r', o) for o in (1, 2, 3)] if d == 0 else []
    to = lambda ks, sfx: {GT(l, d, q): GT(l, d, q + sfx) for l in (0, 1) for q in ks}
    ring1 = [q for q in KIND if q[:2] in ('cl', 'in', 'op')]
    rules = [((root,), to(['c'], '_r3'), (br_, br_, br_)), ((root,), to(['c'], '_r2'), (br_, br_)),
             ((root,), to([q for q in KIND if q[:2] == 'op'], '_r2'), (br_, br_)), ((root,), to([q for q in KIND if q[:2] == 'op'], '_r'), ()),
             ((), to([q for q in KIND if q[:2] == 'cl'], '_2'), (br_, main_())),
             ((), to(ring1, '_2'), (br_, br_)), ((), to(['c'], '_2'), (br_, br_)), ((), to(['c'], '_1'), (br_,)),
             ((own(3),), to(['c'], '_sp'), (main_(),)), ((own(2),), to(['c'], '_sp'), (main_(2),)), ((own(1),), to(['c'], '_sp'), (main_(3),)),
             ((), to(['c'], '_1'), (main_(),)), ((root,), to(['c'], '_alone'), ()), ((), to(['c'], '_end'), ())]
    ctx(rules, ms=Ad(d) + br_ + [GT(l, d, q) for l in (0, 1) for q in KIND])
GTYPES = sorted({x.split('_', 1)[1] for x in seen if x.startswith('GT')} - {'c'})


def turn(t, z, f):
    """(turn from parent's heading, child's zigzag sign) or None when that child cannot exist."""
    q, _, sfx = t.partition('_')
    if q == 'c':
        if sfx in ('r3', '2'): return ({0: 0, 1: 90, 2: -90, 3: 180}[f], z)
        if sfx == 'r2': return {0: (60 * z, -z), 1: (-60 * z, z), 2: (180, z), 3: None}[f]
        if sfx == 'sp': return (0, z) if f == 0 else None
        return {0: (60 * z, -z), 1: (-60 * z, z)}.get(f)
    # inside a ring z is the ring's own direction of travel (+1 anticlockwise), so rings curl away from the chain they hang on
    n = int(q[2]); half_ = 180 // n; out = half_ - 90
    if q[:2] == 'op':
        w = out if f == 0 else {'r': {1: 180}, 'r2': {1: 150, 2: -150}}.get(sfx, {1: 120, 2: -120}).get(f, 180)
    elif q[:2] == 'in' and f == 0: w = 2 * half_
    elif q[:2] in ('in', 'cl'): w = out + (0 if sfx != '2' else 30 if f == 1 else -30)
    else:
        w = 360 // n + 360 // int(q[3]) - 180
        if f: w = (w - 180) // 2
    return (w * z, -z if q[:2] == 'cl' or (EXO and f) else z)


# ---------------------------------------------------------------- 10. tree walks: parent -> child
WALK = [(d, f) for d in range(DEPTH) for f in ((1, 2, 3, 0) if d else (0,))]
TN = lambda d, f, t, z, p, r: g(f'T{d}{f}_{t % 360}{"+" if z > 0 else "-"}{p}{r}')
made = {}                                                                     # (d,f) -> {glyph: (turn,z)}
root0 = TN(0, 'r', 0, 1, 0, 0)
made[0, 'r'] = {root0: (0, 1)}
subst({A(0, 'r', o): root0 for o in (1, 2, 3)})
Tz = lambda dd, z: [x for (d, f), m in made.items() if d == dd for x, (_, zz) in m.items() if zz == z]
for d, f in WALK:
    pd = d - 1 if f else d
    here, rules = {}, []
    made[d, f] = here
    for t in GTYPES:
        for l, z in product((0, 1), (1, -1)):
            r = turn(t, z, f)
            if r is None: continue
            ring_ = int(f == 0 and t[:2] in ('op', 'in', 'fu'))
            n = TN(d, f, r[0], r[1], l, ring_); here[n] = (r[0] % 360, r[1])
            rules.append((t, l, z, n))
    rr = [(([GT(l, pd, t)], Tz(pd, z)), {A(d, f, o): n for o in (1, 2, 3)}, ()) for t, l, z, n in rules]
    par = [GT(l, pd, t) for l in (0, 1) for t in GTYPES] + Tz(pd, 1) + Tz(pd, -1)
    ctx(rr, ms=set(par) | {A(d, f, o) for o in (1, 2, 3)} | (set() if f == 0 else set()))
allT = {x: v for m in made.values() for x, v in m.items()}
# bond: order, parent labelled, drawn inside a ring, own label
B1 = lambda o, p, c: g(f'b{o}{p}{c}')
Lbl, LblAll = list(LABEL), [x for x in order if x.startswith('LH_')]
rules = []
for p, r, c, z in product((0, 1), (0, 1), (0, 1), (1, -1)):
    tset = [x for x in allT if x[-2:] == f'{p}{r}' and x != root0 and allT[x][1] == z]
    m = {B0(1): B1('1', p, c), B0(2): B1('2c' if not r else '2r' if z > 0 else '2s', p, c), B0(3): B1('3', p, c)}
    rules.append(((tset,), m, (Lbl if c else [x for x in LblAll if x not in LABEL],)))
ctx([(([root0],), {B0(o): DEL for o in (1, 2, 3)}, ())] + rules, ms=set(allT) | {B0(o) for o in (1, 2, 3)} | set(LblAll))
subst({DEL: []})
# label side: where the hydrogens go, relative to the incoming heading
LO = lambda x, o: g(f'{x}@{o}')
offs = {0: [], 180: [], -60: [], 60: []}
rules = []
for t in GTYPES:
    gs = [GT(l, d, t) for l, d in ld]
    if t == 'c_end': rules.append(((gs,), 0))
    elif t == 'c_alone': rules.append(((gs,), 'alone'))
    elif t[0] != 'c' or t[:2] == 'cl': rules += [((gs, [x for x in allT if allT[x][1] == z]), 270 if '_r' in t else -60 * z) for z in (1, -1)]
    else:
        rules += [((gs, [root0]), 180)] + [((gs, [x for x in allT if allT[x][1] == z]), -60 * z) for z in (1, -1)]
allGT = [GT(l, d, t) for l, d in ld for t in GTYPES]
ctx([(b, {x: LO(x, o) for x in Lbl if LABEL[x][1] or LABEL[x][2] or o == 0 or True}, ()) for b, o in rules], ms=set(allT) | set(allGT) | set(Lbl))
# ring closures: first closer turns inside its ring, a second one on the same atom turns across both rings
KT = lambda t, s, a, w, c, z=1: g(f'K{t * z % 360}_{s}{a}{w}{c}{"+" if z > 0 else "-"}')
OPEN = g('opened')
rz = lambda s=None: [RZ(l, q, a, w) for l in Lv for q in SIZES for a in (0, 1) for w in (0, 1) if s in (None, q)]
kt = lambda s, z: [KT(360 // s, s, a, w, c, z) for a in (0, 1) for w in (0, 1) for c in (0, 1)]
rules = [((kt(s1, z),), {RZ(l, s, a, w): KT(360 // s + 360 // s1 - 180, s, a, w, 2, z) for l in Lv for s in SIZES for a in (0, 1) for w in (0, 1)}, ()) for s1 in SIZES for z in (1, -1)]
gl_ = [[GT(l, d, t) for d in range(DEPTH) for t in GTYPES] for l in (0, 1)]
rules += [((gl_[c], [x for x in allT if allT[x][1] == z]), {RZ(l, s, a, w): KT(360 // s, s, a, w, c, z) for l in Lv for s in SIZES for a in (0, 1) for w in (0, 1)}, ()) for c in (0, 1) for z in (1, -1)]
ctx(rules, ms=set(allGT) | set(allT) | set(rz()) | {x for s in SIZES for z in (1, -1) for x in kt(s, z)})
subst({x: [] for l in Lv for x in RSa(l)} | {x: [OPEN] for l in Lv for x in ROl(l)})

# headings: child = parent + turn
Hd = lambda d, f, h: g(f'H{d}{f}_{h % NH}')
subst({root0: Hd(0, 'r', -30 // STEP)})
Hs = lambda d, h=None: [Hd(d, f, i) for f in F if f != 'r' or d == 0 for i in (range(NH) if h is None else [h]) if f != 'r' or i % NH == 55]
for d, f in WALK:
    pd = d - 1 if f else d
    ctx([((Hs(pd, h),), {x: Hd(d, f, h + t // STEP) for x, (t, _) in made[d, f].items()}, ()) for h in range(NH)], ms=set(Hs(pd)) | set(made[d, f]))
Hany = {h: [x for d in range(DEPTH) for x in Hs(d, h) if h != 55 or True] for h in range(NH)}
Hall = {x for v in Hany.values() for x in v}
# bonds and labels read their own atom's heading
BF = lambda h, o, p, c, w='': g(f'bond{w}{h % NH}_{o}{p}{c}')      # w: x / y = first / second ring closure
B1s = [(o, p, c) for o in ('1', '2c', '2r', '2s', '3') for p in (0, 1) for c in (0, 1)]
ctx([((Hany[h],), {B1(*b): BF(h, *b) for b in B1s}, ()) for h in range(NH)], ms=Hall | {B1(*b) for b in B1s})


def side(h, o, e):
    if o == 'alone': return 'l' if e in 'OS' else 'r'
    a = (h * STEP + o) % 360
    return 'r' if a <= 48 or a >= 312 else 'u' if a < 132 else 'l' if a <= 228 else 'd'


LF = lambda x, s: g(f'{x}.{s}')
los = [(x, o) for x in Lbl for o in (0, 'alone', 270, 180, 60, -60) if f'{x}@{o}' in seen]
ctx([((Hany[h],), {LO(x, o): LF(x, side(h, o, LABEL[x][0]) if LABEL[x][1] or LABEL[x][2] else 'r') for x, o in los}, ()) for h in range(NH)],
    ms=Hall | {LO(*q) for q in los})
Ks = [x for x in order if x[0] == 'K' and '_' in x]
CIRC = lambda h, s, w: g(f'circ{w}{h % NH}_{s}')
closure = {}
rules = []
for h in range(NH):
    m = {}
    for x in Ks:
        t, r = x[1:].split('_'); z = r[-1]; s, a, w, c = map(int, r[:-1])
        # closing bond runs from the opener to this atom, so its heading is reversed; own-label trim: c==2 -> unlabelled fusion atom
        b = BF(h + int(t) // STEP + NH // 2, '1', w, int(c == 1), 'y' if c == 2 else 'x')
        m[x] = [b, CIRC(h + int(t) // STEP, s, ('y' if c == 2 else 'x') + z)] if a else [b]
    rules.append(((Hany[h],), m, ()))
ctx(rules, ms=Hall | set(Ks))

# ---------------------------------------------------------------- 11. horizontal extent, so the line reserves the right width
XR = range(XMIN, XMAX + 1)
Xd = lambda d, f, v: g(f'Xd{d}{f}_{v}')
XP = lambda d, v: g(f'X{d}_{v}')
dx = lambda h: round(math.cos(math.radians(h * STEP)) * BOND / XU)
rules = [(([Hd(0, 'r', 55)],), {X0: XP(0, 0)}, ())]
for d, f in WALK:
    for v in range(-7, 8):
        hs = [Hd(d, f, h) for h in range(NH) if dx(h) == v]
        rules.append(((hs,), {X0: Xd(d, f, v)}, ()))
ctx(rules, ms=Hall | {X0})
for d, f in WALK:
    pd = d - 1 if f else d
    ctx([(([XP(pd, p)],), {Xd(d, f, v): XP(d, p + v) for v in range(-7, 8) if XMIN <= p + v <= XMAX}, ()) for p in XR],
        ms={XP(pd, p) for p in XR} | {Xd(d, f, v) for v in range(-7, 8)})
E_, S_ = (lambda v: g(f'END_{v}', True)), (lambda v: g(f'START_{v}', True))
subst({END: g('ENDm')}); ENDM = 'ENDm'
EM, SM = (lambda v: g(f'em{v}')), (lambda v: g(f'sm{v}'))
at_v = lambda v: {XP(d, v) for d in range(DEPTH)}

# ---------------------------------------------------------------- 12. verdict: anything left over means unsupported
good = set(Hall) | {x for x in seen if x.startswith(('bond', 'circ')) or x in (OPEN, ENDM)} | {LF(x, s) for x in Lbl for s in 'rlud'} | \
    {XP(d, v) for d in range(DEPTH) for v in XR} | {x for x in LblAll if x not in LABEL} | set(allGT) | {x for x in seen if x[0] in 'PQ' and x[1:].isdigit()}
trash = {x for x in LblAll if x not in LABEL} | set(allGT) | {x for x in seen if x[0] in 'PQ' and x[1:].isdigit()}
bad = [x for x in order if x not in good and x not in base and x not in (V, VBAD, GO)]
ctx([((), {V: VBAD}, (bad,))], ms=set(bad) | {V, ENDM})
subst({x: [] for x in trash})
ctx([(([V],), {x: [] for x in ts}, ())], ms=[V, VBAD], flag=0)
marks_now = [x for x in order if x not in base and x not in (V, VBAD)]
ctx([(([VBAD],), {x: [] for x in marks_now}, ())])
# widest atom to the right and left, found by asking about each column in turn
for v in range(0, XMAX + 1):
    ctx([((at_v(v),), {ENDM: EM(v)} | {EM(u): EM(v) for u in range(v)}, ())], ms=at_v(v) | {ENDM, V} | {EM(u) for u in range(v)})
for v in range(0, XMIN - 1, -1):
    ctx([((), {V: SM(v)} | {SM(u): SM(v) for u in range(v + 1, 1)}, (at_v(v),))], ms=at_v(v) | {V} | {SM(u) for u in range(v, 1)} | {EM(u) for u in range(XMAX + 1)})
subst({EM(v): E_(v) for v in range(XMAX + 1)} | {SM(v): S_(v) for v in range(XMIN, 1)} | {VBAD: []} | {XP(d, v): [] for d in range(DEPTH) for v in XR})


# ================================================================ glyph shapes
def seg(x0, y0, x1, y1): return [('L', x0, y0, x1, y1)]


def bond_glyph(h, o, p, c):
    """Drawn from this atom (0,0) back towards its parent."""
    a = math.radians(h * STEP); ux, uy = -math.cos(a), -math.sin(a); nx, ny = -uy, ux
    trim = lambda ang: 175 if abs(math.cos(ang)) > .5 else 190
    s, e = (trim(a) if c else 0), BOND - (trim(a) if p else 0)
    ln = lambda off, s, e: seg(ux * s + nx * off, uy * s + ny * off + MID, ux * e + nx * off, uy * e + ny * off + MID)
    if o == '1': L = [ln(0, s, e)]
    elif o == '2c': L = [ln(48, s, e), ln(-48, s, e)]
    elif o == '3': L = [ln(0, s, e), ln(92, s + 30 * (not c), e - 30 * (not p)), ln(-92, s + 30 * (not c), e - 30 * (not p))]
    else: L = [ln(0, s, e), ln(-105 if o == '2r' else 105, max(s, 85), min(e, BOND - 85))]      # inner line on the ring's side
    return tt(stroke_path(L, 22))


def text_path(parts):
    """parts: (char, x, y, scale)."""
    out = pathops.Path()
    from fontTools.pens.transformPen import TransformPen
    for ch, x, y, s in parts:
        q = stroke_path(SK[ch][1], 27 / s); m = pathops.Path(); q.draw(TransformPen(m.getPen(), (s, 0, 0, s, x, y)))
        out = pathops.op(out, m, pathops.PathOp.UNION)
    out.convertConicsToQuads(.1)
    return out


def label_path(el, h, c, s):
    sc, gap = .55, 88
    wd = lambda ch, q: SK[ch][0] * q
    y = MID - 280 * sc
    w = sum(wd(ch, sc) for ch in el) + gap * (len(el) - 1)
    x0, parts = -wd(el[0], sc) / 2, []
    cur = x0
    for ch in el: parts.append((ch, cur, y, sc)); cur += wd(ch, sc) + gap
    left = x0
    if h:
        hw, nw = wd('H', sc), (wd(str(h), .34) + 70 if h > 1 else 0)
        if s == 'l': hx = left - gap - nw - hw; hy = y; left = hx
        elif s in 'ud': hx = -hw / 2; hy = y + (430 if s == 'u' else -430)
        else: hx = cur; hy = y; cur += hw + gap + nw
        parts.append(('H', hx, hy, sc))
        if h > 1: parts.append((str(h), hx + hw + 72, hy - 85, .34))
    if c:
        q = {'p': '+', 'm': '-'}[c]
        parts.append((q, left - 70 - wd(q, .4) if s == 'l' else cur - 10, y + 210, .4))
    return text_path(parts)


# Element colours: (on light paper, on dark). Carbon and bonds keep the text colour.
COLOUR = {'N': ('#2458D6', '#7FA8FF'), 'O': ('#CF2020', '#FF7A70'), 'S': ('#856500', '#E6C229'), 'P': ('#B34D00', '#FF9F45'), 'F': ('#0B7A67', '#4FD6BD'),
          'Cl': ('#1C7C2C', '#6FD873'), 'Br': ('#8C3B1F', '#E09070'), 'I': ('#7A2FB5', '#C89BFF'), 'B': ('#B0327D', '#FF8FCB')}
ELS = list(COLOUR)


def drawing(v):
    """A stored drawing, in the same bonds and letters: ({None or element: path}, width)."""
    from fontTools.pens.transformPen import TransformPen
    atoms, bonds, M = v['atoms'], v['bonds'], 420
    pos = [(x + M, y) for *_, x, y in atoms]
    named = lambda i: atoms[i][0] != 'C' or atoms[i][2] != 0
    lines, solid = [], pathops.Path()
    for i, j, o, sd, w in bonds:
        (x0, y0), (x1, y1) = pos[i], pos[j]; D = math.dist(pos[i], pos[j]); ux, uy = (x1 - x0) / D, (y1 - y0) / D; nx, ny = -uy, ux
        cut = min(185, D * .32); a, b = cut * named(i), D - cut * named(j)
        P_ = lambda t, off: (x0 + ux * t + nx * off, y0 + uy * t + ny * off + MID)
        ln = lambda off, a, b: seg(*P_(a, off), *P_(b, off))
        if w == 'w':
            q = pathops.Path(); pen = q.getPen(); pts = [P_(a, -12), P_(b, -75), P_(b, 75), P_(a, 12)]
            pen.moveTo(pts[0]); [pen.lineTo(z) for z in pts[1:]]; pen.closePath(); q.simplify(fix_winding=True); q.draw(solid.getPen())
        elif w == 'h': lines += [seg(*P_(t, -(14 + 61 * (t - a) / (b - a))), *P_(t, 14 + 61 * (t - a) / (b - a))) for t in (a + (b - a) * k / 6 for k in range(7))]
        elif o == 1: lines.append(ln(0, a, b))
        elif o == 3: lines += [ln(0, a, b), ln(92, a + 30, b - 30), ln(-92, a + 30, b - 30)]
        elif sd == 0: lines += [ln(48, a, b), ln(-48, a, b)]
        else: lines += [ln(0, a, b), ln(105 * sd, max(a, 85), min(b, D - 85))]
    overlay(lines, 22).draw(solid.getPen()); out = {None: solid}
    for i, (el, h, c, *_) in enumerate(atoms):
        if not named(i): continue
        dirs = [math.degrees(math.atan2(pos[b if a == i else a][1] - pos[i][1], pos[b if a == i else a][0] - pos[i][0])) for a, b, *_ in bonds if i in (a, b)]
        room = lambda s: min((abs((d - {'r': 0, 'l': 180, 'u': 90, 'd': -90}[s] + 180) % 360 - 180) for d in dirs), default=180)
        s = next((s for s in 'rl' if room(s) >= 89), None) or max('rlud', key=room)
        q = pathops.Path(); label_path(el, h, {1: 'p', -1: 'm', 0: ''}[c], s).draw(TransformPen(q.getPen(), (1, 0, 0, 1, *pos[i])))
        q.convertConicsToQuads(.1); q.draw(out.setdefault(el, pathops.Path()).getPen())
    return out, max(x for x, _ in pos) + M


def build(out='dist/Valence'):
    layers, extra = {}, {}
    for x, v in DRAWN.items():
        parts, w = drawing(v); whole = pathops.Path(); layers[x] = []
        for el, q in parts.items():
            y = g(f'{x}.{el or "bonds"}', True); extra[y] = (tt(q), 0); q.draw(whole.getPen())
            layers[x].append((y, 0xFFFF if el is None else ELS.index(el)))
        extra[x] = (tt(whole), round(w))
    glyphs = {x: Glyph() for x in order}
    adv = {x: 0 for x in order}
    adv['space'] = 340; adv['.notdef'] = 400
    for c in CHARS:
        glyphs[T[c]] = tt(stroke_path(SK[c][1], 40), .9, 85); adv[T[c]] = round(SK[c][0] * .9 + 170)
    for x in order:
        if x.startswith('bond'):
            h, r = x[4:].lstrip('xy').split('_'); glyphs[x] = bond_glyph(int(h), r[:-2], int(r[-2]), int(r[-1]))
        elif x.startswith('circ'):
            h, s = x[6:].split('_'); s = int(s); sg = 1 if x[5] == '+' else -1; a = math.radians(int(h) * STEP)
            ap, half_ = BOND / 2 / math.tan(math.pi / s), BOND / 2          # centre: along the closing bond, then left
            cx, cy = math.cos(a) * half_ - sg * math.sin(a) * ap, math.sin(a) * half_ + sg * math.cos(a) * ap
            r = ap * .62
            glyphs[x] = tt(stroke_path([rect(cx - r, cy - r + MID, cx + r, cy + r + MID, r - .01)], 20))
        elif x.startswith('LH_') and x[-2:] in ('.r', '.l', '.u', '.d'): 
            glyphs[x] = tt(label_path(*LABEL[x[:-2]], x[-1])); el = LABEL[x[:-2]][0]
            if el in ELS: layers[x] = [(x, ELS.index(el))]
        elif x.startswith('END_'): adv[x] = round(int(x[4:]) * XU + 420)
        elif x.startswith('START_'): adv[x] = round(-int(x[6:]) * XU + 420)
    glyphs[OPEN] = tt(stroke_path([rect(-55, MID - 55, 55, MID + 55, 54.9)], 14))
    for x, (q, w) in extra.items(): glyphs[x], adv[x] = q, w
    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({ord(c): T[c] for c in CHARS} | {32: 'space', 160: 'space'})
    fb.setupGlyf(glyphs); gt = fb.font['glyf']
    fb.setupHorizontalMetrics({x: (adv[x], getattr(gt[x], 'xMin', 0) or 0) for x in order})
    fb.setupHorizontalHeader(ascent=1000, descent=-300)
    fb.setupNameTable({'familyName': 'Valence', 'styleName': 'Regular', 'version': 'Version 1.000', 'description': 'Draws molecules from SMILES, inside GSUB and GPOS.'})
    fb.setupOS2(sTypoAscender=1000, sTypoDescender=-300, sTypoLineGap=0, usWinAscent=1000, usWinDescent=300)
    fb.setupPost(keepGlyphNames=False)
    rgb = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)
    fb.setupCOLR(layers, version=0)
    fb.setupCPAL([[rgb(COLOUR[e][k]) for e in ELS] for k in (0, 1)], paletteTypes=[1, 2])       # usable on light, on dark
    f = fb.font; gid = f.getReverseGlyphMap()
    cv = {}

    def cov(gs):
        key = frozenset(gs)
        if key not in cv:
            c = ot.Coverage(); c.glyphs = sorted(key, key=gid.get); cv[key] = c
        return cv[key]
    lks = helpers + main_l
    idx = {id(l): n for n, l in enumerate(lks)}

    def make(L):
        o = ot.Lookup(); o.LookupFlag, o.LookupType = L.flag, 7
        if L.ms is not None: o.MarkFilteringSet = L.ms
        subs = []
        if L.kind == 1: s = ot.SingleSubst(); s.mapping = L.map; subs.append(s)
        elif L.kind == 2: s = ot.MultipleSubst(); s.mapping = {a: [b] if isinstance(b, str) else list(b) for a, b in L.map.items()}; subs.append(s)
        elif L.kind == 4:
            s = ot.LigatureSubst(); s.ligatures = {}
            for seq, x in sorted(L.map.items(), key=lambda q: -len(q[0])):
                q = ot.Ligature(); q.Component, q.CompCount, q.LigGlyph = list(seq[1:]), len(seq), x; s.ligatures.setdefault(seq[0], []).append(q)
            subs.append(s)
        elif L.kind == 'names':
            o.LookupType = 7
            for b, i, l, acts in L.subs:
                s = ot.ChainContextSubst(); s.Format = 3
                s.BacktrackCoverage, s.InputCoverage, s.LookAheadCoverage = ([cov(x) for x in q] for q in (b, i, l))
                s.BacktrackGlyphCount, s.InputGlyphCount, s.GlyphCount, s.LookAheadGlyphCount = len(b), len(i), len(i), len(l)
                s.SubstLookupRecord = []
                for n, act in acts: q = ot.SubstLookupRecord(); q.SequenceIndex, q.LookupListIndex = n, idx[id(act)]; s.SubstLookupRecord.append(q)
                s.SubstCount = len(acts); subs.append(s)
        else:
            for (b, i, l), act in zip(L.subs, L.acts):
                s = ot.ChainContextSubst(); s.Format = 3
                s.BacktrackCoverage, s.InputCoverage, s.LookAheadCoverage = [cov(x) for x in b], [cov(i)], [cov(x) for x in l]
                s.BacktrackGlyphCount, s.InputGlyphCount, s.GlyphCount, s.LookAheadGlyphCount = len(b), 1, 1, len(l)
                s.SubstLookupRecord = []
                if act:
                    q = ot.SubstLookupRecord(); q.SequenceIndex, q.LookupListIndex = 0, idx[id(act)]; s.SubstLookupRecord = [q]
                s.SubstCount = len(s.SubstLookupRecord); subs.append(s)
        o.SubTable = []
        for s in subs:
            x = ot.ExtensionSubst(); x.Format, x.ExtensionLookupType, x.ExtSubTable = 1, 6 if L.kind == 'names' else L.kind, s; o.SubTable.append(x)
        o.SubTableCount = len(subs)
        return o

    def table(cls, lookups, feats):
        t = cls(); t.Version = 0x00010000
        t.LookupList = ot.LookupList(); t.LookupList.Lookup = lookups; t.LookupList.LookupCount = len(lookups)
        fl = t.FeatureList = ot.FeatureList(); fl.FeatureRecord = []
        for tag in sorted(feats):
            r = ot.FeatureRecord(); r.FeatureTag = tag; q = r.Feature = ot.Feature(); q.FeatureParams = None
            q.LookupListIndex, q.LookupCount = feats[tag], len(feats[tag]); fl.FeatureRecord.append(r)
        fl.FeatureCount = len(feats)
        sl = t.ScriptList = ot.ScriptList(); sl.ScriptRecord = []
        for tag in ('DFLT', 'latn'):
            r = ot.ScriptRecord(); r.ScriptTag = tag; s = r.Script = ot.Script(); s.LangSysRecord, s.LangSysCount = [], 0
            y = s.DefaultLangSys = ot.DefaultLangSys(); y.LookupOrder, y.ReqFeatureIndex = None, 0xFFFF
            y.FeatureIndex, y.FeatureCount = list(range(len(feats))), len(feats); sl.ScriptRecord.append(r)
        sl.ScriptCount = 2
        return t
    f['GSUB'] = newTable('GSUB')
    f['GSUB'].table = table(ot.GSUB, [make(L) for L in lks], {'calt': list(range(len(helpers), len(lks)))})
    # GPOS: each atom hangs from its parent; drawings hang from their atom
    pos = []
    zero = otl.buildAnchor(0, 0)

    def mkmk(marks, bases, ms):
        st = otl.buildMarkMarkPosSubtable({m: (0, a) for m, a in marks.items()}, {b: {0: zero} for b in bases}, gid) if hasattr(otl, 'buildMarkMarkPosSubtable') else \
            otl.buildMarkBasePosSubtable({m: (0, a) for m, a in marks.items()}, {b: {0: zero} for b in bases}, gid)
        if isinstance(st, ot.MarkBasePos):
            n = ot.MarkMarkPos(); n.Format = 1; n.Mark1Coverage, n.Mark2Coverage = st.MarkCoverage, st.BaseCoverage
            n.ClassCount, n.Mark1Array = st.ClassCount, st.MarkArray
            n.Mark2Array = ot.Mark2Array(); n.Mark2Array.Mark2Record = []
            for r in st.BaseArray.BaseRecord:
                q = ot.Mark2Record(); q.Mark2Anchor = r.BaseAnchor; n.Mark2Array.Mark2Record.append(q)
            n.Mark2Array.Mark2Count = len(n.Mark2Array.Mark2Record); st = n
        o = ot.Lookup(); o.LookupFlag, o.LookupType, o.MarkFilteringSet = 0x10, 9, markset(ms)
        x = ot.ExtensionPos(); x.Format, x.ExtensionLookupType, x.ExtSubTable = 1, 6, st
        o.SubTable, o.SubTableCount = [x], 1; pos.append(o)
    vec = lambda h: otl.buildAnchor(-round(BOND * math.cos(math.radians(h * STEP))), -round(BOND * math.sin(math.radians(h * STEP))))
    for d, fi in WALK:
        kids = {Hd(d, fi, h): vec(h) for h in range(NH)}
        pd = d - 1 if fi else d
        mkmk(kids, Hs(pd), set(Hs(pd)) | set(kids))
    drawn = [[x for x in order if x.startswith('bond') and x[4].isdigit()]] + [[x for x in order if x.startswith(q)] for q in ('bondx', 'bondy', 'circx', 'circy')] + [
             [x for x in order if x.startswith('LH_') and x[-2:] in ('.r', '.l', '.u', '.d')] + [OPEN]]
    for ds in drawn: mkmk({x: zero for x in ds}, Hall, set(Hall) | set(ds))
    f['GPOS'] = newTable('GPOS'); f['GPOS'].table = table(ot.GPOS, pos, {'mkmk': list(range(len(pos)))})
    f['GDEF'] = newTable('GDEF'); q = f['GDEF'].table = ot.GDEF(); q.Version = 0x00010002
    q.AttachList = q.LigCaretList = q.MarkAttachClassDef = None
    q.GlyphClassDef = ot.GlyphClassDef(); q.GlyphClassDef.classDefs = {x: 2 if x == 'space' else 1 if x in base else 3 for x in order}      # a space must stop every search
    s = q.MarkGlyphSetsDef = ot.MarkGlyphSetsDef(); s.MarkSetTableFormat = 1
    s.Coverage = [cov(m) for m in marksets]; s.MarkSetCount = len(marksets)
    f.save(out + '.ttf'); f.flavor = 'woff2'; f.save(out + '.woff2')
    print(f'{len(order)} glyphs, {len(main_l)} passes + {len(helpers)} helpers, {sum(len(L.subs) for L in main_l)} rules, {len(marksets)} mark sets')


if __name__ == '__main__':
    build()
