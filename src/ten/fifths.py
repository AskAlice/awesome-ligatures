"""Fifths: two melodies in note names become a staff; parallel fifths and octaves are marked."""
from kit import *

SEMI = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11); N, W, G = 12, 520, 70
PIT = [(l, a, o) for o in (3, 4, 5) for l in 'CDEFGAB' for a in ('', '#', 'b')]
semi = lambda p: SEMI[p[0]] + 12 * p[2] + {'': 0, '#': 1, 'b': -1}[p[1]]
dia = lambda p: 'CDEFGAB'.index(p[0]) + 7 * p[2]
nm = lambda p: ''.join(map(str, p)).replace('#', 's')


def interval(a, b):
    if semi(a) < semi(b) or semi(a) == semi(b) and dia(a) < dia(b): a, b = b, a
    s, d = semi(a) - semi(b), dia(a) - dia(b)
    return '5' if s % 12 == 7 and d % 7 == 4 else '8' if s % 12 == 0 and d % 7 == 0 else None


def make():
    f = Font('Fifths', 'Sets two voices on a staff and flags parallel fifths and octaves.', 1000, -400)
    T = f.text([c for c in PLAIN if c != '#'] + ['#']); AN = [T[c] for c in ALNUM] + [T['#']]; DEL, V = f.m('del'), f.m('V')
    raw = {p: f.m('n_' + nm(p)) for p in PIT}; rules = [((AN + list(raw.values()) + [DEL],), [AN], (), {0: {g: DEL for g in AN}})]
    for p in PIT:
        s = p[0] + p[1] + str(p[2]); seq = [[T[s[0]], T[s[0].lower()]]] + [[T[c]] for c in s[1:]]
        rules += [((), seq, (AN,), {}), ((), seq, (), {i: {g: raw[p] if i == 0 else DEL for g in q} for i, q in enumerate(seq)})]
    f.ctx(rules + [((), {g: DEL for g in AN}, ())])
    f.subst({T['/']: V, 'space': DEL} | {T[c]: DEL for c in PLAIN if c not in ALNUM and c not in '/'}); f.subst({DEL: []})
    n = lambda p, v, i: f.m(f'n_{nm(p)}_{v}_{i}'); at = lambda v, i: [n(p, v, i) for p in PIT]
    f.ctx([((at(v, i),), {raw[p]: n(p, v, i + 1) for p in PIT}, ()) for v in (0, 1) for i in range(N - 1)] + [(([V],), {raw[p]: n(p, 1, 0) for p in PIT}, ()), ((at(0, N - 1) + at(1, N - 1),), {raw[p]: DEL for p in PIT}, ()), (([DEL],), {raw[p]: DEL for p in PIT}, ()), ((), {raw[p]: n(p, 0, 0) for p in PIT}, ())])
    f.subst({DEL: []})
    K = lambda q, i: f.m(f'K{q}_{i}'); Pm = lambda q, i: f.m(f'P{q}_{i}')
    for i in range(N):
        f.ctx([(([n(a, 0, i)],), {n(b, 1, i): [n(b, 1, i), K(q, i)] for b in PIT if interval(a, b) == q}, ()) for a in PIT for q in '58'], ms=at(0, i) + at(1, i))
    v1 = [x for i in range(N) for x in at(1, i)]; allK = {q: [K(q, i) for i in range(N)] for q in '58'}
    same = lambda p: [n(p, 1, i) for i in range(N)]
    f.ctx([((same(p), [Pm(q, i) for i in range(N)], same(p)), {x: None for x in allK[q]}, ()) for p in PIT for q in '58'] + [((same(p), allK[q], same(p)), {x: None for x in allK[q]}, ()) for p in PIT for q in '58'] + [((v1, allK[q], v1), {K(q, i): Pm(q, i) for i in range(N)}, ()) for q in '58'] +
          [((v1, [Pm(q, i) for i in range(N)], v1), {K(q, i): Pm(q, i) for i in range(N)}, ()) for q in '58'])
    # a parallel already found also counts as the previous interval
    Ps = lambda i: [Pm(q, j) for q in '58' for j in (i, i + 1) if 0 < j < N]
    R = lambda p, v: f.g(f'd_{nm(p)}_{v}r'); B = lambda p, v: f.g(f'd_{nm(p)}_{v}g')
    for i in range(N):
        for v in (0, 1): f.ctx([((), {n(p, v, i): f.m(f'h_{nm(p)}_{v}') for p in PIT}, (Ps(i),))], ms=at(v, i) + Ps(i)) if Ps(i) else None
    RET = [f.g(f'ret{i}') for i in range(N + 1)]; a0 = lambda i: at(0, i) + [f.m(f'h_{nm(p)}_0') for p in PIT]
    hs = {f.m(f'h_{nm(p)}_{v}'): R(p, v) for p in PIT for v in (0, 1)}
    f.subst(hs | {n(p, v, i): B(p, v) for p in PIT for v in (0, 1) for i in range(N)})
    zero = [B(p, 0) for p in PIT] + [R(p, 0) for p in PIT]; CLEF = f.g('clef')
    f.ctx([((zero,) * i, {V: RET[i]}, ()) for i in range(N, 0, -1)] + [((), {V: RET[0]}, ())])
    f.ctx([((zero,), {g: None for g in zero}, ()), ((), {g: [CLEF, g] for g in zero}, ())])
    f.subst({K(q, i): [] for q in '58' for i in range(N)} | {Pm(q, i): f.g('par' + q) for q in '58' for i in range(N)})
    y = lambda d: (d - 30) * G / 2                   # E4 (diatonic 30) is the bottom line
    lines = lambda w: ([line((0, k * G), (w, k * G)) for k in range(5)], 7, 'grey')
    ell = lambda cx, cy: ('FILL', [(cx + 47 * math.cos(t) * math.cos(.35) - 32 * math.sin(t) * math.sin(.35), cy + 47 * math.cos(t) * math.sin(.35) + 32 * math.sin(t) * math.cos(.35)) for t in [k * math.pi / 14 for k in range(28)]])
    for p in PIT:
        for v in (0, 1):
            for col, g in ((None, B(p, v)), ('red', R(p, v))):
                d = dia(p); cy = y(d); led = [line((W / 2 - 80, k * G), (W / 2 + 80, k * G)) for k in [*range(-1, math.ceil((d - 30) / 2) - 1, -1), *range(5, math.floor((d - 30) / 2) + 1)]]
                stem = line((W / 2 + 42, cy + 10), (W / 2 + 42, cy + 245)) if v == 0 else line((W / 2 - 42, cy - 10), (W / 2 - 42, cy - 245))
                acc = {'': [], '#': scale(SK['#'][1], .33, W / 2 - 195, cy - 92), 'b': [poly([(W / 2 - 165, cy + 130), (W / 2 - 165, cy - 45)]), poly([(W / 2 - 165, cy + 25), (W / 2 - 85, cy + 45, 30), (W / 2 - 165, cy - 45)])]}[p[1]]
                f.ink(g, W, lines(W), *([(led, 7, 'grey')] if led else []), ([ell(W / 2, cy)], 0, col), ([stem] + acc, 10, col))
    pts = [(210, 90), (165, 60), (125, 85), (130, 140), (185, 165), (245, 130), (250, 60), (190, -5), (95, 15), (50, 95), (90, 200), (175, 285), (215, 380), (185, 440), (145, 370), (165, 220), (205, -60), (170, -125), (120, -100)]
    cr = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        cr += [tuple(.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)) for t in (0, .2, .4, .6, .8)]
    f.ink(CLEF, 330, lines(330), ([[('L', *a, *b) for a, b in zip(cr, cr[1:])]], 12, None))
    for q, s in (('5', '5ths'), ('8', '8ves')): st, w = txt(s, 0, 0, .22); f.ink('par' + q, 0, (scale(st, 1, -W - w / 2, -560), 14, 'red'), ([line((-W * 1.5 + 60, -390), (-W / 2 - 60, -390))], 12, 'red'))
    for i in range(N + 1): f.adjust[RET[i]] = -i * W or -1
    return f


