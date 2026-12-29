"""python tests/test_ember.py [Regular] [Bold]: every name draws its icon, and everything else is shaped exactly as Fira Code shapes it."""
import glob, itertools, random, sys, time
sys.path[:0] = ['src/ember', 'src']
import uharfbuzz as hb
from fontTools.ttLib import TTFont
import build_ember as B


def shaper(p):
    f = hb.Font(hb.Face(hb.Blob.from_file_path(p)))
    def go(s, feats={}):
        b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(f, b, feats); return [(i.codepoint, p.x_advance) for i, p in zip(b.glyph_infos, b.glyph_positions)]
    return go


for w in sys.argv[1:] or ('Regular', 'Bold'):
    t = time.time(); new, old = shaper(f'dist/EmberCode-{w}.ttf'), shaper(f'vendor/FiraCodeNerdFont-{w}.ttf')
    F = TTFont(f'dist/EmberCode-{w}.ttf'); base = TTFont(f'vendor/FiraCodeNerdFont-{w}.ttf'); cm = base.getBestCmap(); gid = base.getReverseGlyphMap(); n0 = len(base.getGlyphOrder())
    D, alias, soft = B.load(); N, J = B.names(cm, alias); gl = F['glyf']; new_order = F.getGlyphOrder()
    own = {n: n0 + i for i, n in enumerate(D)}
    # 1. each name gives one glyph, which is the drawn icon or a copy of the right Nerd Font symbol, two cells wide
    seen = {}
    for n, g in N.items():
        r = new(f':{n}:'); assert len(r) == 1, (n, r); k = r[0][0]
        if g.startswith('ember:'): assert k == own[g[6:]], n
        elif k != gid[g]: q = gl[new_order[k]]; assert q.isComposite() and F.getGlyphID(q.components[0].glyphName) == gid[g], n
        else: assert not base['glyf'][g].numberOfContours, n
        if k != gid.get(g): assert r[0][1] == 2400, n
        seen[n] = k
    for k, v in J.items(): assert seen[k] == seen['nf-' + k], k
    # 1b. each drawn icon has two tones: a fill in the text colour under full-strength lines, and enough of the fill shows
    import pathops
    line = {n: new_order[n0 + i] for i, n in enumerate(D)}; fill = {n: new_order[n0 + len(D) + i] for i, n in enumerate(D)}     # saved fonts keep no glyph names
    C = F['COLR'].table; gs = F.getGlyphSet(); LL = C.LayerList.Paint; base1 = {r.BaseGlyph: r.Paint for r in C.BaseGlyphList.BaseGlyphPaintRecord}; base0 = {r.BaseGlyph: r for r in C.BaseGlyphRecordArray.BaseGlyphRecord}
    assert set(base1) == set(line.values())
    for n in D:
        p = base1[line[n]]; a, b = LL[p.FirstLayerIndex:p.FirstLayerIndex + p.NumLayers]
        assert (a.Glyph, b.Glyph) == (fill[n], line[n]) and a.Paint.PaletteIndex == b.Paint.PaletteIndex == 0xFFFF and a.Paint.Alpha < .5 and b.Paint.Alpha == 1, n
        r = base0[line[n]]; assert [x.LayerGlyph for x in C.LayerRecordArray.LayerRecord[r.FirstLayerIndex:r.FirstLayerIndex + r.NumLayers]] == [a.Glyph, b.Glyph], n
        q = [pathops.Path(), pathops.Path()]; [gs[x.Glyph].draw(y.getPen(glyphSet=gs)) for x, y in zip((a, b), q)]
        see = abs(pathops.op(*q, pathops.PathOp.DIFFERENCE).area); assert see > 40000, (n, see)
        x0, y0, x1, y1 = q[0].bounds; assert x0 >= 250 and x1 <= 2150, (n, q[0].bounds)
    # 2. badges, neighbours, and icons inside a sentence
    R = random.Random(5); L = [n for n in N if N[n].startswith('ember:')]; allb = list(B.BADGE)
    for _ in range(3000):
        ns = [R.choice(L if R.random() < .5 else list(seen)) for _ in range(R.randint(1, B.RUN))]
        if any(seen[n] < n0 for n in ns): continue
        bs = [R.choice(allb + [None] * 4) for _ in ns]; s = ''.join(f':{n}:' + (f'+{b}:' if b else '') for n, b in zip(ns, bs)); r = new(s)
        want = [x for n, b in zip(ns, bs) for x in ([seen[n]] + ([1] if b else []))]
        assert len(r) == len(want) and all(a == b[0] or a == 1 and b[1] == 0 for a, b in zip(want, r)), s
        assert new('see ' + s + ' ok')[4:-3] == r, s
    # 2b. typed colours and the ss20 fill: right drawings, right palette entry, badges still follow; Nerd Font symbols take no colour
    tint = lambda g: [(x.LayerGlyph, x.PaletteIndex) for r in [base0[new_order[g]]] for x in C.LayerRecordArray.LayerRecord[r.FirstLayerIndex:r.FirstLayerIndex + r.NumLayers]]
    pal = F['CPAL'].palettes[0]; assert len(pal) == B.CUSTOM + 1 + len(B.COLOURS)
    for n in D:
        r = new(f':{n}:', {'ss20': True}); assert len(r) == 1 and r[0][1] == 2400 and tint(r[0][0]) == [(fill[n], B.CUSTOM), (line[n], 0xFFFF)], n
        for i, (c, v) in enumerate(B.COLOURS.items()):
            r = new(f':{n}:+{c}:'); at = B.CUSTOM + 1 + i; e = pal[at]
            assert [a for _, a in r] == [2400, 0] and tint(r[0][0]) == [(fill[n], at), (line[n], 0xFFFF)] and f'#{e.red:02X}{e.green:02X}{e.blue:02X}' == v, (n, c)
            s = new(f'x :{n}:+{c}:+3: :{n}:+{c}::{n}:'); assert s[2:4] == r and s[4] == new(f':{n}:+3:')[1] and s[6:8] == r and s[8][0] == own[n] and len(s) == 9, (n, c)
    for s in (':python:', ':md-home:'): assert new(s + '+red:') == new(s) + old('+red:'), s
    for s in ('+red:', 'a+red:', ':nosuchname:+red:'): assert new(s) == old(s), s
    assert new(':home:+redd:')[1:] == old('+redd:')
    # 3. not a name: identical to Fira Code
    same = 0
    def eq(s):
        assert new(s) == old(s), s
    for s in ('a:home:b', 'std::home:', 'std::map<int>', '12:30:45', ':nosuchname:', '{user:home:}', ':home', 'home:', ':+1:', ':Home:', ': home:', ':home :', 'x ? y:home', 'a::b::home:', '_:home:', ':homes:', ':md-:', ':nf-md-nothing:', '9:home:'): eq(s); same += 1
    for _ in range(20000):
        n = R.choice(list(seen)); s = ':' + n; i = R.randrange(1, len(s)); s = s[:i] + R.choice('QZ (') + s[i:] + ':'
        eq(s); same += 1
    for p in glob.glob('src/**/*.py', recursive=True) + ['src/demo.html', 'README.md']:
        if 'ember' in p: continue
        for ln in open(p, encoding='utf-8'):
            ln = ln.rstrip()[:400]
            if ln and not any(x in ln for x in ('@@DATA', ':rocket:', ':home:')): eq(ln); same += 1
    for a in itertools.product('<>=!-|&:+*/.#~?', repeat=3): eq(' '.join(['', ''.join(a), ''])); same += 1
    # 4. switched off
    for n in L: assert new(f':{n}:', {'liga': False}) == old(f':{n}:'), n
    print(f'{w} OK: {len(N):,} names, {same:,} other texts unchanged ({time.time() - t:.0f}s)', flush=True)
