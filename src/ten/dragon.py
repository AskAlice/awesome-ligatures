"""Dragon: type a growth rule, an angle and a depth, and the text grows into the curve."""
from kit import *

ANG, JM, DM, U = (30, 36, 45, 60, 72, 90, 120), 10, 8, 1000
STATE = [(a, k) for a in ANG for k in range(360 // a)]


def make():
    f = Font('Dragon', 'Grows L-system fractals from a typed rule.', 1000, -300)
    T = f.text(PLAIN); Y = {'F': f.m('yF'), 'G': f.m('yG'), '+': f.m('yp'), '-': f.m('ym')}
    reg = lambda v, j, s: f.m(f'r{v}{j}{s}'); sym = {'F': [T['F'], T['f']], 'G': [T['G'], T['g']], '+': [T['+']], '-': [T['-']]}
    LEN = lambda v, n: f.m(f'len{v}{n}'); Dp = [f.m(f'D{d}') for d in range(DM + 1)]; A = {a: f.m(f'A{a}') for a in ANG}; DEL = f.m('del'); FIN = f.g('fin')
    dig = [T[str(i)] for i in range(10)]; rules = []
    for v in 'FG':
        for j in range(JM - 1, -1, -1):
            back = ([reg(v, j - 1, s) for s in sym],) if j else ([T['=']], sym[v])
            rules.append((back, {g: reg(v, j, s) for s in sym for g in sym[s]}, ()))
    regs = lambda v: [reg(v, j, s) for j in range(JM) for s in sym]
    f.ctx(rules)
    for v in 'FG': f.ctx([((), {x: None for x in regs(v)}, (regs(v),))] + [((), {reg(v, j, s): [reg(v, j, s), LEN(v, j + 1)] for s in sym}, ()) for j in range(JM)])
    f.ctx([((['space'],), [[T[c]] for c in str(a)] + [['space'], [T[str(d)]]], (), {0: {T[str(a)[0]]: A[a]}, len(str(a)) + 1: {T[str(d)]: Dp[d]}}) for a in ANG for d in range(1, DM + 1)])
    # only a complete rule, angle and depth start growing; anything else stays text
    f.ctx([((), {d: [d, Y['F'], FIN] for d in Dp[1:]}, ())]); f.adv[FIN] = 3000
    slot = lambda v, n, j: f.m(f's{v}{n}_{j}'); done = lambda v, j, s: f.m(f'd{v}{j}{s}'); Z = {v: f.m('z' + v) for v in 'FG'}
    for k in range(1, DM + 1):
        f.ctx([((Dp[k:],), {Y[v]: Z[v] for v in 'FG'}, ()), ((list(Z.values()),), {Y[v]: Z[v] for v in 'FG'}, ())], ms=Dp + [Y['F'], Y['G'], *Z.values()])
        # each expansion copies its rule from the nearest earlier expansion, so no search is long
        for v in 'FG': f.ctx([(([LEN(v, n), slot(v, n, n - 1)],), {Z[v]: [slot(v, n, j) for j in range(n)]}, ()) for n in range(1, JM + 1)], ms=[x for n in range(1, JM + 1) for x in (LEN(v, n), slot(v, n, n - 1))] + [Z[v]])
        f.subst({Z[v]: Y[v] for v in 'FG'})
        for v in 'FG':
            for j in range(JM): 
                sl = [slot(v, n, j) for n in range(j + 1, JM + 1)]
                f.ctx([(([reg(v, j, s), done(v, j, s)],), {x: done(v, j, s) for x in sl}, ()) for s in sym], ms=[q(v, j, s) for s in sym for q in (reg, done)] + sl)
        f.subst({done(v, j, s): Y[s] for v in 'FG' for j in range(JM) for s in sym})
    sg, tn = (lambda a, k: f.m(f'g{a}_{k % (360 // a)}')), (lambda a, k: f.m(f'u{a}_{k % (360 // a)}'))
    allst = [q(*s) for s in STATE for q in (sg, tn)]
    f.ctx([(([sg(a, k), tn(a, k)] + ([A[a]] if k == 0 else []),), {Y['F']: sg(a, k), Y['G']: sg(a, k), Y['+']: tn(a, k + 1), Y['-']: tn(a, k - 1)}, ()) for a, k in STATE], ms=allst + list(Y.values()) + list(A.values()))
    # tidy up: once something has grown, the recipe disappears
    GO = f.m('go'); segs = [sg(*s) for s in STATE]; txtg = [x for x in f.order if x[0] == 't' and x[1:].isalnum() and x[1:2].isdigit()] + ['space']
    f.subst({tn(*s): [] for s in STATE}); rest = regs('F') + regs('G') + [LEN(v, n) for v in 'FG' for n in range(1, JM + 1)] + list(A.values()) + Dp
    f.subst({x: [] for x in rest})
    for _ in range(1): f.ctx([((), {x: DEL for x in txtg}, tuple([txtg] * j + [segs])) for j in range(14)])
    f.subst({DEL: []})
    hue = lambda a, k: HUES[(round(a * k / 30)) % 6]
    for a, k in STATE: t = math.radians(a * k); f.ink(sg(a, k), 0, ([line((0, 0), (U * math.cos(t), U * math.sin(t)))], 105, hue(a, k)))
    f.attach(segs, {sg(a, k): (U * math.cos(math.radians(a * k)), U * math.sin(math.radians(a * k))) for a, k in STATE}, segs)
    return f


DEMO = ['F=F+F--F+F 60 4', 'F=F+G G=F-G 90 8', 'F=G-F-G G=F+G+F 60 5', 'F=F+F-F-F+F 90 3', 'F=F-F++F-F 72 4']


def grow(rule, ang, depth):
    R = dict(x.split('=') for x in rule.split()); s = 'F'
    for _ in range(depth): s = ''.join(R.get(c, c) for c in s)
    x = y = h = 0; out = []
    for c in s:
        if c in '+-': h += ang if c == '+' else -ang
        else: out.append((x, y)); x += U * math.cos(math.radians(h)); y += U * math.sin(math.radians(h))
    return out


def verify(f, sh):
    import random
    r = random.Random(7); n = big = 0
    cases = [(d.rsplit(' ', 2)[0], int(d.split()[-2]), int(d.split()[-1])) for d in DEMO]
    while len(cases) < 500:
        body = lambda: ''.join(r.choice('FFG+-+-') for _ in range(r.randint(2, JM - 1))) + 'F'
        rule = 'F=' + body() + (' G=' + body() if r.random() < .6 else ''); a, d = r.choice(ANG), r.randint(1, DM)
        while len(grow(rule, a, d)) > 700: d -= 1
        if d: cases.append((rule, a, d))
    for rule, a, d in cases:
        w = grow(rule, a, d); g = [q for q in sh(f'{rule} {a} {d}')]
        assert g[-1][0] == 'fin' and all(q[0][0] == 'g' for q in g[:-1]) and len(g) - 1 == len(w), (rule, a, d, len(g) - 1, len(w), g[:5])
        off = max(math.dist(p[1:], q) for p, q in zip(g, w)); assert off < .75 * len(w) + 1, (rule, a, d, off)
        n += 1; big = max(big, len(w))
    assert sh.names('F=F+F')[0][0] in 'tr'
    return f'{n} random rules, up to {big} strokes each'