DEMO = ['G4 A4 B4 G4 E4 / C4 D4 E4 C4 C4', 'E5 D5 C5 D5 E5 / C4 B3 A3 B3 C4', 'C5 B4 C5 D5 E5 / C4 G4 E4 B3 C4']


def verify(f, sh):
    import random
    r = random.Random(6); tot = 0
    for _ in range(4000):
        L = r.randint(1, N); a = [r.choice(PIT) for _ in range(L)]; b = []
        for i in range(L):
            c = [p for p in PIT if interval(a[i], p)]; b.append(r.choice(c) if c and r.random() < .7 else r.choice(PIT))
        if r.random() < .3: b = b[:r.randint(1, L)]
        name = lambda p: p[0] + p[1] + str(p[2]); s = ' '.join(map(name, a)) + ' / ' + ' '.join(map(name, b)); g = sh(s)
        iv = [interval(x, y_) for x, y_ in zip(a, b)]; par = [i for i in range(1, len(iv)) if iv[i] and iv[i] == iv[i - 1] and b[i] != b[i - 1]]; tot += len(par)
        red = {j for i in par for j in (i - 1, i)}
        got = [(q[0], q[1]) for q in g if q[0][:2] == 'd_']
        want = [(f'd_{nm(p)}_0' + 'gr'[i in red], 330 + i * W) for i, p in enumerate(a)] + [(f'd_{nm(p)}_1' + 'gr'[i in red], 330 + i * W) for i, p in enumerate(b)]
        assert [x for x, _ in got] == [x for x, _ in want] and all(abs(p - q) < 3 for (_, p), (_, q) in zip(got, want)), (s, [x for x in zip(got, want) if x[0] != x[1]][:4], iv)
        assert sum(q[0][:3] == 'par' for q in g) == len(par), s
    return f'4,000 random duets containing {tot:,} parallels'
