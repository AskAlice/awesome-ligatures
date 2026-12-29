"""Dimension: checks that the units on both sides of = and + agree."""
from kit import *

U = dict(m=(1, 0, 0, 0, 0), s=(0, 1, 0, 0, 0), kg=(0, 0, 1, 0, 0), A=(0, 0, 0, 1, 0), K=(0, 0, 0, 0, 1))
for n, v in dict(N=(1, -2, 1, 0, 0), J=(2, -2, 1, 0, 0), W=(2, -3, 1, 0, 0), Pa=(-1, -2, 1, 0, 0), V=(2, -3, 1, -1, 0), C=(0, 1, 0, 1, 0), Hz=(0, -1, 0, 0, 0), T=(0, -2, 1, -1, 0), F=(-2, 4, -1, 2, 0), L=(3, 0, 0, 0, 0)).items(): U[n] = v
U['Ω'] = (2, -3, 1, -2, 0)
for n, b in dict(km='m', cm='m', mm='m', nm='m', ft='m', mi='m', g='kg', mg='kg', lb='kg', t='kg', ms='s', ns='s', min='s', h='s', kN='N', kJ='J', MJ='J', eV='J', mW='W', kW='W', MW='W', GW='W', kPa='Pa', MPa='Pa', bar='Pa', mV='V', kV='V', mA='A', kHz='Hz', MHz='Hz', GHz='Hz', mL='L', **{'µm': 'm', 'µs': 's', 'kΩ': 'Ω'}).items(): U[n] = U[b]
R = 9


def make():
    f = Font('Dimension', 'Turns the equals sign red when the units do not match.')
    chars = ALNUM + list('.,+-=/()×·*^²³¹⁴⁻Ωµ')
    T = f.text(chars); f.cmap[0x3BC] = T['µ']; L = [T[c] for c in chars if c.isalpha() and c not in '²³¹⁴']; ul = {a: f.g('u' + a) for a in L}
    for c in chars:
        if T[c] in ul: f.ink(ul[T[c]], f.adv[T[c]], (scale(SK[c][1], .9, 85, 0), 36, 'blue'))
    every = list(T.values()) + list(ul.values())
    v0 = sorted(set(U.values())); V = {}
    vec = lambda v: V.setdefault(v, f.m('v' + '_'.join(map(str, v))))
    # 1. whole-word unit names
    rules = [((L,), [L], ())]
    for n in sorted(U, key=lambda n: (-len(n), n)):
        seq = [[T[c]] for c in n]
        rules += [((), seq, (L,), {}), ((), seq, (), {i: {T[c]: ul[T[c]]} if i < len(n) - 1 else {T[c]: [ul[T[c]], vec(U[n])]} for i, c in enumerate(n)})]
    rules[0] = ((L + list(ul.values()),), [L], (), {})
    f.ctx(rules)
    # 2. exponents
    t = lambda s: [T[c] for c in s]
    clamp = lambda v: tuple(max(-R, min(R, a)) for a in v)
    pw = lambda e: {vec(v): vec(clamp([a * e for a in v])) for v in v0}
    rs = []
    for e in (2, 3, 4, 1):
        s = {1: '¹', 2: '²', 3: '³', 4: '⁴'}[e]
        rs += [((), pw(-e), (t('^'), t('-'), t(str(e)))), ((), pw(-e), (t('⁻'), t(s))), ((), pw(-e), (t('-'), t(str(e))))]
        if e > 1: rs += [((), pw(e), (t('^'), t(str(e)))), ((), pw(e), (t(s),)), ((), pw(e), (t(str(e)),))]
    f.ctx(rs)
    # 3. a slash divides by the next quantity
    NEG, POS, UNK, OPK, OPN, OPB, OPG, SEP, NE = (f.m(x) for x in 'NEG POS UNK OPK OPN OPB OPG SEP NE'.split())
    T0 = [f.m(f'T{i}_0') for i in range(5)]
    sp, tail = ['space'], T0 + [SEP]
    f.ctx([((sp,), {T[c]: [T[c], OPK] + tail for c in '+-'}, (sp,))])
    f.subst({T['/']: [T['/'], NEG]} | {T[c]: [T[c], POS] for c in '×·*'} | {T['=']: [T['='], OPK] + tail} | {a: [a, UNK] for a in L})
    allm = [x for x in f.order if x in f.marks]
    f.ctx([((), {x: None for x in every + allm + sp}, (every + allm + sp,)), ((), {x: [x] + T0 for x in every + sp + list(V.values()) + [UNK, NEG, POS, SEP]}, ())])
    vs = list(V.values())
    inv = {vec(v): vec(tuple(-a for a in v)) for v in list(V)}
    f.ctx([(([NEG],), inv, ())], ms=[NEG, POS, OPK] + list(V.values()))
    Dm = lambda i, v: f.m(f'D{i}_{v}'); Rm = lambda i, v: f.m(f'R{i}_{v}'); Tm = lambda i, v: f.m(f'T{i}_{v}')
    f.subst({n: [Dm(i, a) for i, a in enumerate(v) if a] for v, n in V.items()})
    for i in range(5):
        seen = [v for v in range(-R, R + 1) if f'D{i}_{v}' in f.adv]; d = {v: Dm(i, v) for v in seen}; rng = range(-R, R + 1)
        for v in rng: Rm(i, v); Tm(i, v)
        ms = list(d.values()) + [Rm(i, v) for v in rng] + [Tm(i, v) for v in rng]
        f.ctx([(([Rm(i, w)],), {g: Rm(i, max(-R, min(R, w + v))) for v, g in d.items()}, ()) for w in rng] + [((), {g: Rm(i, v) for v, g in d.items()}, ())], ms=ms)
        f.ctx([(([Rm(i, w)],), {Tm(i, 0): Tm(i, w)}, ()) for w in rng], ms=ms)
        ts = [Tm(i, v) for v in rng]
        f.ctx([((), {Tm(i, a): None}, ([Tm(i, a)],)) for a in rng] + [((), {x: [x, NE] for x in ts}, (ts,))], ms=ts)
    f.ctx([((), {OPK: OPN}, ([UNK],)), (([UNK],), {OPK: OPN}, ())], ms=[OPK, UNK])
    f.ctx([(([OPN],), {OPK: OPN}, ()), ((), {OPK: OPN}, ([OPN],)), ((), {OPK: OPB}, ([NE],)), ((), {OPK: OPG}, ())], ms=[OPK, OPN, NE, SEP])
    # 4. colour the sign
    out = {}
    for c in '=+-':
        w = f.adv[T[c]]; s = scale(SK[c][1], .9, 85, 0)
        good = f.ink(f'ok{ord(c)}', w, (s, 40, 'green')); bad = f.ink(f'no{ord(c)}', w, (s + [line((90, 20), (w - 90, 450))], 46, 'red'))
        out[c] = (good, bad)
    f.ctx([((), {T[c]: o[1] for c, o in out.items()}, ([OPB],)), ((), {T[c]: o[0] for c, o in out.items()}, ([OPG],))])
    return f


