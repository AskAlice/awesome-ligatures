"""Purl: knitting shorthand becomes a stitch chart, and rows whose stitch counts do not follow on turn red."""
from kit import *

ST = {'k': (1, 'k'), 'p': (1, 'p'), 'yo': (0, 'yo'), 'k2tog': (2, 'k2tog'), 'ssk': (2, 'ssk'), 'k3tog': (3, 'k3tog'), 'sl': (1, 'sl')}      # stitches used; each makes one
C, ROWS, MAX = 260, 8, 24


def make():
    f = Font('Purl', 'Charts knitting patterns and counts the stitches.', 1000, -300)
    T = f.text(PLAIN); W = [T[c] for c in ALNUM]
    cell = {k: f.m('c_' + k) for k in [*ST, 'bad']}; DEL = f.m('del'); ROW = f.m('row')
    words = {k: [cell[k]] for k in ST} | {f'{a}{n}': [cell[a]] * n for a in ('k', 'p', 'sl') for n in range(1, MAX + 1)}
    word = {n: f.m('w_' + n) for n in words}
    rules = [((W + list(word.values()) + [DEL],), [W], (), {0: {g: DEL for g in W}})]
    head = []
    for n in sorted(words, key=lambda n: (-len(n), n)):
        seq = [[T[c], T[c.upper()]] if c.isalpha() else [T[c]] for c in n]
        head += [((), seq, (W,), {}), ((), seq, (), {i: {g: word[n] if i == 0 else DEL for g in s} for i, s in enumerate(seq)})]
    f.ctx(rules + head + [((), {g: cell['bad'] for g in W}, ())])
    f.subst({word[n]: v for n, v in words.items()} | {'space': DEL, T['/']: ROW} | {T[c]: DEL for c in PLAIN if c not in ALNUM and c != '/'})
    f.subst({DEL: []})
    cells = list(cell.values()); N = [f.m(f'n{v}') for v in range(MAX + 13)]; Q = [f.m(f'q{v}') for v in range(4)]; QR = [f.m(f'Q{v}') for v in range(40)]
    E = [f.m(f'e{v}') for v in range(len(N))]; F = [f.m(f'f{v}') for v in range(40)]; OK, NO = f.m('ok'), f.m('no'); R = [f.m(f'r{v}') for v in range(ROWS)]; END = f.m('end')
    f.subst({cell[k]: [cell[k], N[0], Q[ST[k][0]] if k in ST else Q[1]] for k in cell} | {ROW: [F[0], E[0], R[0]]})
    tail_ = [F[0], E[0], R[0], END]
    f.ctx([((), {R[0]: None, **{q: None for q in Q}}, ([*cells, F[0]],)), ((), {R[0]: [R[0], *tail_], **{q: [q, *tail_] for q in Q}}, ())])
    lim = lambda v, L: L[min(v, len(L) - 1)]
    f.ctx([(([N[v]],), {N[0]: lim(v + 1, N)}, ()) for v in range(1, len(N))] + [((), {N[0]: N[1]}, ())], ms=N + E)
    f.ctx([(([QR[v]],), {Q[a]: lim(v + a, QR) for a in range(4)}, ()) for v in range(40)] + [((), {Q[a]: QR[a] for a in range(4)}, ())], ms=Q + QR + E)
    f.ctx([(([N[v]],), {E[0]: E[v]}, ()) for v in range(1, len(N))], ms=N + E)
    f.ctx([(([QR[v]],), {F[0]: F[v]}, ()) for v in range(40)], ms=QR + E + F[:1])
    f.ctx([(([E[v]],), {F[v]: OK}, ()) for v in range(len(E))] + [((E,), {x: NO for x in F}, ()), ((), {x: OK for x in F}, ())], ms=E + F)
    f.ctx([(([R[v]],), {R[0]: R[min(v + 1, ROWS - 1)]}, ()) for v in range(ROWS)], ms=R)
    # widest row, so the line reserves room for the whole chart
    ENDS = [END] + [f.m(f'end{v}') for v in range(1, len(E))]
    for v in range(1, len(E)): f.ctx([(([E[v], *[e for e in E if e != E[v]]][:1],), {x: ENDS[v] for x in ENDS[:v]}, ())], ms=[E[v]] + ENDS)
    B = lambda k, r, b: f.g(f'x_{k}_{r}{b}'); Lb = lambda v, r, b: f.g(f'lab{v}_{r}{b}'); RET = [f.g(f'ret{v}') for v in range(len(E))]
    # rows, bottom to top, then faults
    # converted cells turn invisible, so each cell sees the end of the row before it
    f.ctx([(([R[r - 1]],) if r else (), {cell[k]: B(k, r, 'g') for k in cell}, ()) for r in range(ROWS - 1, -1, -1)], ms=cells + R)
    good = [B(k, r, 'g') for k in cell for r in range(ROWS)]
    rm = N + QR
    f.subst({x: [] for x in rm})
    f.ctx([((), {B(k, r, 'g'): B(k, r, 'b') for k in cell for r in range(ROWS)}, tuple([good] * j + [[NO]])) for j in range(MAX + 1)])
    f.ctx([(([o],), {E[v]: f.m(f'E{v}{b}') for v in range(len(E))}, ()) for o, b in ((OK, 'g'), (NO, 'b'))])
    f.ctx([((), {f'E{v}{b}': [Lb(v, r, b), RET[v]] for v in range(len(E)) for b in 'gb'}, ([R[r]],)) for r in range(ROWS)])
    f.subst({x: [] for x in R + [OK, NO]} | {ENDS[v]: f.g(f'fin{v}') for v in range(len(E))})
    m, o = C / 2, 34
    draw = dict(k=[], p=[line((m - 45, m), (m + 45, m))], yo=[rect(m - 62, m - 62, m + 62, m + 62, 61.9)], k2tog=[line((60, 50), (C - 60, C - 50)), line((m + 5, m - 5), (C - 65, 50))], ssk=[line((C - 60, 50), (60, C - 50)), line((m - 5, m - 5), (65, 50))],
                k3tog=[line((60, 50), (C - 60, C - 50)), line((m + 5, m - 5), (C - 65, 50)), line((m, m), (m, 50))], sl=[line((70, C - 60), (m, 60)), line((C - 70, C - 60), (m, 60))], bad=scale(SK['?'][1], .3, m - 50, 45))
    ink = dict(k=None, p='grey', yo='blue', k2tog='orange', ssk='purple', k3tog='pink', sl='teal', bad='red')
    # colour layers cannot be shifted, so each row gets its own copies
    for k in cell:
        for r in range(ROWS):
            for b in 'gb':
                sh = lambda s: scale(s, 1, 0, r * C)
                f.ink(B(k, r, b), C, (sh([rect(0, 0, C, C, 0)]), 9, None if b == 'g' else 'red'), *([(sh(draw[k]), 19, ink[k] if b == 'g' else 'red')] if draw[k] else []))
    for v in range(len(E)):
        for r in range(ROWS):
            for b in 'gb': f.ink(Lb(v, r, b), 0, (scale(txt(str(v), 0, 0, .3)[0], 1, 60, r * C + 45), 15, 'grey' if b == 'g' else 'red'))
        f.adjust[RET[v]] = -v * C or -1; f.adv[f'fin{v}'] = v * C + 330
    return f


