"""Refrain: lines split by a slash are set as a verse, and lines that rhyme share a colour and a letter."""
import json
from kit import *

LINES, COLS, W, LEAD, Kz = 8, 46, 400, 760, .72
CLS = {w: i for w, i in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rhymes.json'))).items() if len(w) > 1 or w in 'ia'}
COL = ['orange', 'blue', 'green', 'purple', 'pink', 'teal', 'amber', 'red']; low = 'abcdefghijklmnopqrstuvwxyz'


def make():
    f = Font('Refrain', 'Finds and colours the rhymes in a verse.', 1000, -300)
    chars = [c for c in PLAIN if c != '/']; T = f.text(chars + ['/']); SL = T['/']; every = [T[c] for c in chars] + ['space']
    DEL, WK, NB, TR, E, S0, END = (f.m(x) for x in 'del wk gap trail E S0 end0'.split())
    N = [f.m(f'n{i}') for i in range(COLS + 1)]; R = [f.m(f'R{i}') for i in range(LINES)]
    K = lambda c, w: f.m(f'k{c}{w}'); mids = [K(c, 'm') for c in low]; firsts = [K(c, 'f') for c in low]; allK = [K(c, w) for c in low for w in 'mfls']
    letter = {T[c]: c.lower() for c in chars if c.lower() in low}
    f.ctx([(([SL],), {'space': DEL}, ()), ((), {'space': DEL}, ([SL],))]); f.subst({DEL: []})
    # 1. every character carries marks: a counter, letter or gap, and a copy of the letter for spelling
    fl = lambda d, v: f.m(f'F{d}_{v}'); close = [E, *[fl(d, 0) for d in range(1, LINES)], S0, R[0]]
    f.ctx([((every + [SL],), {x: None for x in every}, ()), ((), {x: [NB, x] for x in every}, ())])
    f.subst({g: [g, N[0], WK, K(c, 'm')] for g, c in letter.items()} | {x: [x, N[0], NB] for x in every if x not in letter} | {SL: [*close, SL, NB]})
    f.ctx([((), {x: None for x in mids + [NB]}, (every + [E, NB],)), ((), {x: [x, *close, END] for x in mids + [NB]}, ())])
    # 2. spell each word, then swap it for its rhyme class with one ligature
    edge = [NB, E]
    f.ctx([((mids + firsts,), {x: None for x in mids}, ()), ((), {K(c, 'm'): K(c, 'f') for c in low}, ())], ms=mids + firsts + edge)
    f.ctx([((), {x: None for x in mids + firsts}, (mids + firsts,)), ((), {K(c, 'm'): K(c, 'l') for c in low} | {K(c, 'f'): K(c, 's') for c in low}, ())], ms=mids + firsts + edge)
    C = lambda i: f.m(f'C{i}'); ids = sorted(set(CLS.values()))
    f.liga({(K(w[0], 'f'), *[K(c, 'm') for c in w[1:-1]], K(w[-1], 'l')): C(i) for w, i in CLS.items() if len(w) > 1}, ms=allK + edge)
    f.subst({K(w, 's'): C(CLS[w]) for w in 'ia' if w in CLS})
    HI, LO, HX, LX = (lambda i: f.m(f'hi{i // 33}')), (lambda i: f.m(f'lo{i % 33}')), f.m('hiX'), f.m('loX'); allC = [C(i) for i in ids]
    f.ctx([((), {C(i): [HI(i), LO(i)] for i in ids}, ([E],)), ((), {c: DEL for c in allC}, ())], ms=allC + allK + [E]); f.subst({x: [] for x in allK + [DEL]})
    his, los = sorted({HI(i) for i in ids}) + [HX], sorted({LO(i) for i in ids}) + [LX]
    f.ctx([((los,), {E: None}, ()), ((), {E: [HX, LX, E]}, ())], ms=los + [E])
    # 3. does the line d lines back have the same class? compare the two halves of the class number
    for d in range(1, LINES):
        for v, half, none in ((1, his, HX), (2, los, LX)):
            fs = [fl(d, 0), fl(d, 1), fl(d, 2)]         # going back, every line shows its flag and then its half
            f.ctx([(([h], *[fs, half] * (d - 1), fs, [h]), {fl(d, v - 1): fl(d, v)}, ()) for h in half if h != none], ms=half + fs)
    f.subst({fl(d, v): [] for d in range(1, LINES) for v in (0, 1)} | {x: [] for x in his + los})
    oks = [fl(d, 2) for d in range(1, LINES)]
    f.ctx([((oks,), {x: DEL for x in oks}, ())], ms=oks + [S0]); f.subst({DEL: []})
    f.liga({(fl(d, 2), S0): f.m(f'SL{d}') for d in range(1, LINES)}, ms=oks + [S0])
    # 4. colours: a linked line copies its partner, a new line takes the next colour
    st = lambda c, m: f.m(f'st{c}_{m}'); states = [st(c, m) for m in range(LINES) for c in range(m + 1)]; near = lambda m: [st(c, m) for c in range(m + 1)]
    rules = [((near(m),), {S0: st(m + 1, m + 1)}, ()) for m in range(LINES - 1)] + [((), {S0: st(0, 0)}, ())]
    for m in range(LINES):
        for c in range(m + 1):
            rules += [((([st(c, m)],) if d == 1 else (near(m), *[states] * (d - 2), [st(c, q) for q in range(c, m + 1)])), {f'SL{d}': st(c, m)}, ()) for d in range(1, LINES)]
    f.ctx(rules, ms=states + [S0] + [f'SL{d}' for d in range(1, LINES)])
    U = [f.m(f'u{c}') for c in range(LINES)]; Z = f.m('uX')
    for c in range(LINES):
        same = [st(c, m) for m in range(c, LINES)]
        f.ctx([((), {s: U[c] for s in same}, (same,)), (([U[c]],), {s: U[c] for s in same}, ())], ms=same + [U[c]])
    f.subst({s: Z for s in states}); UZ = U + [Z]
    # 5. carry the colour back to the letters of the last word
    G = [f.m(f'g{c}') for c in range(LINES)]; WC = [f.m(f'w{c}') for c in range(LINES)]
    f.ctx([((), {NB: TR}, (*[[NB]] * k, UZ)) for k in range(4)], ms=[NB, WK] + UZ)
    f.ctx([((), {NB: G[c]}, ([U[c]],)) for c in range(LINES)], ms=[NB] + UZ)
    f.ctx([(([G[c], WC[c]],), {WK: WC[c]}, ()) for c in range(LINES)], ms=[NB, WK] + G + WC + UZ)
    # 6. count characters and lines, and stack the lines
    f.ctx([(([N[v]],), {N[0]: N[min(v + 1, COLS)]}, ()) for v in range(1, COLS + 1)] + [((), {N[0]: N[1]}, ())], ms=N + [E])
    ENDS = [END] + [f.m(f'end{v}') for v in range(1, COLS + 1)]
    for v in range(1, COLS + 1): f.ctx([(([N[v]],), {x: ENDS[v] for x in ENDS[:v]}, ())], ms=[N[v]] + ENDS)
    f.ctx([(([R[r]],), {R[0]: R[min(r + 1, LINES - 1)]}, ()) for r in range(LINES)], ms=R)
    M = [WK, NB, TR] + G + WC; p = lambda r, c: f.m(f'p{r}_{c}')
    to = lambda r: {x: p(r, 'X') for x in M if x not in WC} | {WC[c]: p(r, c) for c in range(LINES)}
    f.ctx([(([R[r - 1]],) if r else (), to(r), ()) for r in range(LINES - 1, -1, -1)], ms=M + R)
    face = lambda c, r, x: f.g(f'v{ord(c):02X}_{r}_{x}'); lab = lambda c, r: f.g(f'lab{c}_{r}'); ret = [f.g(f'ret{v}') for v in range(COLS + 1)]
    f.ctx([((), {T[c]: face(c, r, x) for c in [*chars, ' ']}, ([p(r, x)],)) for r in range(LINES) for x in [*range(LINES), 'X']]
          + [((), {T[c]: face(c, r, x) for c in [*chars, ' ']}, ([N[v] for v in range(COLS + 1)], [p(r, x)])) for r in range(LINES) for x in [*range(LINES), 'X']])
    f.ctx([((), {U[c]: lab(c, r) for c in range(LINES)}, ([R[r]],)) for r in range(LINES)], ms=UZ + R)
    f.ctx([(([N[v]],), {x: ret[v] for x in R}, ()) for v in range(COLS + 1)], ms=N + R)
    f.subst({x: [] for x in N + [E, SL, Z] + [p(r, x) for r in range(LINES) for x in [*range(LINES), 'X']]} | {ENDS[v]: f.g(f'fin{v}') for v in range(COLS + 1)})
    for c in chars: f.ink(f'b{ord(c):02X}', W, (scale(SK[c][1], Kz, (W - SK[c][0] * Kz) / 2, 0), 31, None))
    for r in range(LINES):
        for x in [*range(LINES), 'X']:
            f.adv[face(' ', r, x)] = W
            for c in chars: f.comp(face(c, r, x), W, [(f'b{ord(c):02X}', 0, -r * LEAD)], None if x == 'X' else COL[x])
        for c in range(LINES): f.ink(lab(c, r), 0, (txt('ABCDEFGH'[c], 260, -r * LEAD, .5)[0], 26, COL[c]))
    for v in range(COLS + 1): f.adjust[ret[v]] = -v * W or -1; f.adv[f'fin{v}'] = v * W + 560
    return f


DEMO = ['Tyger Tyger, burning bright, / In the forests of the night; / What immortal hand or eye, / Could frame thy fearful symmetry?', 'The woods are lovely, dark and deep, / But I have promises to keep, / And miles to go before I sleep',
        'I ate a pear / Upon the stair / And no one knew / Except for you']


def verify(f, sh):
    import random
    r = random.Random(8); words = list(CLS); by = {}
    for w in words: by.setdefault(CLS[w], []).append(w)
    pairs = 0
    for _ in range(2500):
        L = r.randint(1, LINES); ends = []
        for i in range(L):
            q = r.random(); ends.append(r.choice(by[CLS[r.choice(ends)]]) if ends and q < .5 and any(e in CLS for e in ends) and all(e in CLS for e in ends) else r.choice(words) if q < .9 else 'qzx')
        lines = [' '.join([r.choice(['the', 'cold', 'I', "don't", 'moon', 'zzq', 'night,']) for _ in range(r.randint(0, 4))] + [r.choice([e, e.capitalize(), e.upper()])]) + r.choice(['', '', ',', '.', '!?']) for e in ends]
        g = sh(' / '.join(lines)); cl = [CLS.get(e) for e in ends]; rh = [c is not None and cl.count(c) > 1 for c in cl]
        ltr, seen = [], {}
        for i, c in enumerate(cl): ltr.append(seen.setdefault(c if c is not None else ('x', i), len(seen)))
        want = [(ltr[i], i) for i in range(L) if rh[i]]; got = [tuple(map(int, q[0][3:].split('_'))) for q in g if q[0][:3] == 'lab']
        assert got == want, (lines, cl, got, want)
        chars_ = [q for q in g if q[0][0] == 'v']; text = [(c, i, k) for i, l in enumerate(lines) for k, c in enumerate(l)]; assert len(chars_) == len(text), lines
        for (n_, x, _), (c, i, k) in zip(chars_, text):
            l = lines[i]; core = len(l.rstrip(',.!?')); inw = core - len(ends[i]) <= k < core
            assert n_ == f'v{ord(c):02X}_{i}_{ltr[i] if rh[i] and inw else "X"}' and abs(x - k * W) < 2 * L + 1, (lines, c, i, k, n_, x)
        pairs += sum(rh)
    return f'2,500 random verses with {pairs:,} rhyming lines, using {len(CLS):,} known words'
