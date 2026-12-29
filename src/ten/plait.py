"""Plait: letters a b c cross neighbouring strands one way, capitals the other. Crossings that undo each other pull straight."""
from itertools import permutations
from kit import *

GEN = 'aAbBcC'; PERM = list(permutations(range(4))); COL = ['red', 'blue', 'amber', 'teal']; Y = [700, 460, 220, -20]; W, ROUNDS = 420, 12


def make():
    f = Font('Plait', 'Weaves braids from letters and untangles them.')
    T = f.text([c for c in PLAIN if c not in GEN] + list(GEN))
    K = {c: f.m('k' + c) for c in GEN}; O = {c: f.m('o' + c) for c in GEN}; I, Z = f.m('kI'), f.m('kZ')
    f.subst({T[c]: K[c] for c in GEN})
    for _ in range(ROUNDS):
        for g, near in (('a', 'ab'), ('b', 'abc'), ('c', 'bc')):        # a and c never touch, so they slide past each other
            G = g.upper()
            f.ctx([(([O[g]],), {K[G]: Z}, ()), (([O[G]],), {K[g]: Z}, ()), ((), {K[g]: O[g]}, ([K[G]],)), ((), {K[G]: O[G]}, ([K[g]],))], ms=[K[c] for n in near for c in (n, n.upper())] + [O[g], O[G], Z])
            f.subst({O[g]: I, O[G]: I, Z: I})

    def after(c, p):
        p = list(p)
        if c != 'I': i = 'abc'.index(c.lower()); p[i], p[i + 1] = p[i + 1], p[i]
        return tuple(p)
    B = lambda c, p: f.g(f'br_{c}_{PERM.index(p)}')
    allc = GEN + 'I'; toks = {c: K.get(c, I) for c in allc}
    rules = [(([B(c, p) for c in allc for p in PERM if after(c, p) == q],), {toks[c]: B(c, q) for c in allc}, ()) for q in PERM]
    f.ctx(rules + [((), {toks[c]: B(c, PERM[0]) for c in allc}, ())])
    for c in allc:
        for p in PERM:
            lay = {k: [] for k in range(4)}; i = -1 if c == 'I' else 'abc'.index(c.lower())
            for s in range(4):
                if s not in (i, i + 1) or i < 0: lay[p[s]].append(line((0, Y[s]), (W, Y[s])))
            if i >= 0:
                a, b = Y[i], Y[i + 1]; over, under = (i, i + 1) if c.islower() else (i + 1, i)
                for s in (i, i + 1):
                    y0, y1 = (a, b) if s == i else (b, a); m = (y0 + y1) / 2; k = (y1 - y0) / 220
                    if s == over: lay[p[s]].append(poly([(0, y0), (100, y0, 90), (W - 100, y1, 90), (W, y1)]))
                    else: lay[p[s]] += [poly([(0, y0), (100, y0, 60), (W / 2 - 52, m - 52 * k)]), poly([(W / 2 + 52, m + 52 * k), (W - 100, y1, 60), (W, y1)])]
            f.ink(B(c, p), W, *[(lay[k], 44, COL[k]) for k in range(4)])
    return f


DEMO = ['abAcBabC', 'aBaBaBaB', 'abcCBA', 'aaabBcCAAbA']


def verify(f, sh):
    import random
    r = random.Random(4); solved = 0
    for n in range(6000):
        s = ''.join(r.choice(GEN) for _ in range(r.randint(1, 24)))
        if n % 3 == 0:
            s = ''.join(r.choice(GEN) for _ in range(r.randint(1, 11))); s += s[::-1].swapcase()
        g = sh.names(s); assert len(g) == len(s)
        left = [x.split('_')[1] for x in g]
        # nothing may be dropped unless the braid is unchanged: compare Burau matrices at t = 2
        from fractions import Fraction as Q

        def burau(w):
            M = [[Q(i == j) for j in range(4)] for i in range(4)]; t = Q(2)
            for c in w:
                if c == 'I': continue
                i = 'abc'.index(c.lower()); B = [[Q(a == b) for b in range(4)] for a in range(4)]
                if c.islower(): B[i][i], B[i][i + 1], B[i + 1][i], B[i + 1][i + 1] = 1 - t, t, Q(1), Q(0)
                else: B[i][i], B[i][i + 1], B[i + 1][i], B[i + 1][i + 1] = Q(0), Q(1), 1 / t, 1 - 1 / t
                M = [[sum(M[a][k] * B[k][b] for k in range(4)) for b in range(4)] for a in range(4)]
            return M
        if n < 1500: assert burau(s) == burau(left), (s, left)
        if n % 3 == 0: assert set(left) == {'I'}, (s, left); solved += 1
        p = list(range(4))
        for c, x in zip(left, g):
            assert PERM[int(x.split('_')[2])] == tuple(p), (s, g)
            if c != 'I': i = 'abc'.index(c.lower()); p[i], p[i + 1] = p[i + 1], p[i]
    return f'6,000 random braids; all {solved:,} that undo themselves came out straight'
