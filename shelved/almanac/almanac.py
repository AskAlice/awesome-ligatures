"""Almanac: type 2026-12-28 and the font adds the weekday, or strikes the date out if it never existed."""
import datetime
from kit import *

DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def make():
    f = Font('Almanac', 'Adds the weekday to every ISO date you type.')
    T = f.text(PLAIN)
    D = [T[str(i)] for i in range(10)]; q = [f.g(f'q{i}') for i in range(10)]; x = [f.g(f'x{i}') for i in range(11)]
    for i in range(11):
        c = '0123456789-'[i]; n = T[c]; w = f.adv[n]
        if i < 10: f.comp(q[i], w, [(n, 0, 0)])
        f.ink(x[i], w, (scale(SK[c][1], .9, 85, 0), 36, 'grey'), ([line((-10, 250), (w + 10, 250))], 26, 'red'))
    W = [f.m(f'W{i}') for i in range(7)]; WX = f.m('WX')
    dash = T['-']; edge = D + [dash]; run = [D] * 4 + [[dash]] + [D] * 2 + [[dash]] + [D] * 2
    act = {i: dict(zip(D, q)) for i in (0, 1, 2, 3, 5, 6, 8)} | {9: {a: [b, W[0]] for a, b in zip(D, q)}}
    f.ctx([((edge,), run, (), {}), ((), run, (edge,), {}), ((), run, (), act)])
    # every date carries a running total modulo 7; each pass reads one part of the date behind it
    S = lambda s: [q[int(c)] for c in s]
    add = lambda v: {W[i]: W[(i + v) % 7] for i in range(7)}
    bad = {w: WX for w in W}
    A, d_ = S('0123456789'), [dash]
    day = lambda a, b: (S(b), S(a))
    mon = lambda a, b: (A, A, d_, S(b), S(a))
    yr = lambda c, y: (A, A, d_, A, A, d_, *y, *c)
    by4 = [(S('048'), S('02468')), (S('26'), S('13579'))]                    # last digit, digit before it: divisible by 4
    f.ctx([(day('0', '0'), bad, ()), (day('3', '23456789'), bad, ()), (day('456789', '0123456789'), bad, ()), (mon('0', '0'), bad, ()), (mon('1', '3456789'), bad, ()), (mon('23456789', '0123456789'), bad, ()),
           (day('3', '1') + (d_, S('469'), S('0')), bad, ()), (day('3', '1') + (d_, S('1'), S('1')), bad, ()), (day('3', '01') + (d_, S('2'), S('0')), bad, ()),
           (yr((S('0'), S('0')), (S('0'), S('0'))), bad, ())])
    feb29 = day('2', '9') + (d_, S('2'), S('0'), d_)
    leap = [(z, z, *p) for p in by4 for z in [S('0')]]                       # century years: only every fourth is a leap year
    f.ctx([(feb29 + y, {w: None for w in W}, ()) for y in leap] + [(feb29 + (S('0'), S('0')), bad, ())] + [(feb29 + y, {w: None for w in W}, ()) for y in by4] + [(feb29, bad, ())])
    f.ctx([(day('0123', str(k)), add(k - 1), ()) for k in range(10)]); f.ctx([(day(str(k), '0123456789'), add(10 * k), ()) for k in range(4)])
    cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    f.ctx([(mon(*f'{m:02}'), add(cum[m - 1]), ()) for m in range(1, 13)])
    late = [(S('3456789'), S('0')), (S('012'), S('1'))]                      # March to December come after the leap day
    f.ctx([r for m in late for r in [((A, A, d_, *m, d_, *y), add(1), ()) for y in leap] + [((A, A, d_, *m, d_, S('0'), S('0')), add(0), ())] + [((A, A, d_, *m, d_, *y), add(1), ()) for y in by4]])
    jan1 = lambda y: (y - 1 + (y - 1) // 4 - (y - 1) // 100 + (y - 1) // 400) % 7
    base = [jan1(400 + 100 * c + 1) for c in range(4)]
    f.ctx([(yr((), (S(str(y % 10)), S(str(y // 10)))), add(jan1(401 + y - 1) - base[0]), ()) for y in range(1, 100)])
    cent = lambda c: {(b, a) for a in range(10) for b in range(10) if (10 * a + b) % 4 == c}
    csets = {c: [(S(''.join(str(b) for b in range(10) if (b + 10 * a) % 4 == c)), S(''.join(str(k) for k in range(10) if k % 2 == a))) for a in (0, 1)] for c in range(4)}
    f.ctx([(yr(cs, (S('0'), S('0'))), add(jan1(400 + 100 * c)), ()) for c in range(4) for cs in csets[c]] + [(yr(cs, (A, A)), add(base[c]), ()) for c in range(4) for cs in csets[c]])
    f.ctx([((), {**dict(zip(q, x)), dash: x[10]}, tuple([A + d_] * k + [[WX]])) for k in range(10)])
    k, end = .62, {}
    for i, n in enumerate(DAYS + ['no such date']):
        s, w = txt(n, 0, 0, k, 170); end[(W + [WX])[i]] = f.ink(f'day{i}', w + 480, (scale(s, 1, 270, 0), 27, 'red' if i == 7 else 'blue' if i < 5 else 'orange'))
    f.subst(end)
    return f


DEMO = ['Moon landing 1969-07-20', '2026-12-28', '2024-02-29 but not 2023-02-29']


def verify(f, sh):
    import random
    r = random.Random(1); n = 0
    want = lambda y, m, d: DAYS[datetime.date(y, m, d).weekday()]
    d0 = datetime.date(1896, 1, 1); days = [d0 + datetime.timedelta(i) for i in range(0, 76000)] + [datetime.date.fromordinal(r.randint(1, 3652059)) for _ in range(20000)]
    for d in days:
        got = sh.names(d.isoformat())[-1]; n += 1
        assert got == f'day{d.weekday()}', (d, got)
    for y in [1, 4, 100, 400, 1900, 2000, 2023, 2024, 9999, 0]:
        for m in range(0, 14):
            for d in range(0, 33):
                n += 1; got = sh.names(f'{y:04}-{m:02}-{d:02}')
                try: w = f'day{datetime.date(y, m, d).weekday()}'
                except ValueError: w = 'day7'
                assert got[-1] == w and (w != 'day7' or got[0][0] == 'x'), (y, m, d, got)
    for s in ('2026-1-28', '12026-12-28', '2026-12-281', '2026-12-28-1'): assert not any(g[:3] == 'day' for g in sh.names(s)), s
    return f'{n:,} dates against Python’s calendar'
