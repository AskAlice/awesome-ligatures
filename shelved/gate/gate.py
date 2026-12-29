"""Gate: type a logic formula and get its circuit and truth table."""
from kit import *

V, H, W, LV, YM, DM, ROUNDS = 'ABC', 430, 400, 12, 7, 16, 6
SY = {'0': '0', '1': '1', '!': 'n', '&': 'a', '|': 'o', '(': 'l', ')': 'r'}
bit = lambda c, r: r >> (2 - V.index(c)) & 1


def make():
    f = Font('Gate', 'Draws circuits and truth tables from logic formulas.', 1000, -300)
    T = f.text([c for c in PLAIN if c != '&'] + ['&', '|', '*']); allT = list(T.values())
    HEAD, HG, HN, END, DEL, BAD = (f.m(x) for x in 'head good0 nope0 end del bad'.split())
    sym = {T[c]: c for c in '!&|()'} | {T[c]: c.upper() for c in 'ABCabc'} | {T['+']: '|', T['*']: '&'}
    k = {c: f.m('k' + n) for c, n in zip('ABC!&|()', ['A', 'B', 'C', 'not', 'and', 'or', 'l', 'r'])}; kinds = list(k.values())
    # 1. each symbol gets one copy per truth-table row, so eight parsers run side by side without seeing each other
    e = lambda r, c: f.m(f'e{r}{SY[c]}')
    f.ctx([((allT,), {x: None for x in allT}, ()), ((), {x: [HEAD, x] for x in allT}, ())])
    f.subst({g: [g, k[c]] + [e(r, str(bit(c, r)) if c in V else c) for r in range(8)] for g, c in sym.items()} | {g: [g, BAD] for g in allT if g not in sym and g != 'space'})
    body = allT + [x for x in f.order if x in f.marks]
    f.ctx([((), {x: None for x in body}, (body,)), ((), {x: [x, END] for x in body}, ())])
    out = lambda r, v: f.m(f'out{r}{v}'); outs = [out(r, v) for r in range(8) for v in (0, 1)]
    for r in range(8):
        z, ms = (e(r, '0'), e(r, '1')), [e(r, c) for c in SY]; n, a, o, l, rr = (e(r, c) for c in '!&|()')
        ors = {(z[p], o, z[q]): z[p | q] for p in (0, 1) for q in (0, 1)}; tri = [list(z), [o], list(z)]
        for _ in range(ROUNDS):
            f.liga({(l, v, rr): v for v in z}, ms=ms)
            for _ in range(2): f.liga({(n, z[0]): z[1], (n, z[1]): z[0]}, ms=ms)
            for _ in range(3): f.liga({(z[p], a, z[q]): z[p & q] for p in (0, 1) for q in (0, 1)}, ms=ms)
            for _ in range(3): f.ctx([(([a],), tri, (), {}), ((), tri, ([a],), {}), ((), tri, (), {0: ors})], ms=ms)
        # finished only if a single value is left
        f.ctx([((ms,), {x: BAD for x in ms}, ()), ((), {x: BAD for x in ms}, (ms,)), ((), {z[0]: out(r, 0), z[1]: out(r, 1)}, ()), ((), {x: BAD for x in ms}, ())], ms=ms + [BAD])
    f.ctx([((), {HEAD: HN}, ([BAD],))], ms=[HEAD, BAD]); f.ctx([((), {HEAD: HG}, (outs,)), ((), {HEAD: HN}, ())], ms=[HEAD] + outs)
    f.subst({BAD: []}); f.ctx([(([HN],), {END: DEL}, ())], ms=[HN, END])
    f.ctx([(([HN, DEL],), {x: DEL for x in kinds + outs}, ())], ms=[HN, DEL] + kinds + outs)
    # a finished formula hides its text
    SW = f.m('sw'); f.ctx([(([HG, SW] + kinds + outs,), {x: SW for x in allT}, ())]); f.subst({SW: [], DEL: []})
    # 2. levels: bracket depth, then precedence; unused levels are squeezed out
    P = [f.m(f'p{d}') for d in range(4)]; tok = lambda l, y=1: f.m(f't{l}_{y}'); leaf = {c: f.m('leaf' + c) for c in V}; leaves = list(leaf.values())
    f.ctx([(([P[d]],), {k['(']: P[min(d + 1, 3)], k[')']: P[max(d - 1, 0)]}, ()) for d in range(4)] + [((), {k['(']: P[1], k[')']: P[0]}, ())], ms=P + [k['('], k[')']])
    PR = {'|': 0, '&': 1, '!': 2}
    f.ctx([(([P[d]],), {k[c]: tok(3 * d + PR[c]) for c in PR}, ()) for d in range(4)] + [((), {k[c]: tok(PR[c]) for c in PR}, ())], ms=P + [k[c] for c in PR])
    f.subst({x: [] for x in P} | {k[c]: leaf[c] for c in V})
    ALL = lambda ls: [tok(l, y) for l in ls for y in range(1, YM + 1)]; FY = f.m('yes'); tmp = lambda l, y: f.m(f'T{l}_{y}')
    for l in range(1, LV):
        up = range(l); tm = [tmp(q, y) for q in up for y in range(2, YM + 1)]
        f.ctx([((), {HG: [HG, FY]}, (ALL([l]),))], ms=[HG] + ALL([l]))
        f.ctx([(([FY] + tm,), {tok(q, y): tmp(q, min(y + 1, YM)) for q in up for y in range(1, YM + 1)}, ())], ms=[FY] + ALL(up) + tm)
        f.subst({tmp(q, y): tok(q, y) for q in up for y in range(2, YM + 1)} | {FY: []})
    # 3. wires. Every token carries two probes: one looks left past deeper gates, one looks right.
    # A token's parent is the deeper of the two gates found; equal gates in a row chain to the right.
    QL, QR = (lambda m: f.m(f'ql{m}')), (lambda m: f.m(f'qr{m}')); ANY = ALL(range(LV)); own = lambda m: ALL([m]) if m < LV else leaves
    f.subst({x: [QL(m), x, QR(m)] for m in range(LV + 1) for x in own(m)})
    # the left probe: nearest shallower gate, how far, and how high
    LF, RF = (lambda l, y: f.m(f'L{l}_{y}')), (lambda l, y: f.m(f'R{l}_{y}')); NOL, NOR = f.m('noL'), f.m('noR'); every = ANY + leaves
    for m in range(LV + 1):
        un = m % 3 == 2 and m < LV; Lsee = range(m + un); Rsee = range(m + (m < LV and not un))
        f.ctx([(([tok(l, y)],), {QL(m): LF(l, y)}, ()) for l in Lsee for y in range(1, YM + 1)] + [((), {QL(m): NOL}, ())], ms=ALL(Lsee) + [QL(m)])
        f.ctx([((), {QR(m): RF(l, y)}, ([tok(l, y)],)) for l in Rsee for y in range(1, YM + 1)] + [((), {QR(m): NOR}, ())], ms=ALL(Rsee) + [QR(m)])
    LA, RA = (lambda l: [LF(l, y) for y in range(1, YM + 1)]), (lambda l: [RF(l, y) for y in range(1, YM + 1)])
    # keep the deeper side; on a tie the left one
    f.ctx([((), {x: DEL for x in LA(l)}, (every, [x for q in range(l + 1, LV) for x in RA(q)])) for l in range(LV)])
    f.ctx([((every, [x for l in range(LV) for x in LA(l)]), {x: DEL for l in range(LV) for x in RA(l)}, ())])
    f.subst({NOL: [], NOR: [], DEL: []})
    # how far away is that gate? every token between is deeper
    wl = {(s, d, y): f.m(f'{s}w_{d}_{y}') for s in 'LR' for d in range(1, DM) for y in range(1, YM + 1)}
    for l in range(LV):
        mid = ALL(range(l + 1, LV)) + leaves; there = ALL([l])
        f.ctx([((*[mid] * (d - 1), there), {LF(l, y): wl['L', d, y] for y in range(1, YM + 1)}, ()) for d in range(1, DM)], ms=every + LA(l))
        f.ctx([((), {RF(l, y): wl['R', d, y] for y in range(1, YM + 1)}, (*[mid] * (d - 1), there)) for d in range(1, DM)], ms=every + RA(l))
    # 4. pictures: gate or input, plus the wire up and across to its parent
    wire = lambda s, d, y, z: f.g(f'w{s}{d}_{y}_{z}'); hgt = {0: leaves} | {z: [tok(l, z) for l in range(LV)] for z in range(1, YM + 1)}
    f.ctx([((), {wl['L', d, y]: wire('L', d, y, z) for d in range(1, DM) for y in range(max(z, 1), YM + 1)}, (hgt[z],)) for z in range(YM + 1)] + [((hgt[z],), {wl['R', d, y]: wire('R', d, y, z) for d in range(1, DM) for y in range(max(z, 1), YM + 1)}, ()) for z in range(YM + 1)])
    base = 80
    yy = lambda z: base + z * H
    for d in range(1, DM):
        for y in range(1, YM + 1):
            for z in range(y + 1):
                # the left wire is drawn before its token, the right one after it
                for s, x, sg in (('L', W / 2, -1), ('R', -W / 2, 1)):
                    x1 = x + sg * d * W - sg * 118
                    f.ink(wire(s, d, y, z), 0, ([line((x, yy(z) + (110 if z else 100)), (x, yy(y)), (x1, yy(y)))] if z < y else [line((x + sg * 118, yy(y)), (x1, yy(y)))], 15, 'grey'))
    gate = lambda c, z: f.g(f'G{"noa"["!|&".index(c)]}{z}')
    for c, col in zip('!|&', ('red', 'orange', 'blue')):
        q, w = ([line((0, 20), (0, 148))], 0) if c == '|' else txt(c, 0, 0, .3)
        for z in range(1, YM + 1): f.ink(gate(c, z), W, ([rect(W / 2 - 105, yy(z) - 105, W / 2 + 105, yy(z) + 105, 50)], 14, col), (scale(q, 1, W / 2 - w / 2, yy(z) - 84), 15, col))
    # which inputs are used decides the table; the output is the last column
    tables = [''.join(c for i, c in enumerate(V) if s >> i & 1) for s in range(1, 8)]
    seen_ = lambda s: f.m('u' + (s or '0')); f.subst({END: [seen_('')]})
    for i, c in enumerate(V): f.ctx([(([leaf[c]],), {seen_(s): seen_(s + c) for s in [''] + tables if all(q < c for q in s)}, ())], ms=[leaf[c]] + [seen_(s) for s in [''] + tables])
    cell = lambda s, r, v: f.g(f'tb{s}_{r}_{v}'); SL = [f.m(f'slot{r}') for r in range(8)]; CW, RH = 360, 400
    f.subst({seen_(s): [f.g('head_' + s)] + [SL[r] for r in range(8) if all(c in s or not bit(c, r) for c in V)] + [f.g('tail_' + s)] for s in tables})
    for r in range(8): f.ctx([(([out(r, v)],), {SL[r]: f.m(f'val{r}{v}')}, ()) for v in (0, 1)], ms=[SL[r], out(r, 0), out(r, 1)])
    vals = [f'val{r}{v}' for r in range(8) for v in (0, 1)]; done = lambda s: [cell(s, r, v) for r in range(8) for v in (0, 1)]
    f.ctx([(([f'head_{s}'] + done(s),), {f'val{r}{v}': cell(s, r, v) for r in range(8) for v in (0, 1)}, ()) for s in tables])
    for s in tables:
        rows = [r for r in range(8) if all(c in s or not bit(c, r) for c in V)]; top = RH * len(rows) + 60; x0 = 330
        ct = lambda ch, i, y: scale(txt(ch)[0], .5, x0 + i * CW - SK[ch][0] * .25, y)
        f.ink(f'head_{s}', 0, (sum((ct(c, i, top) for i, c in enumerate(s)), []), 24, None), ([line((x0 - 90, top - 70), (x0 + CW * len(s) + 90, top - 70)), line((x0 + CW * (len(s) - .5), 0), (x0 + CW * (len(s) - .5), top + 290))], 9, 'grey'))
        f.adv[f'tail_{s}'] = x0 + CW * (len(s) + 1)
        for j, r in enumerate(rows):
            y = top - 170 - (j + 1) * RH + 60
            for v in (0, 1): f.ink(cell(s, r, v), 0, (sum((ct(str(bit(c, r)), i, y) for i, c in enumerate(s)), []), 20, 'grey'), (ct(str(v), len(s), y), 26, 'green' if v else 'red'))
    for c in V: q, w = txt(c, 0, 0, .5); f.ink('IN' + c, W, (scale(q, 1, W / 2 - w / 2, base - 270), 26, None), ([line((W / 2, base + 70), (W / 2, base + 100))], 15, 'grey'))
    f.subst({tok(l, z): gate('|&!'[l % 3], z) for l in range(LV) for z in range(1, YM + 1)} | {leaf[c]: 'IN' + c for c in V} | {x: [] for x in outs + [HG, HN]})
    return f


