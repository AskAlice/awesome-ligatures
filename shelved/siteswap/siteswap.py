"""Siteswap: juggling notation. Each digit is a throw; impossible patterns turn red."""
from kit import *

BEAT, NMAX = 420, 7
COL = ['grey', 'teal', 'grey', 'blue', 'green', 'amber', 'orange', 'pink', 'purple', 'teal']


def make():
    f = Font('Siteswap', 'Draws juggling patterns and rejects impossible ones.', 1500, -400)
    T = f.text([c for c in PLAIN if not c.isdigit()] + list('0123456789')); D = [T[str(i)] for i in range(10)]
    s = lambda t, i, n: f.g(f's{t}_{i}_{n}'); x = lambda t, i, n: f.g(f'x{t}_{i}_{n}'); E = f.g('E')
    word = [T[c] for c in ALNUM]; rules = []
    for n in range(NMAX, 0, -1):
        rules += [((word,), [D] * n, (), {}), ((), [D] * n, (word,), {}), ((), [D] * n, (), {i: {D[t]: s(t, i, n) if i < n - 1 else [s(t, i, n), E] for t in range(10)} for i in range(n)})]
    f.ctx(rules)
    both = lambda i, n, ok=lambda t: True: [q(t, i, n) for t in range(10) if ok(t) for q in (s, x)]
    rules = []
    for n in range(2, NMAX + 1):
        for i in range(n):
            for j in range(i + 1, n):
                for m in range(n):         # two throws that land on the same beat
                    A, B = (lambda t: (t + i) % n == m), (lambda t: (t + j) % n == m); mid = [both(k, n) for k in range(i + 1, j)]
                    rules.append(((), {s(t, i, n): x(t, i, n) for t in range(10) if A(t)}, (*mid, both(j, n, B))))
                    rules.append(((*mid[::-1], both(i, n, A)), {s(t, j, n): x(t, j, n) for t in range(10) if B(t)}, ()))
    f.ctx(rules)
    anyt = [q(t, i, n) for n in range(1, NMAX + 1) for i in range(n) for t in range(10) for q in (s, x)]; xs = [g for g in anyt if g[0] == 'x']
    # reserve room for throws that land after the last digit, then count the balls (the average of the digits)
    TL = [f.g(f'tail{v}') for v in range(10)]; S = lambda v: f.g(f'sum{v}'); BAD = f.g('drop')
    f.subst({E: [TL[0], S(0)]}); behind = lambda k, set_: (*[anyt] * k, set_)
    for v in range(1, 10):
        f.ctx([(behind(k, [q(t, n - 1 - k, n) for n in range(k + 1, NMAX + 1) for t in range(10) if t - 1 - k == v - 1 for q in (s, x)]), {z: TL[v] for z in TL[:v]}, ()) for k in range(NMAX)])
    f.ctx([((TL, *behind(k, xs)), {S(0): BAD}, ()) for k in range(NMAX)])
    for k in range(NMAX):
        f.ctx([((TL, *behind(k, [s(t, i, n) for n in range(1, NMAX + 1) for i in range(n)])), {S(v): S(v + t) for v in range(9 * k + 1)}, ()) for t in range(1, 10)])
    balls = lambda b: f.g(f'balls{b}')
    f.ctx([((TL, [s(t, n - 1, n) for t in range(10)]), {S(v): balls(v // n) for v in range(9 * n + 1) if v % n == 0}, ()) for n in range(1, NMAX + 1)])
    face = {}
    for t in range(10):
        q, w = txt(str(t), 0, 0, .62); num = scale(q, 1, (BEAT - w) / 2, -370)
        L, H = max(t, .0) * BEAT, 95 * t + 40; x0 = BEAT / 2
        arc = [[('L', *p, *q2) for p, q2 in zip(pts, pts[1:])] for pts in [[(x0 + L / 2 - L / 2 * math.cos(math.pi * i / 28), 130 + H * math.sin(math.pi * i / 28)) for i in range(29)]]] if t else []
        hand = [rect(x0 - 26, 104, x0 + 26, 156, 25.9)]
        for q_, c in ((s, COL[t]), (x, 'red')):
            g = f.ink(f'arc{t}{q_(0, 0, 1)[0]}', BEAT, (num, 28, None), (hand + ([line((x0 + L - 60, 70), (x0 + L + 60, 190)), line((x0 + L - 60, 190), (x0 + L + 60, 70))] if q_ is x else []), 24, c if q_ is x else None), *([(arc, 20, c)] if t else []))
            for n in range(1, NMAX + 1):
                for i in range(n): face[q_(t, i, n)] = g
    for v in range(10): f.adv[TL[v]] = v * BEAT
    for b in range(10): q, w = txt(f'{b} ball' + 's' * (b != 1), 0, 0, .62); f.ink(balls(b), w + 360, (scale(q, 1, 180, -370), 27, 'green'))
    q, w = txt('collision', 0, 0, .62); f.ink(BAD, w + 360, (scale(q, 1, 180, -370), 27, 'red'))
    f.subst(face)
    return f


DEMO = ['531', '97531', '441', '543']


def verify(f, sh):
    import itertools
    n = ok = 0
    for L in range(1, 6):
        for p in itertools.product(range(10), repeat=L):
            if L == 5 and hash(p) % 5: continue
            g = sh.names(''.join(map(str, p))); n += 1
            valid = len({(i + t) % L for i, t in enumerate(p)}) == L; ok += valid
            assert (g[-1] == f'balls{sum(p) // L}') if valid else g[-1] == 'drop', (p, g)
            clash = [any((i + t - j - u) % L == 0 for j, u in enumerate(p) if j != i) for i, t in enumerate(p)]
            assert [x[-1] == 'x' for x in g[:L]] == clash, (p, g)
            assert g[L] == f'tail{max(0, *(i + t - L + 1 for i, t in enumerate(p)))}' if L else 1, (p, g)
    assert sh.names('12345678')[0][0] == 't'
    return f'{n:,} patterns, {ok:,} of them possible'