DEMO = ['5 m/s × 3 s = 15 m', '9 J = 3 kg × 3 m/s²', '12 V × 2 A = 24 W', '4 N + 3 kg']


def verify(f, sh):
    import random, re
    r = random.Random(2); n = 0
    sup = {2: '²', 3: '³', 4: '⁴'}

    def term():
        v, s = [0] * 5, ''
        for i in range(r.randint(1, 4)):
            u = r.choice(list(U)); e = r.choice([1, 1, 1, 2, 3, -1, -2]); neg = i and r.random() < .5
            s += ('/' if neg else r.choice([' × ', '·'])) if i else ''
            s += (f'{r.randint(1, 99)} ' if not i or r.random() < .5 else '') + u + ('' if e == 1 else r.choice([sup[e], f'^{e}']) if e > 0 else r.choice([f'^{e}', '⁻' + {1: '¹', 2: '²'}[-e]]))
            v = [a + b * e * (-1 if neg else 1) for a, b in zip(v, U[u])]
            if max(map(abs, v)) > R: return term()
        return s, v
    canon = lambda v: '1' + ''.join(f'·{b}^{e}' for b, e in zip(('m', 's', 'kg', 'A', 'K'), v) for e in ([e] if abs(e) in (1, 2, 3, 4) and e != 1 else [4, e - 4] if e > 4 and e - 4 > 1 else [])) if all(e == 0 or (abs(e) <= 4) for e in v) else None
    hit = [0, 0]
    for _ in range(6000):
        k = r.randint(2, 4); ts = [term() for _ in range(k)]
        for i in range(1, k):
            if r.random() < .6:
                v = ts[i - 1][1]
                if max(map(abs, v)) <= 4: ts[i] = ('7 ' + ('·'.join(b + ('' if e == 1 else f'^{e}') for b, e in zip(('m', 's', 'kg', 'A', 'K'), v) if e) or 'rad'), v)
                if 'rad' in ts[i][0]: ts[i] = ('7', v)
        ops = [r.choice('=+-') for _ in range(k - 1)]
        s = ts[0][0] + ''.join(f' {o} {t[0]}' for o, t in zip(ops, ts[1:]))
        got = [g[:2] for g in sh.names(s) if g[:2] in ('ok', 'no')]
        want = ['ok' if a[1] == b[1] else 'no' for a, b in zip(ts, ts[1:])]
        for w in want: hit[w == 'ok'] += 1
        assert got == want, (s, got, want); n += len(want)
    for s in ('5 apples = 5 m', 'x = 3 m'): assert not any(g[:2] in ('ok', 'no') for g in sh.names(s)), s
    return f'{n:,} random signs ({hit[1]:,} matching, {hit[0]:,} not)'
