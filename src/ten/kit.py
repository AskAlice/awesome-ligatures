"""A very small OpenType compiler: ordered substitution passes, mark filtering sets, positioning, colour."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.ttLib import newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.otlLib import builder as otl
from common import skeletons, stroke_path, poly, rect, tt

SK = skeletons()
SK['*'] = (240, [poly([(120, 130), (120, 370)]), poly([(16, 190), (224, 310)]), poly([(16, 310), (224, 190)])])
SK['^'] = (260, [poly([(0, 400), (130, 560), (260, 400)])])
SK['×'] = (250, [poly([(0, 125), (250, 375)]), poly([(0, 375), (250, 125)])])
SK['·'] = (0, [poly([(0, 250), (.6, 250)])])
SK['#'] = (340, [poly([(80, 60), (130, 500)]), poly([(220, 60), (270, 500)]), poly([(0, 190), (330, 190)]), poly([(10, 370), (340, 370)])])
SK['|'] = (0, [poly([(0, -80), (0, 640)])])
SK[';'] = (40, [SK[','][1][0], poly([(20, 350), (20.6, 350)])])
SK['’'] = SK["'"]
SK['"'] = (120, [poly([(0, 560), (0, 440)]), poly([(120, 560), (120, 440)])])
SK['—'] = (420, [poly([(0, 250), (420, 250)])])
SK['Ω'] = (430, [poly([(0, 0), (130, 0), (0, 120, 90), (0, 560, 200), (430, 560, 200), (430, 120, 90), (300, 0), (430, 0)])])
SK['µ'] = (320, [poly([(0, 390), (0, -170)]), poly([(0, 170), (0, 0, 150), (320, 0, 150), (320, 390)])])
SUP = {'²': '2', '³': '3', '¹': '1', '⁴': '4', '⁻': '-'}


def scale(strokes, s, dx=0, dy=0):
    return [[('L', p[1] * s + dx, p[2] * s + dy, p[3] * s + dx, p[4] * s + dy) if p[0] == 'L' else ('A', p[1] * s + dx, p[2] * s + dy, p[3] * s, *p[4:]) for p in k] for k in strokes]


for k_, v_ in SUP.items(): SK[k_] = (SK[v_][0] * .5, scale(SK[v_][1], .5, 0, 300))
PAL = {'red': ('#CF2020', '#FF7A70'), 'blue': ('#2458D6', '#7FA8FF'), 'green': ('#1C7C2C', '#6FD873'), 'amber': ('#8A6100', '#E6C229'), 'purple': ('#7A2FB5', '#C89BFF'),
       'teal': ('#0B7A67', '#4FD6BD'), 'orange': ('#B34D00', '#FF9F45'), 'pink': ('#B0327D', '#FF8FCB'), 'grey': ('#6A6F79', '#A2A6AF')}
HUES = list(PAL)


def txt(s, x=0, y=0, k=1, gap=170):
    """Strokes for a string, and its width."""
    out = []
    for c in s:
        if c == ' ': x += 260 * k; continue
        out += scale(SK[c][1], k, x, y); x += (SK[c][0] + gap) * k
    return out, x - gap * k


def width(s, k=1, gap=170): return txt(s, 0, 0, k, gap)[1]


def line(*pts): return poly(list(pts))


class Lk:
    def __init__(s, kind, flag=0, ms=None): s.kind, s.flag, s.ms = kind, flag, ms


class Font:
    def __init__(f, family, desc, ascent=1000, descent=-300):
        f.family, f.desc, f.asc, f.desc_ = family, desc, ascent, descent
        f.revision = 1.0
        f.order, f.marks, f.shape, f.layers, f.adv, f.cmap = [], set(), {}, {}, {}, {}
        f.main, f.helpers, f.sets, f.setix, f.pos, f.adjust = [], [], [], {}, [], {}
        f.g('.notdef'); f.g('space'); f.adv.update({'.notdef': 400, 'space': 340}); f.cmap.update({32: 'space', 160: 'space'})

    # ---- glyphs
    def g(f, n, mark=False):
        if n not in f.adv: f.order.append(n); f.adv[n] = 0
        if mark: f.marks.add(n)
        return n

    def m(f, n): return f.g(n, True)

    def ink(f, n, adv, *layers):
        """layers: (strokes or ('FILL', points), radius, colour or None)."""
        paths = []
        for strokes, rad, col in layers:
            q = pathops.Path()
            for s in strokes:
                if s and s[0] == 'FILL':
                    r = pathops.Path(); pen = r.getPen(); pen.moveTo(s[1][0]); [pen.lineTo(z) for z in s[1][1:]]; pen.closePath(); r.simplify(fix_winding=True)
                else: r = stroke_path([s], rad)
                r.draw(q.getPen())
            paths.append((q, col))
        f.g(n); f.adv[n] = round(adv)
        whole = pathops.Path(); [q.draw(whole.getPen()) for q, _ in paths]; f.shape[n] = tt(whole)
        if len(paths) == 1 and paths[0][1]: f.layers[n] = [(n, HUES.index(paths[0][1]))]
        elif any(c for _, c in paths):
            f.layers[n] = []
            for i, (q, c) in enumerate(paths): y = f.g(f'{n}.{i}'); f.shape[y] = tt(q); f.layers[n].append((y, HUES.index(c) if c else 0xFFFF))
        return n

    def comp(f, n, adv, parts, col=None):
        pen = TTGlyphPen({x: None for x in f.order})
        for x, dx, dy in parts: pen.addComponent(x, (1, 0, 0, 1, dx, dy))
        f.g(n); f.adv[n] = adv; f.shape[n] = pen.glyph()
        if col: f.layers[n] = [(n, HUES.index(col))]
        return n

    def text(f, chars, mono=0):
        """Ordinary letters, mapped from characters. Returns {char: glyph}."""
        T = {' ': 'space'}
        for c in chars:
            w = SK[c][0] * .9; a = mono or w + 170; n = f't{ord(c):02X}'
            f.ink(n, a, (scale(SK[c][1], .9, (a - w) / 2, 0), 36, None)); f.cmap[ord(c)] = T[c] = n
        return T

    # ---- substitution passes
    def _ms(f, gs):
        if gs is None: return None
        key = frozenset(gs); assert key <= f.marks, sorted(key - f.marks)[:5]
        if key not in f.setix: f.setix[key] = len(f.sets); f.sets.append(key)
        return f.setix[key]

    def _helper(f, m, ms=None):
        kind = 4 if any(isinstance(k, tuple) for k in m) else 2 if any(isinstance(v, list) for v in m.values()) else 1
        for h in f.helpers:
            if h.kind == kind and h.ms == ms and all(h.map.get(a, b) == b for a, b in m.items()): h.map.update(m); return h
        h = Lk(kind, 0x12 if ms is not None else 0, ms); h.map = dict(m); f.helpers.append(h)
        return h

    def subst(f, m):
        if m: h = Lk(2 if any(isinstance(v, list) for v in m.values()) else 1); h.map = m; f.main.append(h)

    def alternate(f, tag, mapping):
        """An opt-in single substitution at this point in the lookup order."""
        h = Lk(1)
        h.tag, h.map = tag, mapping
        f.main.append(h)

    def liga(f, m, ms=None):
        i = f._ms(ms); h = Lk(4, 0x12 if ms is not None else 0, i); h.map = m; f.main.append(h)

    def ctx(f, rules, ms=None, flag=0):
        """rules: (sets behind, nearest first), what, (sets ahead)[, actions]; first match wins.
        what = {glyph: new glyph | list | None}, or a list of sets with actions {index: mapping}.
        With ms, ordinary glyphs are skipped and only those marks are visible."""
        i = f._ms(ms); L = Lk(6, flag | (0x12 if ms is not None else 0), i); L.rules = []
        for r in rules:
            b, w, l = r[:3]
            if isinstance(w, dict): inp, acts = [list(w)], {0: w} if any(v is not None for v in w.values()) else {}
            else: inp, acts = w, r[3] if len(r) > 3 else {}
            if not all(inp) or not all(b) or not all(l): continue
            L.rules.append((b, inp, l, [(k, f._helper(m, i if any(isinstance(q, tuple) for q in m) else None)) for k, m in acts.items()]))
        if L.rules: f.main.append(L)

    # ---- positioning
    def attach(f, kids, parents, ms):
        """Each mark in kids hangs its origin on the previous visible parent's exit point."""
        f.pos.append((kids, parents, f._ms(ms)))

    # ---- output
    def color_tables(f, fb, palettes):
        """Install the colour layers. A variable colour font can extend this."""
        fb.setupCOLR(f.layers, version=0)
        fb.setupCPAL(list(palettes.values()), paletteLabels=list(palettes))

    def build(f, out=None, *, feature='calt', palettes=None, timestamp=None, names=None):
        out = out or 'dist/' + f.family
        fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(f.order); fb.setupCharacterMap(f.cmap)
        fb.setupGlyf({x: f.shape.get(x) or Glyph() for x in f.order}); gt = fb.font['glyf']
        fb.setupHorizontalMetrics({x: (max(0, round(f.adv[x])), getattr(gt[x], 'xMin', 0) or 0) for x in f.order})
        fb.setupHorizontalHeader(ascent=f.asc, descent=f.desc_)
        fb.font['head'].fontRevision = f.revision
        fb.setupNameTable({'familyName': f.family, 'styleName': 'Regular', 'version': f'Version {f.revision:.3f}',
                           'description': f.desc, **(names or {})})
        fb.setupOS2(sTypoAscender=f.asc, sTypoDescender=f.desc_, sTypoLineGap=0, usWinAscent=f.asc, usWinDescent=-f.desc_); fb.setupPost(keepGlyphNames=False)
        if palettes:
            f.color_tables(fb, palettes)
        elif f.layers:
            rgb = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)) + (1.0,)
            fb.setupCOLR(f.layers, version=0); fb.setupCPAL([[rgb(PAL[h][k]) for h in HUES] for k in (0, 1)], paletteTypes=[1, 2])
        F = fb.font; gid = F.getReverseGlyphMap(); cv = {}

        def cov(gs):
            key = frozenset(gs)
            if key not in cv: c = ot.Coverage(); c.glyphs = sorted(key, key=gid.get); cv[key] = c
            return cv[key]
        lks = f.helpers + f.main
        features = {}
        for i, lookup in enumerate(f.main, len(f.helpers)):
            features.setdefault(getattr(lookup, 'tag', feature), []).append(i)
        idx = {id(l): n for n, l in enumerate(lks)}

        def make(L):
            o = ot.Lookup(); o.LookupFlag, o.LookupType, subs = L.flag, 7, []
            if L.ms is not None: o.MarkFilteringSet = L.ms
            if L.kind == 1: s = ot.SingleSubst(); s.mapping = {a: b for a, b in L.map.items() if b is not None}; subs = [s]
            elif L.kind == 2: s = ot.MultipleSubst(); s.mapping = {a: b if isinstance(b, list) else [b] for a, b in L.map.items() if b is not None}; subs = [s]
            elif L.kind == 4:
                s = ot.LigatureSubst(); s.ligatures = {}; subs = [s]
                for seq, x in sorted(L.map.items(), key=lambda q: -len(q[0])):
                    q = ot.Ligature(); q.Component, q.CompCount, q.LigGlyph = list(seq[1:]), len(seq), x; s.ligatures.setdefault(seq[0], []).append(q)
            else:
                for b, i, l, acts in L.rules:
                    s = ot.ChainContextSubst(); s.Format = 3; subs.append(s)
                    s.BacktrackCoverage, s.InputCoverage, s.LookAheadCoverage = ([cov(x) for x in q] for q in (b, i, l))
                    s.BacktrackGlyphCount, s.InputGlyphCount, s.GlyphCount, s.LookAheadGlyphCount = len(b), len(i), len(i), len(l); s.SubstLookupRecord = []
                    for n, h in acts: q = ot.SubstLookupRecord(); q.SequenceIndex, q.LookupListIndex = n, idx[id(h)]; s.SubstLookupRecord.append(q)
                    s.SubstCount = len(acts)
            o.SubTable = []
            for s in subs: x = ot.ExtensionSubst(); x.Format, x.ExtensionLookupType, x.ExtSubTable = 1, L.kind, s; o.SubTable.append(x)
            o.SubTableCount = len(subs)
            return o

        def table(cls, lookups, feats):
            t = cls(); t.Version = 0x00010000; t.LookupList = ot.LookupList(); t.LookupList.Lookup = lookups; t.LookupList.LookupCount = len(lookups)
            fl = t.FeatureList = ot.FeatureList(); fl.FeatureRecord = []; fl.FeatureCount = len(feats)
            for tag in sorted(feats):
                r = ot.FeatureRecord(); r.FeatureTag = tag; q = r.Feature = ot.Feature(); q.FeatureParams = None; q.LookupListIndex, q.LookupCount = feats[tag], len(feats[tag]); fl.FeatureRecord.append(r)
            sl = t.ScriptList = ot.ScriptList(); sl.ScriptRecord = []; sl.ScriptCount = 2
            for tag in ('DFLT', 'latn'):
                r = ot.ScriptRecord(); r.ScriptTag = tag; s = r.Script = ot.Script(); s.LangSysRecord, s.LangSysCount = [], 0
                y = s.DefaultLangSys = ot.DefaultLangSys(); y.LookupOrder, y.ReqFeatureIndex, y.FeatureIndex, y.FeatureCount = None, 0xFFFF, list(range(len(feats))), len(feats); sl.ScriptRecord.append(r)
            return t
        F['GSUB'] = newTable('GSUB'); F['GSUB'].table = table(ot.GSUB, [make(L) for L in lks], features)
        P, feats = [], {}
        if f.adjust:
            o = ot.Lookup(); o.LookupFlag, o.LookupType = 0, 1
            o.SubTable = otl.buildSinglePos({x: otl.buildValue({'XAdvance': round(v)}) for x, v in f.adjust.items()}, gid); o.SubTableCount = len(o.SubTable)
            feats['dist'] = [0]; P.append(o)
        for kids, parents, ms in f.pos:
            b = otl.buildMarkBasePosSubtable({x: (0, otl.buildAnchor(0, 0)) for x in kids}, {x: {0: otl.buildAnchor(*map(round, v))} for x, v in parents.items()}, gid)
            n = ot.MarkMarkPos(); n.Format = 1; n.Mark1Coverage, n.Mark2Coverage, n.ClassCount, n.Mark1Array = b.MarkCoverage, b.BaseCoverage, b.ClassCount, b.MarkArray
            n.Mark2Array = ot.Mark2Array(); n.Mark2Array.Mark2Record = []
            for r in b.BaseArray.BaseRecord: q = ot.Mark2Record(); q.Mark2Anchor = r.BaseAnchor; n.Mark2Array.Mark2Record.append(q)
            n.Mark2Array.Mark2Count = len(n.Mark2Array.Mark2Record)
            o = ot.Lookup(); o.LookupFlag, o.LookupType, o.MarkFilteringSet, o.SubTable, o.SubTableCount = 0x10, 6, ms, [n], 1
            feats.setdefault('mkmk', []).append(len(P)); P.append(o)
        if P: F['GPOS'] = newTable('GPOS'); F['GPOS'].table = table(ot.GPOS, P, feats)
        F['GDEF'] = newTable('GDEF'); q = F['GDEF'].table = ot.GDEF(); q.Version = 0x00010002; q.AttachList = q.LigCaretList = q.MarkAttachClassDef = None
        q.GlyphClassDef = ot.GlyphClassDef(); q.GlyphClassDef.classDefs = {x: 3 if x in f.marks else 1 for x in f.order}
        s = q.MarkGlyphSetsDef = ot.MarkGlyphSetsDef(); s.MarkSetTableFormat = 1; s.Coverage = [cov(m) for m in f.sets]; s.MarkSetCount = len(f.sets)
        if timestamp is not None:
            F.recalcTimestamp = False
            F['head'].created = F['head'].modified = timestamp
        F.save(out + '.ttf'); F.flavor = 'woff2'; F.save(out + '.woff2')
        print(f'{f.family}: {len(f.order)} glyphs, {len(f.main)} passes, {os.path.getsize(out + ".woff2") // 1024} KB woff2', flush=True)
        return f


class Shaper:
    """Runs HarfBuzz on a built font and reports our own glyph names."""
    def __init__(s, f, path=None):
        import uharfbuzz as hb
        s.hb, s.f, s.font = hb, f, hb.Font(hb.Face(hb.Blob.from_file_path(path or f'dist/{f.family}.ttf')))

    def __call__(s, t):
        b = s.hb.Buffer(); b.add_str(t); b.guess_segment_properties(); s.hb.shape(s.font, b, {})
        x = y = 0; out = []
        for i, p in zip(b.glyph_infos, b.glyph_positions): out.append((s.f.order[i.codepoint], x + p.x_offset, y + p.y_offset)); x += p.x_advance; y += p.y_advance
        s.end = x
        return out

    def names(s, t): return [q[0] for q in s(t)]


ALNUM = [chr(c) for r in ((48, 58), (65, 91), (97, 123)) for c in range(*r)]
PLAIN = ALNUM + list(".,!?:-+=/'()&") + ['’', ';', '"', '—']
