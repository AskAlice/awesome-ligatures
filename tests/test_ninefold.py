"""Checks Ninefold (through stock HarfBuzz) against solvers that share no code with it."""
import os, sys, time, random, json, statistics as st
from multiprocessing import Pool
import uharfbuzz as hb
from fontTools.ttLib import TTFont

sys.path.insert(0, 'src')
PATH = os.environ.get('NINEFOLD', 'dist/Ninefold.ttf')
U = [[r * 9 + c for c in range(9)] for r in range(9)] + [[r * 9 + c for r in range(9)] for c in range(9)]
U += [[(b // 3 * 3 + k // 3) * 9 + b % 3 * 3 + k % 3 for k in range(9)] for b in range(9)]
PEERS = [sorted({j for u in U if i in u for j in u} - {i}) for i in range(81)]


def solutions(p, limit=2, rnd=None):
    """Plain backtracking, most constrained cell first."""
    g = [int(ch) for ch in p.replace('.', '0')]
    if any(g[i] and g[i] == g[j] for i in range(81) for j in PEERS[i]): return []
    out = []

    def go():
        best = None
        for i in range(81):
            if not g[i]:
                o = set(range(1, 10)) - {g[j] for j in PEERS[i]}
                if best is None or len(o) < len(best[1]): best = (i, o)
                if len(o) < 2: break
        if best is None:
            out.append(''.join(map(str, g))); return len(out) >= limit
        o = sorted(best[1])
        if rnd: rnd.shuffle(o)
        for d in o:
            g[best[0]] = d
            if go(): return True
        g[best[0]] = 0
        return False
    go()
    return out


def fixpoint(p):
    """Set-based singles + locked candidates run until nothing changes."""
    c = [set(range(1, 10)) if ch == '.' else {int(ch)} for ch in p]
    while True:
        before = sum(map(len, c))
        for i in range(81):
            if len(c[i]) == 1:
                for j in PEERS[i]: c[j] -= c[i] if len(c[j]) > 1 else set()
        for u in U:
            for d in range(1, 10):
                w = [i for i in u if d in c[i]]
                if len(w) == 1: c[w[0]] = {d}
                for v in U:
                    if v is not u and len(set(u) & set(v)) == 3 and w and set(w) <= set(v):
                        for j in set(v) - set(u): c[j].discard(d)
        if sum(map(len, c)) == before: return c


_f = None


def font():
    global _f
    if _f is None:
        import build_ninefold as B
        blob = hb.Blob.from_file_path(PATH)
        _f = hb.Font(hb.Face(blob)), B.order
    return _f


def shape(text, feats=None):
    f, order = font()
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties()
    t = time.perf_counter(); hb.shape(f, b, feats or {}); dt = time.perf_counter() - t
    return [order[i.codepoint] for i in b.glyph_infos], dt, b


def board(gs):
    c = [set() for _ in range(81)]
    for g in gs:
        if g[0] in 'apcqk' and '_' in g:
            i, d = g[1:].split('_'); c[int(i)].add(int(d))
    return c


def make(seed):
    r = random.Random(seed)
    full = solutions('.' * 81, 1, r)[0]
    p = list(full)
    keep = r.choice([0, 0, 0, 28, 32, 36])
    for i in r.sample(range(81), 81):
        if sum(ch != '.' for ch in p) <= keep: break
        s, p[i] = p[i], '.'
        if len(solutions(''.join(p))) > 1: p[i] = s
    return ''.join(p), full


def job(seed):
    p, full = make(seed)
    gs, dt, _ = shape(p)
    c, fx = board(gs), fixpoint(p)
    placed = {int(g[1:].split('_')[0]): int(g.split('_')[1]) for g in gs if g[0] in 'pc' and '_' in g}
    wrong = sum(int(full[i]) != d for i, d in placed.items()) + sum(int(full[i]) not in c[i] for i in range(81))
    # contradiction: corrupt one clue so it breaks the puzzle
    r = random.Random(seed + 10 ** 6)
    i = r.choice([i for i in range(81) if p[i] != '.'])
    bad = p[:i] + r.choice([d for d in '123456789' if d != p[i]]) + p[i + 1:]
    kind = 'none' if solutions(bad, 1) else 'bad'
    v = [g for g in shape(bad)[0] if g.startswith('frame')][0]
    return dict(p=p, clues=81 - p.count('.'), wrong=wrong, solved=gs[0] == 'frame.done', fxsolved=all(len(x) == 1 for x in fx),
                same=c == fx, dt=dt, falsebad=gs[0] == 'frame.bad' or (kind == 'none' and v == 'frame.bad'),
                kind=kind, flagged=v == 'frame.bad')


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    # input guard: only exact 81-character runs become boards
    e = '53..7....6..195....98....6.8...6...34..8.3..17...2...6.6....28....419..5....8..79'
    assert shape(e)[0][0] == 'frame.done', shape(e)[0][:5]
    for t in (e[:-1], e + '1', '123', e + e):
        assert all(g.startswith('raw') for g in shape(t)[0]), t
    two = shape(e + ' ' + e)[0]
    assert two.count('frame.done') == 2
    off = shape(e, {'calt': False})[0]
    assert sum(g[0] == 'a' for g in off) == 9 * e.count('.'), 'round 0 must keep every candidate'
    with Pool(int(os.environ.get('JOBS', 24))) as pool: R = pool.map(job, range(n), chunksize=4)
    hard = [x for x in R if not x['solved']]
    B = [x for x in R if x['kind'] == 'bad']
    rep = dict(puzzles=n, wrong_digits=sum(x['wrong'] for x in R), solved=sum(x['solved'] for x in R),
               reference_solved=sum(x['fxsolved'] for x in R), identical_to_reference=sum(x['same'] for x in R),
               false_alarms=sum(x['falsebad'] for x in R), contradictions=len(B), contradictions_flagged=sum(x['flagged'] for x in B))
    for lo, hi in ((17, 25), (26, 30), (31, 81)):
        s = [x for x in R if lo <= x['clues'] <= hi]
        rep[f'solve_rate_{lo}_{hi}_clues'] = f"{sum(x['solved'] for x in s)}/{len(s)}"
    # timing alone on an idle machine, not in the pool
    T = [shape(x['p'])[1] * 1000 for x in R[:40]]
    rep['shape_ms_median_max'] = [round(st.median(T), 1), round(max(T), 1)]
    json.dump(rep, open(PATH[:-4] + '-report.json', 'w'), indent=1)
    print(json.dumps(rep, indent=1)); print('stuck example', hard[0]['p'] if hard else None)
    assert rep['wrong_digits'] == 0 and rep['false_alarms'] == 0
