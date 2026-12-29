"""Ember Code: Fira Code + the Nerd Font symbols + drawn icons, all typed by name between colons.

  :rocket:            drawn icon             :python:  :md-home:  :nf-md-home:   Nerd Font symbol
  :bell:+red:         drawn icon with a coloured fill; a badge may follow, :bell:+red:+3:
  :bell:+3:           icon with a badge      a:home: and std::map: are left alone

How a name is read (GSUB, before any of Fira Code's own rules):
  1  a colon that starts a name (nothing word-like or another colon before it) is marked
  2  marked colon + set prefix + first letter -> one key glyph, so later searches stay short
  3  key + rest of the name + colon -> icon
  4  keys that led nowhere turn back into the text that was typed

Drawn icons are duotone: a fill in the text colour at SOFT strength, under the lines at full strength (COLR v1). Renderers
with only COLR v0 get a see-through grey fill instead, and those with neither get the lines alone.
A typed colour swaps the icon for a copy whose fill is that palette entry. Feature ss20 swaps in a copy whose fill is
palette entry CUSTOM, which CSS can set to anything; dist/ember.css has ready-made classes.
"""
import json, math, os, re, sys, urllib.request, zipfile, io
sys.path.insert(0, 'src')
import pathops
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.otlLib import builder as otl
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from common import poly, rect, stroke_path, tt

TAG = 'v3.5.1'
REL, RAW = f'https://github.com/ryanoasis/nerd-fonts/releases/download/{TAG}/FiraCode.zip', f'https://raw.githubusercontent.com/ryanoasis/nerd-fonts/{TAG}/glyphnames.json'
CELL, SIZE, LOW = 1200, 1700, -160                      # an icon is two cells wide and stands on the text line
U = SIZE / 24
BADGE = dict(check='#1C7C2C', plus='#2458D6', minus='#6A6F79', x='#CF2020', dot='#CF2020', **{str(i): '#CF2020' for i in range(1, 10)})
COLOURS = dict(red='#E5484D', orange='#F76B15', yellow='#E2A336', green='#30A46C', teal='#12A594', blue='#3B82F6', purple='#8E4EC6', pink='#D6409F')
CUSTOM = 6                                              # palette: 0-4 badges, 5 grey fallback, 6 the ss20 fill, 7 on COLOURS
SOFT = .32                                              # strength of the second tone
RUN = 5                                                 # icons that may touch each other, as in :star::star::star:
SETS = 'fa dev oct cod md linux seti weather fae pom iec custom'.split()   # which set a plain name comes from, best first


def fetch():
    os.makedirs('vendor', exist_ok=True)
    if not os.path.exists('vendor/glyphnames.json'): open('vendor/glyphnames.json', 'wb').write(urllib.request.urlopen(RAW).read())
    if not os.path.exists('vendor/FiraCodeNerdFont-Bold.ttf'):
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(REL).read()))
        for w in ('LICENSE', 'FiraCodeNerdFont-Regular.ttf', 'FiraCodeNerdFont-Bold.ttf'): open('vendor/' + w, 'wb').write(z.read(w))


# ---- drawings
def load():
    D, alias, soft = {}, {}, {}
    for ln in open('src/ember/icons.txt', encoding='utf-8'):
        if ln.startswith('#') or not ln.strip(): continue
        names, d, *under = ln.split('|'); names = [n.strip() for n in names.split(',')]; D[names[0]] = d.strip(); soft[names[0]] = under[0].strip() if under else 'holes'
        for n in names: assert n not in alias, n; alias[n] = names[0]
    return D, alias, soft


