"""Checks Valence without sharing its logic: an ordinary SMILES parser builds the bond graph, then the
shaped output must have every bond (ring closures too) exactly one bond length long, the right labels,
the right bond orders, and no two atoms on top of each other."""
import sys, math, random, json, time, statistics as st
from multiprocessing import Pool
sys.path.insert(0, 'src')
import uharfbuzz as hb

NAMED = {
 'methane': 'C', 'ethanol': 'CCO', 'acetic acid': 'CC(=O)O', 'aspirin': 'CC(=O)Oc1ccccc1C(=O)O', 'aspirin (Kekule)': 'CC(=O)OC1=CC=CC=C1C(=O)O',
 'paracetamol': 'CC(=O)Nc1ccc(O)cc1', 'ibuprofen': 'CC(C)Cc1ccc(C(C)C(=O)O)cc1', 'caffeine': 'CN1C(=O)N(C)c2ncn(C)c2C1=O', 'dopamine': 'NCCc1ccc(O)c(O)c1',
 'serotonin': 'NCCc1c[nH]c2ccc(O)cc12', 'melatonin': 'CC(=O)NCCc1c[nH]c2ccc(OC)cc12', 'nicotine': 'CN1CCCC1c1cccnc1', 'adrenaline': 'CNCC(O)c1ccc(O)c(O)c1',
 'vanillin': 'COc1cc(C=O)ccc1O', 'glucose': 'OCC1OC(O)C(O)C(O)C1O', 'naphthalene': 'c1ccc2ccccc2c1', 'anthracene': 'c1ccc2cc3ccccc3cc2c1', 'TNT': 'Cc1c([N+](=O)[O-])cc([N+](=O)[O-])cc1[N+](=O)[O-]',
 'glycine': 'NCC(=O)O', 'alanine': 'C[C@H](N)C(=O)O', 'chloroform': 'ClC(Cl)Cl', 'acetonitrile': 'CC#N', 'DMSO': 'CS(C)=O', 'sulfanilamide': 'Nc1ccc(S(N)(=O)=O)cc1',
 'biphenyl': 'c1ccccc1-c1ccccc1', 'tert-butanol': 'CC(C)(C)O', 'cyclopropane': 'C1CC1', 'indole': 'c1ccc2[nH]ccc2c1', 'thiophene': 'c1ccsc1', 'water': 'O', 'ammonia': 'N',
 'tetralin': 'C1CCc2ccccc2C1', 'DEET': 'CCN(CC)C(=O)c1cccc(C)c1', 'lidocaine': 'CCN(CC)CC(=O)Nc1c(C)cccc1C', 'Teflon dimer': 'FC(F)=C(F)F', 'benzocaine': 'CCOC(=O)c1ccc(N)cc1'}
REFUSE = ['c', 'n', 'o', 's', 'hello', 'CC(=O', 'C1CCCCCC1', 'C1CCC1', 'CC)C', 'C[Fe]', 'C%12CC%12', 'C.C', 'c1ccc(cc1)O', 'C1CC2C1C2', 'xyz', 'C(((((C)))))C', 'CQ', '[H]', 'CN1C=NC2=C1C(=O)N(C(=O)N2C)C']
REFUSE.remove('CC(=O')      # unfinished typing is drawn as far as it goes
ORG = ('Cl', 'Br', 'C', 'N', 'O', 'S', 'P', 'F', 'I', 'B', 'c', 'n', 'o', 's')
VALS = {'N': (3, 5), 'O': (2,), 'S': (2, 4, 6), 'P': (3, 5), 'B': (3,), 'C': (4,)}


def parse(s):
    atoms, bonds, stack, prev, order, rings, i = [], [], [], None, 1, {}, 0
    while i < len(s):
        c = s[i]
        if c == '(': stack.append(prev); i += 1; continue
        if c == ')': prev = stack.pop(); i += 1; continue
        if c in '=#-:/\\': order = {'=': 2, '#': 3}.get(c, 1); i += 1; continue
        if c.isdigit():
            if c in rings: bonds.append((rings.pop(c), prev, 1, True))
            else: rings[c] = prev
            i += 1; continue
        if c == '[':
            j = s.index(']', i); t = s[i + 1:j]; i = j + 1
            el, t = t[0], t[1:].replace('@', '')
            h = 0
            if t[:1] == 'H': t = t[1:]; h = int(t[0]) if t[:1].isdigit() else 1; t = t.lstrip('123')
            a = [el, h, {'+': 'p', '-': 'm', '': ''}[t]]
        else:
            el = next(e for e in ORG if s.startswith(e, i)); i += len(el); a = [el, None, '']
        atoms.append(a)
        if prev is not None: bonds.append((prev, len(atoms) - 1, order, False))
        prev, order = len(atoms) - 1, 1
    for n, a in enumerate(atoms):
        if a[1] is None:
            u = sum(b[2] for b in bonds if n in b[:2])
            v = VALS.get(a[0], ())
            a[1] = max(0, v[0] - u) if v and a[0] != 'C' or (a[0] == 'C' and len(atoms) == 1) else 0
        a[0] = a[0].capitalize()
    return atoms, bonds