DEMO = ['k8 / k3 k2tog yo k3 / p8 / k1 ssk yo k2 yo k2tog k1 / p8', 'k6 / k2tog k2 ssk / k2tog ssk / k2tog', 'k7 / k2tog k4 / p6']


def verify(f, sh):
    import random
    r = random.Random(5); n = bad = 0
    for _ in range(4000):
        rows, prev, want = [], None, []
        for _ in range(r.randint(1, ROWS)):
            row, made, used = [], 0, 0
            while (made < r.randint(1, 12) if prev is None else used < prev) and made < 22:
                a = r.choice(['k', 'p', 'k', 'yo', 'k2tog', 'ssk', 'sl', 'k3tog']); c = r.randint(1, 5) if a in ('k', 'p') else 1
                if made + c > 22: break
                row.append(a + (str(c) if c > 1 or a in 'kp' and r.random() < .5 else '')); made += c; used += c * ST[a][0]
            if not made: row, made, used = ['k'], 1, 1
            want.append((made, 'g' if prev is None or used == prev else 'b')); prev = made; rows.append(' '.join(row))
        s = ' / '.join(rows); g = sh(s); labs = [q[0] for q in g if q[0][:3] == 'lab']
        assert labs == [f'lab{m}_{i}{b}' for i, (m, b) in enumerate(want)], (s, labs, want)
        for i, (m, b) in enumerate(want):
            xs = [(q[1], q[0][-1]) for q in g if q[0][:2] == 'x_' and q[0].split('_')[2][:-1] == str(i)]
            assert xs == [(k * C, b) for k in range(m)], (s, i, xs)
        assert abs(sh.end - max(m for m, _ in want) * C - 330) < 2, s
        n += len(want); bad += sum(b == 'b' for _, b in want)
    return f'{n:,} random rows, {bad:,} of them with a wrong stitch count'