DEMO = ['A & (B | !A)', '(A | B) & !(A & B)', 'A & B | B & C | A & C', '!(A | B) & (C | !A)']


def tree(s):
    """An ordinary recursive parser: returns value function, and (kind, column, parent column) for each gate and input."""
    t = [c for c in s if c != ' ']; col = [i for i, c in enumerate([c for c in t if c not in '()'])]; pos, n, nodes = 0, 0, {}

    def atom():
        nonlocal pos, n
        c = t[pos]; pos += 1
        if c == '(': r = expr(); pos += 1; return r
        me = n; n += 1; nodes[me] = [c, None]
        if c == '!': g, i = atom(); nodes[i][1] = me; return (lambda e, g=g: 1 - g(e)), me
        return (lambda e: e[c]), me

    def chain(op, sub):
        nonlocal pos, n
        g, i = sub()
        while pos < len(t) and t[pos] == op:
            pos += 1; me = n; n += 1; nodes[me] = [op, None]; h, j = sub(); nodes[i][1] = nodes[j][1] = me
            g, i = (lambda e, g=g, h=h: g(e) & h(e)) if op == '&' else (lambda e, g=g, h=h: g(e) | h(e)), me
        return g, i
    expr = lambda: chain('|', lambda: chain('&', atom)); g, _ = expr()
    return g, nodes