_f = None


def shape(s, feats=None):
    global _f
    import build_valence as B
    if _f is None: _f = hb.Font(hb.Face(hb.Blob.from_file_path('dist/Valence.ttf')))
    b = hb.Buffer(); b.add_str(s); b.guess_segment_properties()
    t = time.perf_counter(); hb.shape(_f, b, feats or {}); dt = time.perf_counter() - t
    x = y = 0; out = []
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        out.append((B.order[i.codepoint], x + p.x_offset, y + p.y_offset, p.x_advance)); x += p.x_advance; y += p.y_advance
    return out, dt, B


def check(s):
    """None if the drawing is right, else a reason."""
    out, dt, B = shape(s)
    atoms, bonds = parse(s)
    if any(n.startswith('t') for n, *_ in out): return 'refused', dt
    hs = [(n, x, y) for n, x, y, _ in out if n[0] == 'H' and '_' in n]
    if len(hs) != len(atoms): return f'{len(hs)} atoms drawn, {len(atoms)} expected', dt
    for a, b, o, ring in bonds:
        d = math.dist(hs[a][1:], hs[b][1:])
        if abs(d - B.BOND) > 6: return f'bond {a}-{b} has length {d:.0f}', dt
    # what each atom carries: its own bond first, then a label, then closures
    n, own, labs, clos = -1, {}, {}, {}
    for g, x, y, _ in out:
        if g[0] == 'H' and '_' in g: n += 1
        elif g.startswith('bond'):
            o = {'1': 1, '2': 2, '3': 3}[g.split('_')[1][0]]
            if g[4] in 'xy': clos.setdefault(n, []).append(g)
            else: own[n] = o
            if math.dist((x, y), hs[n][1:]) > 1: return 'bond detached from atom', dt
        elif g.startswith('LH_'):
            labs[n] = B.LABEL[g[:-2]]
            if math.dist((x, y), hs[n][1:]) > 1: return 'label detached', dt
    for a, b, o, ring in bonds:
        if not ring and own.get(b) != o: return f'bond order {a}-{b}', dt
        if ring:      # one of this atom's closing strokes must run from the opener
            A_ = math.atan2(hs[b][2] - hs[a][2], hs[b][1] - hs[a][1])
            if not any(abs((int(g[5:].split('_')[0]) * 6 - math.degrees(A_) + 180) % 360 - 180) < 2 for g in clos.get(b, [])): return f'closure {a}-{b} not drawn', dt
    for i, (e, h, c) in enumerate(atoms):
        want = None if e == 'C' and not h else (e, h, c)
        if len(atoms) > 1 and e == 'C': want = None
        if labs.get(i) != want: return f'atom {i} label {labs.get(i)} wanted {want}', dt
    lo = min(math.dist(p[1:], q[1:]) for i, p in enumerate(hs) for q in hs[:i]) if len(hs) > 1 else 1e9
    w = out[-1][1] + out[-1][3]
    if min(h[1] for h in hs) < 150 or max(h[1] for h in hs) > w - 150: return 'atom outside reserved width', dt
    return ('overlap' if lo < 200 else None), dt


def rand(r, depth=0, n=None):
    """Random molecule within the documented subset."""
    s = ''
    for i in range(n or r.randint(1, 6)):
        last = i == (n or 99) - 1
        q = r.random()
        if q < .2 and depth < 2:
            d = str(r.randint(1, 4)) if depth == 0 else str(5 + depth)
            ring = r.choice(['c{d}ccccc{d}', 'c{d}ccc(X)cc{d}', 'C{d}CCCCC{d}', 'C{d}CCCC{d}', 'c{d}cccnc{d}', 'c{d}ccsc{d}', 'C{d}CC{d}', 'c{d}ccc8ccccc8c{d}', 'c{d}c(X)c[nH]c{d}', 'N{d}CCOCC{d}', 'C{d}=CC=CC=C{d}'])
            s += ring.replace('X', r.choice(['O', 'N', 'C', 'Cl', 'CC', 'C(=O)O'])).replace('{d}', d)
        else:
            s += r.choice(['C', 'C', 'C', 'C', 'O', 'N', 'S', 'C(=O)', 'C(C)', 'C(O)', 'N(C)', 'C(C)(C)', 'C(F)', 'C(CO)', 'C(N(C)C)', 'C=C', 'C#C', 'S(=O)(=O)'] if depth < 3 else ['C', 'O'])
    return s + r.choice(['', 'O', 'N', 'Cl', 'C(=O)O', 'C#N', 'Br', 'F', '[O-]'])