def parts(D, name):
    """-> [(filled, stroke)] in font units."""
    out = []; P = lambda x, y, *r: (x * U, (24 - y) * U, *(q * U for q in r))
    circ = lambda x, y, r: [('A', x * U, (24 - y) * U, r * U, 0, 360)]
    for op in D[name].split(';'):
        k, *a = op.split(); fill = k[0] == 'f' and len(k) == 2; k = k[-1] if fill else k
        if k == 'l':
            z = a[-1] == 'z'; out.append((fill, poly([P(*map(float, p.split(','))) for p in (a[:-1] if z else a)], z))); continue
        if k == 'star':
            out.append((0, poly([P(12 + r * math.sin(math.pi * i / 5), 12.8 - r * math.cos(math.pi * i / 5), .5) for i in range(10) for r in [4.3 if i % 2 else 10]], True))); continue
        if k == 'moon':                                 # a disc with a smaller disc taken out of its upper right
            (x, y, r), (X, Y, R) = (11.5, 12.5, 8.8), (15.8, 8.2, 6.6); d = math.dist((x, y), (X, Y)); base = math.atan2(y - Y, X - x)
            s, t = math.acos((d * d + r * r - R * R) / (2 * d * r)), math.acos((d * d + R * R - r * r) / (2 * d * R)); g = math.degrees
            out += [(0, [('A', x * U, (24 - y) * U, r * U, g(base + s), g(base - s) + 360)]), (0, [('A', X * U, (24 - Y) * U, R * U, g(base + math.pi - t), g(base + math.pi + t))])]; continue
        if k == 'use':
            dx, dy, s = map(float, a[1].split(',')); assert s == 1
            out += [(f, [('L', p[1] + dx * U, p[2] - dy * U, p[3] + dx * U, p[4] - dy * U) if p[0] == 'L' else ('A', p[1] + dx * U, p[2] - dy * U, *p[3:]) for p in q]) for f, q in parts(D, a[0])]; continue
        v = list(map(float, a[0].split(',')))
        if k == 'c': out.append((fill, circ(*v)))
        elif k == 'd': out.append((1, circ(*v, 1.25)))
        elif k == 'r': x0, y0, x1, y1, r = v; out.append((fill, rect(x0 * U, (24 - y1) * U, x1 * U, (24 - y0) * U, r * U)))
        elif k == 'a': x, y, r, p, q = v; out.append((0, [('A', x * U, (24 - y) * U, r * U, p, q)]))
        elif k == 'rays':
            x, y, r0, r1, n = v
            for i in range(int(n)):
                t = math.radians(90 + 360 * i / n); c, s = math.cos(t), math.sin(t); out.append((0, [('L', *P(x + r0 * c, y - r0 * s), *P(x + r1 * c, y - r1 * s))]))
        else: raise ValueError(op)
    return out


def solid(stroke):
    """The filled inside of a closed stroke."""
    from common import add_arc, ends
    p = pathops.Path(); n = p.getPen(); n.moveTo(ends(stroke[0])[0])
    for q in stroke: n.lineTo((q[3], q[4])) if q[0] == 'L' else add_arc(n, *q[1:])
    n.closePath(); p.convertConicsToQuads(.05); p.simplify(fix_winding=True); return p


def draw(D, name, rad):
    out = pathops.Path()
    for f, s in parts(D, name): out = pathops.op(out, solid(s) if f else stroke_path([s], rad), pathops.PathOp.UNION)
    out.simplify(fix_winding=True); return out


def under(D, soft, name, line):
    """The second tone: filled shapes that go beneath the lines."""
    out = pathops.Path()
    for op in soft[name].split(';'):
        op = op.strip(); cut = op[0] == '-'; op = op.lstrip('-')
        if op == 'holes':                               # the lines without their counters: outer contours run the other way from holes
            q = pathops.Path(); area = [c.area if not c.clockwise else -c.area for c in line.contours]; way = max(area, key=abs) > 0
            for c, a in zip(line.contours, area):
                if (a > 0) == way: c.draw(q.getPen())
            q.simplify(fix_winding=True)
        else:
            q = pathops.Path()
            for _, s in parts({'': op}, ''): q = pathops.op(q, solid(s), pathops.PathOp.UNION)
        out = pathops.op(out, q, pathops.PathOp.DIFFERENCE if cut else pathops.PathOp.UNION)
    out.simplify(fix_winding=True); return out


