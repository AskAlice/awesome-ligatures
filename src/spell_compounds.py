"""Needs RDKit. For every compound, looks for a SMILES spelling that Valence's own rules lay out cleanly.
Compounds with none (cages, giant rings) or whose identity is their handedness get a stored drawing instead.
compounds.json -> valence-names.json: {name: {"smiles": s} or {"atoms": [...], "bonds": [...]}}"""
import json, math, os, random, sys
from multiprocessing import Pool
sys.path[:0] = ['src', 'tests']
from rdkit import Chem, RDLogger
from rdkit.Chem import rdDepictor
RDLogger.DisableLog('rdApp.*')
TRIES, BOND = 15000, 600
MIRROR = {'Spearmint', 'Caraway'}
PICK = {'Caffeine': 'CN1C(=O)N(C)c2ncn(C)c2C1=O'}       # the usual way to write it


def crossing(p, bonds):
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    n = 0
    for i, (a, b) in enumerate(bonds):
        for c, d in bonds[:i]:
            if len({a, b, c, d}) == 4 and side(p[a], p[b], p[c]) * side(p[a], p[b], p[d]) < 0 and side(p[c], p[d], p[a]) * side(p[c], p[d], p[b]) < 0: n += 1
    return n


def closest(p, bonds):
    near = {frozenset(b) for b in bonds}
    return min((math.dist(p[i], p[j]) for i in range(len(p)) for j in range(i) if frozenset((i, j)) not in near), default=9999)


def geometry_ok(m, p):
    for b in m.GetBonds():
        st = str(b.GetStereo())
        if st in ('STEREOZ', 'STEREOE'):
            i, j = b.GetBeginAtomIdx(), b.GetEndAtomIdx(); q, r = b.GetStereoAtoms()
            s = lambda k: (p[j][0] - p[i][0]) * (p[k][1] - p[i][1]) - (p[j][1] - p[i][1]) * (p[k][0] - p[i][0])
            if (s(q) * s(r) > 0) != (st == 'STEREOZ'): return False
    return True


def spelled(m, seed, kekule=True):
    import test_valence as T
    Chem.rdBase.SeedRandomNumberGenerator(seed)
    k = Chem.Mol(m)
    if kekule: Chem.Kekulize(k, clearAromaticFlags=True)
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in k.GetBonds()]
    best, seen = None, set()
    for n in range(TRIES):
        if best and n > 1500: break
        s = Chem.MolToSmiles(k, doRandom=True, isomericSmiles=False)
        if s in seen or '%' in s: continue
        seen.add(s)
        if T.check(s)[0]: continue
        perm = json.loads(k.GetProp('_smilesAtomOutputOrder').replace(',]', ']'))
        out = T.shape(s)[0]
        hs = [(x, y) for n, x, y, _ in out if n[0] == 'H' and '_' in n]
        p = [None] * len(hs)
        for a, q in zip(perm, hs): p[a] = q
        # hydrogens as RDKit counts them
        if any(a[0] != 'C' and a[1] != m.GetAtomWithIdx(i).GetTotalNumHs() for i, a in zip(perm, T.parse(s)[0])): continue
        if not geometry_ok(m, p) or crossing(p, bonds): continue
        d = closest(p, bonds)
        w, h = (max(q[i] for q in p) - min(q[i] for q in p) for i in (0, 1))
        if d < 560: continue
        key = (max(w * .6, h), len(s))
        if best is None or key < best[0]: best = (key, s)
    return best and best[1]


