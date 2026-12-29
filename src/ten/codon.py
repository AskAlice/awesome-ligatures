"""Codon: reads DNA or RNA, finds the first ATG, and writes the protein underneath."""
from kit import *

AA = 'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG'        # standard code, TCAG order
N3 = dict(F='Phe', L='Leu', S='Ser', Y='Tyr', C='Cys', W='Trp', P='Pro', H='His', Q='Gln', R='Arg', I='Ile', M='Met', T='Thr', N='Asn', K='Lys', V='Val', A='Ala', D='Asp', E='Glu', G='Gly')
N3['*'] = 'Stop'
KIND = {**dict.fromkeys('AVLIFWPMG', 'amber'), **dict.fromkeys('STCYNQ', 'green'), **dict.fromkeys('KRH', 'blue'), **dict.fromkeys('DE', 'purple'), '*': 'red'}
W = 590


def make():
    f = Font('Codon', 'Translates DNA into protein beneath the letters.', 1000, -900)
    T = f.text([c for c in PLAIN if c.upper() not in 'ACGTU'], 0) | f.text('ACGTUacgtu', W)
    X = {b: [T[b], T[b.lower()]] + ([T['U'], T['u']] if b == 'T' else []) for b in 'TCAG'}
    P = lambda b, p: f.g(f'{b}_{p}')
    face = {}
    for b, gs in X.items():
        for i, x in enumerate(gs): face[x] = b + 'tUu'[i - 1] if i and b == 'T' else b + ('l' if i else '')
    st = lambda p: [P(face[x], p) for x in face]
    by = lambda b, p: [P(face[x], p) for x in X[b]]
    to = lambda p, b=None: {x: P(face[x], p) for x in face if b is None or x in X[b]}
    f.ctx([((by('A', 2), by('T', 1)), to('S', 'A') | to('S', 'G'), ()), ((by('G', 2), by('T', 1)), to('S', 'A'), ()), ((st(2),), to(3), ()), ((st(1),), to(2), ()), ((st(3),), to(1), ()),
           ((), to(1, 'A'), (X['T'], X['G']))])
    for a in set(AA):
        s, w = txt(N3[a], 0, 0, .5, 150); col = KIND[a]
        f.ink('aa_' + a, 0, (scale(s, 1, -W / 2 - w / 2, -560), 25, col), ([line((-1.5 * W + 60, -170), (.5 * W - 60, -170))], 18 if a not in 'M*' else 34, col))
    three = {b: by(b, 3) + by(b, 'S') for b in 'TCAG'}
    f.ctx([((by(a, 1),), {P(face[x], 2): [P(face[x], 2), 'aa_' + AA[16 * i + 4 * j + k]] for x in X[b]}, (three[c],))
           for i, a in enumerate('TCAG') for j, b in enumerate('TCAG') for k, c in enumerate('TCAG')])
    for x, n in face.items():
        for p in (1, 2, 3, 'S'): f.comp(f'{n}_{p}', W, [(x, 0, 0)])
    dim = {}
    for c in 'ACGTUacgtu': dim[T[c]] = f.ink('dim' + c, W, (scale(SK[c][1], .9, (W - SK[c][0] * .9) / 2, 0), 30, 'grey'))
    f.subst(dim)
    return f


DEMO = ['ATGGCCATTGTAATGGGCCGCTGAAAG', 'GGATGTGGCATAAACGT']


def verify(f, sh):
    import random
    r = random.Random(3); code = {a + b + c: AA[16 * i + 4 * j + k] for i, a in enumerate('TCAG') for j, b in enumerate('TCAG') for k, c in enumerate('TCAG')}
    for n in range(4000):
        s = ''.join(r.choice(r.choice(['ACGT', 'acgu'])) for _ in range(r.randint(1, 90))); t = s.upper().replace('U', 'T'); want, i = '', 0
        while True:
            i = t.find('ATG', i)
            if i < 0: break
            while i + 3 <= len(t):
                a = code[t[i:i + 3]]; want += a; i += 3
                if a == '*': break
            else: break
        got = ''.join(g[3] for g in sh.names(s) if g[:3] == 'aa_')
        assert got == want, (s, got, want)
    return '4,000 random sequences against a plain codon table'