# ---- names
def names(cm, alias):
    """Every accepted name -> glyph drawn for it; and the sets behind it."""
    J = json.load(open('vendor/glyphnames.json', encoding='utf-8')); J.pop('METADATA'); N = {}
    for n, own in alias.items(): N[n] = 'ember:' + own
    order = sorted(J, key=lambda k: (SETS.index(k.split('-')[0]) if k.split('-')[0] in SETS else 99))
    for k in order: N['nf-' + k] = N[k] = cm[int(J[k]['code'], 16)]          # official names always win
    for k in order:
        g = N[k]
        s, bare = k.split('-', 1)
        if s in SETS and re.search('[a-z]', bare): N.setdefault(bare.replace('_', '-'), g)
    return N, J


def single(m): s = ot.SingleSubst(); s.mapping = m; return s
def multi(m): s = ot.MultipleSubst(); s.mapping = m; return s


def chain(gid, back, inp, ahead, act=None):
    s = ot.ChainContextSubst(); s.Format = 3; c = lambda q: [otl.buildCoverage(x, gid) for x in q]
    s.BacktrackCoverage, s.InputCoverage, s.LookAheadCoverage = c(back), c([inp]), c(ahead)
    s.BacktrackGlyphCount, s.InputGlyphCount, s.GlyphCount, s.LookAheadGlyphCount = len(back), 1, 1, len(ahead); s.SubstLookupRecord = []
    if act is not None: r = ot.SubstLookupRecord(); r.SequenceIndex, r.LookupListIndex = 0, act; s.SubstLookupRecord.append(r)
    s.SubstCount = len(s.SubstLookupRecord); return s


def lookup(kind, subs):
    o = ot.Lookup(); o.LookupFlag, o.LookupType, o.SubTable = 0, 7, []
    for s in subs: x = ot.ExtensionSubst(); x.Format, x.ExtensionLookupType, x.ExtSubTable = 1, kind, s; o.SubTable.append(x)
    o.SubTableCount = len(o.SubTable); return o


def ligas(m):
    """Ligature subtables, each small enough for 16-bit offsets."""
    by, out, cur, size = {}, [], {}, 0
    for seq, g in m.items(): by.setdefault(seq[0], {})[seq] = g
    for k, d in by.items():
        n = sum(len(q) * 2 + 4 for q in d) + 6; assert n < 60000, k
        if size + n > 50000: out.append(cur); cur, size = {}, 0
        cur.update(d); size += n
    return lookup(4, [otl.buildLigatureSubstSubtable(x) for x in out + [cur]])


def shift(o, k, seen):
    """Every reference to a lookup moves up by k."""
    if id(o) in seen: return
    seen.add(id(o))
    if isinstance(o, (list, tuple)): [shift(x, k, seen) for x in o]
    elif isinstance(o, ot.SubstLookupRecord): o.LookupListIndex += k
    elif hasattr(o, '__dict__'):
        if hasattr(o, 'ensureDecompiled'): o.ensureDecompiled()
        [shift(x, k, seen) for x in list(vars(o).values()) if isinstance(x, (list, tuple)) or hasattr(x, '__dict__')]


def flat(t, layers, gid):
    """Adds the COLR v0 records, for badges and as the icons' fallback."""
    from fontTools.colorLib.builder import populateCOLRv0
    populateCOLRv0(t, layers, gid)