def drawn(m):
    best = None
    for gen in (False, True):
        q = Chem.Mol(m); rdDepictor.SetPreferCoordGen(gen); rdDepictor.Compute2DCoords(q)
        rdDepictor.StraightenDepiction(q)
        c = q.GetConformer(); p = [(c.GetAtomPosition(i).x, c.GetAtomPosition(i).y) for i in range(q.GetNumAtoms())]
        bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in q.GetBonds()]
        L = sorted(math.dist(p[a], p[b]) for a, b in bonds)[len(bonds) // 2]
        p = [(x / L * BOND, y / L * BOND) for x, y in p]
        key = (crossing(p, bonds), -min(closest(p, bonds), 500))
        if best is None or key < best[0]: best = (key, q, p)
    _, q, p = best
    Chem.Kekulize(q, clearAromaticFlags=True); Chem.WedgeMolBonds(q, q.GetConformer())
    x0, x1 = min(x for x, _ in p), max(x for x, _ in p); y0, y1 = min(y for _, y in p), max(y for _, y in p)
    p = [(round(x - x0), round(y - (y0 + y1) / 2)) for x, y in p]
    atoms = [[a.GetSymbol(), a.GetTotalNumHs(), a.GetFormalCharge(), *p[a.GetIdx()]] for a in q.GetAtoms()]
    ri, bonds = q.GetRingInfo(), []
    for b in q.GetBonds():
        i, j, o = b.GetBeginAtomIdx(), b.GetEndAtomIdx(), int(b.GetBondTypeAsDouble()); d = str(b.GetBondDir()); side = 0
        if o == 2 and 1 not in (q.GetAtomWithIdx(i).GetDegree(), q.GetAtomWithIdx(j).GetDegree()):
            rs = [r for r in ri.AtomRings() if i in r and j in r and len(r) < 9]
            ref = min(rs, key=lambda r: (len(r) != 6, len(r))) if rs else [n.GetIdx() for e in (i, j) for n in q.GetAtomWithIdx(e).GetNeighbors() if n.GetIdx() not in (i, j)]
            cx, cy = sum(p[a][0] for a in ref) / len(ref), sum(p[a][1] for a in ref) / len(ref)
            v = (p[j][0] - p[i][0]) * (cy - p[i][1]) - (p[j][1] - p[i][1]) * (cx - p[i][0]); side = 1 if v >= 0 else -1
        bonds.append([i, j, o, side, {'BEGINWEDGE': 'w', 'BEGINDASH': 'h'}.get(d, '')])
    return dict(atoms=atoms, bonds=bonds, crossings=best[0][0])


def read_back(v):
    """The stored drawing as a chemist would read it: coordinates, bond orders and wedges only."""
    L = ['', '', '', f"{len(v['atoms']):3}{len(v['bonds']):3}  0  0  1  0            999 V2000"]
    L += [f"{x / BOND * 1.5:10.4f}{y / BOND * 1.5:10.4f}{0:10.4f} {el:<3} 0  0  0  0  0  0" for el, h, c, x, y in v['atoms']]
    L += [f"{i + 1:3}{j + 1:3}{o:3}{dict(w=1, h=6).get(w, 0):3}" for i, j, o, _, w in v['bonds']]
    L += [f"M  CHG  1{i + 1:4}{a[2]:4}" for i, a in enumerate(v['atoms']) if a[2]] + ['M  END']
    m = Chem.MolFromMolBlock('\n'.join(L)); assert [a.GetTotalNumHs() for a in m.GetAtoms()] == [a[1] for a in v['atoms']]
    return Chem.MolToSmiles(m)


def job(x):
    n, s, seed = x; m = Chem.MolFromSmiles(s)
    if n in PICK: return n, s, PICK[n]
    r = None if n in MIRROR or m.GetNumAtoms() > 45 else spelled(m, seed) or spelled(m, seed, False)
    return n, s, r


if __name__ == '__main__':
    import build_valence; build_valence.build()      # the font tested must match the glyph list tested
    C = json.load(open('src/compounds.json')); out = {}
    uniq = {}
    for n, s in C.items(): uniq.setdefault((s, n in MIRROR), n)
    with Pool(12) as p: R = {(s, n in MIRROR): r for n, s, r in p.imap_unordered(job, [(n, s, 7 + i) for i, ((s, _), n) in enumerate(uniq.items())])}
    for n, s in C.items():
        r = R[s, n in MIRROR]
        out[n] = {'smiles': r} if r else drawn(Chem.MolFromSmiles(s))
        if r: assert Chem.CanonSmiles(r) == Chem.MolToSmiles(Chem.MolFromSmiles(s), isomericSmiles=False), (n, r)
        else: print('drawing:', n, len(out[n]['atoms']), 'atoms, crossings', out[n].pop('crossings'), '' if read_back(out[n]) == Chem.CanonSmiles(s) else f'READS BACK AS {read_back(out[n])} NOT {Chem.CanonSmiles(s)}')
    json.dump(out, open('src/valence-names.json', 'w'), separators=(',', ':'))
    print(sum('smiles' in v for v in out.values()), 'spelled,', sum('atoms' in v for v in out.values()), 'drawings')
    for n in list(out)[:22]: print(n, out[n].get('smiles', 'DRAWING'))