def verify(f, sh):
    import random, re
    r = random.Random(9); n = 0

    def form(d):
        q = r.random()
        if d == 0 or q < .3: return r.choice(V)
        if q < .45: return '!' + (r.choice(V) if r.random() < .5 else '(' + form(d - 1) + ')')
        return r.choice(['{} & {}', '{} | {}', '({}) & {}', '{} & ({})', '({}) | ({})']).format(form(d - 1), form(d - 1))
    while n < 3000:
        s = form(3); depth = max(s[:i].count('(') - s[:i].count(')') for i in range(len(s) + 1))
        if depth > 3 or len(re.sub('[() ]', '', s)) > DM: continue
        g, nodes = tree(s); names = sh(s); use = [c for c in V if c in s]; n += 1
        rows = [q for q in range(8) if all(c in use or not bit(c, q) for c in V)]
        want = [f'tb{"".join(use)}_{q}_{g({c: bit(c, q) for c in V})}' for q in rows]; got = [x[0] for x in names if x[0][:2] == 'tb']
        assert got == want, (s, got, want, [x[0] for x in names][:20])
        cols, wires, i, pend = [], {}, 0, None
        for x, *_ in names:
            if x[0] == 'w': d = int(x[2:].split('_')[0]); wires[i if x[1] == 'L' else i - 1] = (i - d) if x[1] == 'L' else i - 1 + d; yv = x
            elif x[0] == 'G' or x[:2] == 'IN': cols.append({'n': '!', 'o': '|', 'a': '&'}[x[1]] if x[0] == 'G' else x[2]); i += 1
        assert cols == [nodes[j][0] for j in range(len(nodes))], (s, cols)
        assert wires == {j: p for j, (_, p) in nodes.items() if p is not None}, (s, wires, nodes)
    for s in ('A &', 'A B', '(A', 'hello', 'A & D'): assert not any(x[:2] == 'tb' for x in sh.names(s)) and sh.names(s)[0][0] == 't', (s, sh.names(s))
    return '3,000 random formulas: every table and every wire, against an ordinary parser'