def build(style):
    f = TTFont(f'vendor/FiraCodeNerdFont-{style}.ttf', lazy=False); f.ensureDecompiled(); cm = f.getBestCmap(); D, alias, soft = load(); N, J = names(cm, alias)
    gl, hm = f['glyf'], f['hmtx']; order = list(f.getGlyphOrder()); rad = U * (.92 if style == 'Regular' else 1.3)

    def add(n, adv, g):
        order.append(n); gl.glyphs[n] = g; g.recalcBounds(gl) if g.numberOfContours else None; hm.metrics[n] = (adv, getattr(g, 'xMin', 0) if g.numberOfContours else 0); return n
    f.setGlyphOrder(order); gl.glyphOrder = order
    pua = {}
    line = {n: draw(D, n, rad) for n in D}; place = lambda p: tt(p, 1, (2 * CELL - SIZE) / 2, LOW)
    for i, n in enumerate(D): add('ember:' + n, 2 * CELL, place(line[n])); pua[0x100000 + i] = 'ember:' + n
    for n in D: add('soft:' + n, 2 * CELL, place(under(D, soft, n, line[n])))
    icon = {}
    for g in dict.fromkeys(N.values()):                 # Nerd Font symbols overhang one cell; typed by name they get two, centred
        if g.startswith('ember:'): icon[g] = g; continue
        b = gl[g]
        if not b.numberOfContours: icon[g] = g; continue
        b.recalcBounds(gl); p = TTGlyphPen({g: None}); p.addComponent(g, (1, 0, 0, 1, round((2 * CELL - b.xMin - b.xMax) / 2), 0)); icon[g] = add('i:' + g, 2 * CELL, p.glyph(dropImpliedOnCurves=False))
    # badges: zero width, drawn back over the icon's lower right corner
    layers, pal = {}, ['#FFFFFF'] + sorted(set(BADGE.values())); num = f.getGlyphSet()
    from fontTools.pens.transformPen import TransformPen
    for b, col in BADGE.items():
        r = 380 if b != 'dot' else 260; X, Y = -560, 60; disc = solid([('A', X, Y, r, 0, 360)]); sym = pathops.Path()
        if b.isdigit():
            q = num[cm[ord(b)]]; s = pathops.Path(); q.draw(s.getPen(glyphSet=num)); x0, y0, x1, y1 = s.bounds; k = .37
            s.draw(TransformPen(sym.getPen(), (k, 0, 0, k, X - k * (x0 + x1) / 2, Y - k * (y0 + y1) / 2)))
        else:
            L = {'check': [[(-170, -10), (-50, -130), (170, 130)]], 'plus': [[(-170, 0), (170, 0)], [(0, -170), (0, 170)]], 'minus': [[(-170, 0), (170, 0)]], 'x': [[(-130, -130), (130, 130)], [(-130, 130), (130, -130)]], 'dot': []}[b]
            if L: sym = stroke_path([poly([(X + x, Y + y) for x, y in q]) for q in L], 48)
        whole = pathops.op(disc, sym, pathops.PathOp.DIFFERENCE) if b != 'dot' else disc
        add('b:' + b, 0, tt(whole)); add(f'b:{b}.0', 0, tt(disc)); layers['b:' + b] = [(f'b:{b}.0', pal.index(col))]
        if b != 'dot': add(f'b:{b}.1', 0, tt(sym)); layers['b:' + b].append((f'b:{b}.1', 0))
    # coloured fills: the same two drawings, with the fill in a palette colour
    tints = {'duo': CUSTOM, **{c: CUSTOM + 1 + i for i, c in enumerate(COLOURS)}}; assert len(pal) + 1 == CUSTOM
    for c, at in tints.items():
        for n in D: p = TTGlyphPen({'ember:' + n: None}); p.addComponent('ember:' + n, (1, 0, 0, 1, 0, 0)); layers[add(f't:{c}:{n}', 2 * CELL, p.glyph(dropImpliedOnCurves=False))] = [('soft:' + n, at), ('ember:' + n, 0xFFFF)]
    for c in COLOURS: add('c:' + c, 0, Glyph())
    # rules
    T = lambda s: tuple(cm[ord(c)] for c in s); blank = lambda n, g: add(n, CELL, Glyph()) and n
    go, plus, tint = blank(':go', 0), blank('+go', 0), blank('+tint', 0); sets = {k.split('-')[0] + '-' for k in J}; pre = sorted(sets | {'nf-' + s for s in sets}, key=len, reverse=True)
    keys, full = {}, {}
    for n, g in N.items():
        p = next((p for p in pre if n.startswith(p) and len(n) > len(p)), ''); k = p + n[len(p)]
        if k not in keys: keys[k] = blank('k:' + k, 0)
        full[(keys[k],) + T(n[len(p) + 1:] + ':')] = icon[g]
    f.setGlyphOrder(order); gl.glyphOrder = order; gid = {n: i for i, n in enumerate(order)}
    word = {g for c, g in cm.items() if chr(c).isalnum() and c < 0xE000 or c == 95}; low = set(T('abcdefghijklmnopqrstuvwxyz0123456789')); colon, pl = T(':+')
    G = f['GSUB'].table; K = 8 * RUN; end = K + len(G.LookupList.Lookup)
    shift(G.LookupList, K, set())
    icons = set(icon.values()) - {g for g in icon.values() if not gl[g].numberOfContours}
    # One round reads names that stand apart. In :a::b: the second name only shows once the first has become an icon, so rounds repeat.
    keyed, named, badged = ligas({(go,) + T(k): g for k, g in keys.items()}), ligas(full), ligas({**{(q,) + T(b + ':'): 'b:' + b for q in (plus, tint) for b in BADGE}, **{(tint,) + T(c + ':'): 'c:' + c for c in COLOURS}})
    undo, unplus = lookup(2, [multi({go: [colon], **{g: list(T(':' + k)) for k, g in keys.items()}})]), lookup(1, [single({plus: pl, tint: pl})])
    drawn, hue = {'ember:' + n for n in D}, {'c:' + c for c in COLOURS}
    done = icons | hue | {'b:' + b for b in BADGE}; badge = lookup(6, [chain(gid, [drawn], [pl], [low], end + 2), chain(gid, [icons | hue], [pl], [low], end + 1)])
    dye = lookup(6, [chain(gid, [], drawn, [['c:' + c]], end + 4 + i) for i, c in enumerate(COLOURS)])
    first = lookup(6, [chain(gid, [word | {colon}], [colon], []), chain(gid, [], [colon], [low], end)]); later = lookup(6, [chain(gid, [done], [colon], [low], end)])
    main = [l for i in range(RUN) for l in (later if i else first, keyed, named, undo, badge, badged, unplus, dye)]
    assert len(main) == K
    G.LookupList.Lookup = main + G.LookupList.Lookup + [lookup(1, [single({colon: go})]), lookup(1, [single({pl: plus})]), lookup(1, [single({pl: tint})])] + [lookup(1, [single({'ember:' + n: f't:{c}:{n}' for n in D})]) for c in tints]; G.LookupList.LookupCount = len(G.LookupList.Lookup)
    # Fira Code's features keep their (moved) lookups; the names go in "liga", so apps can switch them off
    recs = G.FeatureList.FeatureRecord; [setattr(r.Feature, 'LookupListIndex', [i + K for i in r.Feature.LookupListIndex]) for r in recs]
    old, fresh = list(recs), []
    for tag, use in ('liga', list(range(K))), ('ss20', [end + 3]):
        r = ot.FeatureRecord(); r.FeatureTag = tag; r.Feature = ot.Feature(); r.Feature.FeatureParams = None; r.Feature.LookupListIndex, r.Feature.LookupCount = use, len(use); fresh.append(r)
    recs.extend(fresh); recs.sort(key=lambda q: q.FeatureTag); to = {i: next(j for j, q in enumerate(recs) if q is o) for i, o in enumerate(old)}; new = [j for j, q in enumerate(recs) if any(q is r for r in fresh)]
    G.FeatureList.FeatureCount = len(recs)
    for s in G.ScriptList.ScriptRecord:
        for y in [s.Script.DefaultLangSys] + [l.LangSys for l in s.Script.LangSysRecord]:
            if y: y.FeatureIndex = sorted([to[i] for i in y.FeatureIndex] + new); y.FeatureCount = len(y.FeatureIndex)
    # everything else
    from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
    for t in f['cmap'].tables:
        if t.format == 12: t.cmap.update(pua)
    rgb = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)
    TEXT = 0xFFFF; pal_rgb = [rgb(c) for c in pal] + [(.5, .5, .5, .45), rgb(COLOURS['orange'])] + [rgb(c) for c in COLOURS.values()]
    paint = lambda g, a: {'Format': ot.PaintFormat.PaintGlyph, 'Glyph': g, 'Paint': {'Format': ot.PaintFormat.PaintSolid, 'PaletteIndex': TEXT, 'Alpha': a}}
    f['COLR'] = colr = buildCOLR({'ember:' + n: (ot.PaintFormat.PaintColrLayers, [paint('soft:' + n, SOFT), paint('ember:' + n, 1)]) for n in D}, version=1, glyphMap=gid)
    layers.update({'ember:' + n: [('soft:' + n, len(pal)), ('ember:' + n, TEXT)] for n in D}); flat(colr.table, layers, gid)
    f['CPAL'] = buildCPAL([pal_rgb])
    if 'PfEd' in f: del f['PfEd']
    f['post'].formatType = 3.0; f['maxp'].numGlyphs = len(order)
    if 'GDEF' in f and f['GDEF'].table.GlyphClassDef: f['GDEF'].table.GlyphClassDef.classDefs.update({n: 1 for n in order if n[:2] in ('i:', 'b:', 'k:', 't:', 'c:') or n.startswith(('ember:', 'soft:'))})
    nm = f['name']; nm.names = [q for q in nm.names if q.nameID in (0, 7, 8, 9, 11, 12, 13, 14) and q.platformID == 3]; ps = 'EmberCode-' + style
    for i, s in {1: 'Ember Code', 2: style, 3: ps + ' 1.000', 4: 'Ember Code' + (' Bold' if style == 'Bold' else ''), 5: 'Version 1.000; Fira Code 6.002; Nerd Fonts 3.5.1', 6: ps,
                 10: 'Fira Code with icons typed by name, such as :rocket:. Includes symbols from the Nerd Fonts project; see EMBER-CREDITS.md.'}.items(): nm.setName(s, i, 3, 1, 0x409)
    f['head'].fontRevision = 1.0
    f.save(f'dist/{ps}.ttf'); f.flavor = 'woff2'; f.save(f'dist/{ps}.woff2')
    if style == 'Regular':
        J2, src = {}, {N[k]: k.split('-')[0] for k in J}
        for n, g in N.items():
            if not n.startswith('nf-'): J2.setdefault(g, []).append(n)
        json.dump([[('ember' if g.startswith('ember:') else src[g]), min(v, key=lambda q: (q.split('-')[0] + '-' in sets, v.index(q)))] + [q for q in v] for g, v in J2.items()], open('dist/ember-names.json', 'w'), separators=(',', ':'))
    print(f'{ps}: {len(D)} drawn, {len(set(icon.values()))} icons, {len(N)} names, {len(order)} glyphs, {os.path.getsize(f"dist/{ps}.ttf") >> 10} KB ttf, {os.path.getsize(f"dist/{ps}.woff2") >> 10} KB woff2')