def job(seed):
    s = rand(random.Random(seed)); w, dt = check(s)
    return s, w, dt


if __name__ == '__main__':
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    fails = 0
    for n, s in NAMED.items():
        w, _ = check(s)
        if w: fails += 1; print(f'NAMED {n}: {s}: {w}')
    for s in REFUSE:
        out = shape(s)[0]
        if not all(g[0].startswith('t') for g in out): fails += 1; print('SHOULD REFUSE', s, [g[0] for g in out][:8])
    assert [g[0] for g in shape('CCO', {'calt': False})[0]] == ['t43', 't43', 't4F']
    two = [g[0] for g in shape('CCO hello c1ccccc1')[0]]
    assert sum(x.startswith('START') for x in two) == 2 and 't68' in two, two
    # compound names: any letter case, whole words only, and the same drawing as typing the SMILES
    names, seq = json.load(open('src/valence-names.json')), lambda s: [o[:3] for o in shape(s)[0]]
    for n, v in names.items():
        if 'smiles' in v:
            if check(v['smiles'])[0]: fails += 1; print('NAME', n, v['smiles'], check(v['smiles']))
            want = seq(v['smiles'])
        else: want = [('nm_' + n.lower().replace(' ', '_'), 0, 0)]
        for q in (n, n.lower(), n.upper()):
            if seq(q) != want: fails += 1; print('NAME', q, seq(q)[:4], want[:4])
        for q in (n + 's', 'x' + n) if ' ' not in n else ():       # in a two-word name the other word may be valid by itself
            if not all(g[0][0] == 't' or g[0] == 'space' for g in seq(q)): fails += 1; print('NAME SHOULD STAY TEXT', q, seq(q)[:4])
    # stored drawings: every bond must really be inked
    import build_valence as B
    from fontTools.ttLib import TTFont
    from fontTools.pens.pointInsidePen import PointInsidePen
    tf = TTFont('dist/Valence.ttf'); gs = tf.getGlyphSet(); real = dict(zip(B.order, tf.getGlyphOrder()))
    B.drawing(names['Camphor'])
    for n, v in names.items():
        if 'atoms' not in v: continue
        gl = gs[real[B.NM[n]]]
        def ink(x, y):
            q = PointInsidePen(gs, (x, y)); gl.draw(q); return q.getResult()
        for i, j, *_ in v['bonds']:
            (x0, y0), (x1, y1) = v['atoms'][i][3:], v['atoms'][j][3:]; D = math.dist((x0, y0), (x1, y1)); nx, ny = -(y1 - y0) / D, (x1 - x0) / D
            pts = [((x0 + (x1 - x0) * t) + 420 + nx * o, (y0 + (y1 - y0) * t) + 250 + ny * o) for t in (.45, .5, .55) for o in (0, 48)]
            if not any(ink(*q) for q in pts): fails += 1; print('BOND NOT INKED', n, i, j)
    mid = [g[0] for g in seq('drink cyclosporine daily')]
    assert 'nm_cyclosporine' in mid and mid[:5] == ['t64', 't72', 't69', 't6E', 't6B'], mid
    with Pool(16) as p: R = p.map(job, range(N), chunksize=25)
    from collections import Counter
    c = Counter((w or 'exact').split(' ')[0] if (w or '') not in ('overlap', 'refused') else w for _, w, _ in R)
    wrong = [(s, w) for s, w, _ in R if w not in (None, 'overlap')]
    for x in wrong[:12]: print(x)
    T = [check(s)[1] * 1000 for s in NAMED.values()]
    rep = dict(names=len(names), names_drawn_by_rules=sum('smiles' in v for v in names.values()), named=len(NAMED), named_or_refusal_failures=fails, random=N, exact=c['exact'], overlapping_layout=c['overlap'], wrong=len(wrong), shape_ms_median_max=[round(st.median(T), 1), round(max(T), 1)])
    print(rep); json.dump(rep, open('dist/valence-report.json', 'w'), indent=1)
    assert not fails and not wrong