def css():
    """dist/ember.css: the font, and classes that colour the drawn icons."""
    face = ''.join(f'@font-face{{font-family:"Ember Code";src:url(EmberCode-{s}.woff2) format("woff2");font-weight:{w}}}\n' for s, w in (('Regular', 400), ('Bold', 700)))
    rule = lambda n, c: f'@font-palette-values --duo-{n}{{font-family:"Ember Code",Ember;override-colors:{CUSTOM} {c}}}\n.duo-{n}{{font-feature-settings:"ss20";font-palette:--duo-{n}}}\n'
    open('dist/ember.css', 'w', newline='\n').write(f'''/* Ember Code: icons typed by name, such as :rocket:

   <span class="ember duo-red">:rocket:</span>                  red fill, line in the text colour
   <span class="ember duo-red duo-line-blue">:rocket:</span>    red fill, blue line

   A class works on one icon or on a whole block. duo-line-* sets "color", so it colours letters in the block too.
   Your own colour, see-through if you like:
     @font-palette-values --brand {{ font-family: "Ember Code"; override-colors: {CUSTOM} rgb(255 0 128 / .5); }}
     .duo-brand {{ font-feature-settings: "ss20"; font-palette: --brand; }}
   The "font" shorthand resets both properties, so set it on a parent or before these classes. */
{face}/* classes */
.ember{{font-family:"Ember Code",monospace}}
''' + ''.join(rule(n, c) for n, c in COLOURS.items()) + ''.join(f'.duo-line-{n}{{color:{c}}}\n' for n, c in COLOURS.items()))


if __name__ == '__main__':
    fetch(); css(); [build(s) for s in sys.argv[1:] or ('Regular', 'Bold')]
