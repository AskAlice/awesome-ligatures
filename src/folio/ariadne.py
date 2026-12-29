"""Ariadne. Shortest paths through rectangular mazes, entirely in OpenType.

A cell is a glyph. During the flood each reached cell remembers which
neighbour first touched it. A second series of passes follows these arrows
from E to S, leaving a connected thread. The rendering passes don't search.
"""
from itertools import product

from press import Press
from temple import KEYS, PALETTES, draw

NAME = 'Ariadne'
LIMIT = 9
SAMPLES = [
    ('Courtyard', '[S..#.../.#.#.#./.#...#./.###.#./...#.#./.#...#./.#####E]'),
    ('Switchbacks', '[S......#/######.#/.......#/.#######/.......E]'),
    ('The long way', '[S#..E/.#.#./.#.#./...#.]'),
    ('Sealed', '[S..#./.#.#./..#../.#..E]'),
]
DESCRIPTION = 'Draw a maze. The font finds a shortest route through it.'
PROMPT = 'S starts, E ends, # blocks, . clears and / starts a row'

DIRECTIONS = 'NWES'
OPPOSITE = dict(zip(DIRECTIONS, 'SEWN'))
SIZE = range(1, LIMIT+1)
BOARDS = [(w, h) for w, h in product(SIZE, repeat=2) if w*h > 1]


def parse(f):
    """Gate the solver on both rectangularity and exactly one pair of ends.
    At each speculative step keep the original character for lossless fallback.
    """
    t = f.t
    values = '.#SsEe'
    cells = [t[c] for c in values]
    lead = {wh: f.m('left%d.%d' % wh) for wh in BOARDS}
    end = f.m('close')
    raw = {c: f.m('raw'+t[c]) for c in values+'/'}
    possible = []
    for (w, h), first in lead.items():
        types = ([cells]*w + [[t['/']]])*h
        types[-1] = [t[']']]
        possible.append(((), {t['[']: first}, types))
    f.ctx(possible)
    f.ctx([((list(lead.values())+list(raw.values()),),
            {**{t[c]: g for c, g in raw.items()}, t[']']: end}, ())])

    # Only the sentinels, starts and exits are visible through this filter.
    # A duplicate, a missing endpoint or a neighbouring board cannot match.
    start = [raw['S'], raw['s']]
    exit_ = [raw['E'], raw['e']]
    valid = {first: f.m('ok'+first) for first in lead.values()}
    f.ctx([((), valid, (start, exit_, [end])), ((), valid, (exit_, start, [end]))],
          ms=[*lead.values(), *valid.values(), *start, *exit_, end])
    token = {c: f.m('ok'+t[c.upper()]) for c in values+'/'}
    close = f.m('okClose')
    f.ctx([(([*valid.values(), *token.values()],),
            {**{g: token[c] for c, g in raw.items()}, end: close}, ())])
    f.subst({**{first: t['['] for first in lead.values()},
             **{g: t[c] for c, g in raw.items()}, end: t[']']})

    # Bind the opening character and the first cell. Propagate row pitch
    # through the slash glyphs before unrolling each slash into padding.
    seals = {(w, h, c): f.m(f'open{w}.{h}.{t[c]}') for w, h in BOARDS for c in '.#SE'}
    f.liga({(valid[lead[w, h]], token[c]): g for (w, h, c), g in seals.items()})
    widths = {w: f.m(f'pitch{w}') for w in SIZE}
    f.ctx([(([widths[w]]+[g for (k, _, _), g in seals.items() if k == w],),
            {token['/']: widths[w]}, ()) for w in SIZE],
          ms=[*seals.values(), *widths.values(), token['/'], close])
    frame = {(w, h): f.g(f'frame{w}_{h}') for w, h in BOARDS}
    kind = {c: f.g(k) for c, k in zip('.#SE', ('open', 'rock', 'source', 'target'))}
    stop = f.g('finish')
    f.adv[stop] = 1000
    f.subst({**{g: [frame[w, h], kind[c]] for (w, h, c), g in seals.items()},
             **{token[c]: g for c, g in kind.items()}, close: stop,
             **{g: [f.g(f'break{w}')]+[f.g('pad')]*(LIMIT-w) for w, g in widths.items()}})


def solve(f):
    """Unroll an edge-synchronous breadth-first search, then trace one path."""
    seen = {d: f.g('seen'+d) for d in DIRECTIONS}
    new = {d: f.g('new'+d) for d in DIRECTIONS}
    found = {d: f.g('found'+d) for d in DIRECTIONS}
    begin = {d: f.g('begin'+d) for d in DIRECTIONS}
    link = {(p, q): f.g('link'+p+q) for p in DIRECTIONS for q in DIRECTIONS if p != q}
    inside = ['rock', 'pad', 'source', 'target', 'open', *seen.values(), *new.values(),
              *found.values(), *begin.values(), *link.values()] + [f'break{k}' for k in SIZE]

    def neighbour(d, who, mapping):
        # All rows now have a stride of LIMIT+1 including the separating
        # walls. Blank padding is traversed by a vertical test, never entered.
        context = [inside]*LIMIT+[who] if d in 'NS' else [who]
        return (context, mapping, ()) if d in 'NW' else ((), mapping, context)

    # A glyph in 'new' is deliberately invisible to the current wave.
    # Otherwise the shaper's left-to-right walk would give some paths a
    # head start. Equal-length paths choose parents in N, W, E, S order.
    reached = ['source', *seen.values()]
    grow = [neighbour(d, reached, {'open': new[d], 'target': found[d]}) for d in DIRECTIONS]
    trace = []
    for d in DIRECTIONS:
        back = OPPOSITE[d]
        incoming = [found[back]]+[v for (p, _), v in link.items() if p == back]
        trace.append(neighbour(d, incoming,
                               {'source': begin[d], **{seen[p]: link[p, d] for p in DIRECTIONS if p != d}}))

    # An ordinary simple path on a w*h board takes at most w*h-1 steps.
    for _ in range(LIMIT*LIMIT-1):
        f.ctx(grow)
        f.subst({new[k]: seen[k] for k in DIRECTIONS})
    for _ in range(LIMIT*LIMIT-1):
        f.ctx(trace)

    # Preserve a small variation in the stonework for isolated pillars.
    f.ctx([((['rock', f.g('block')],), {'rock': 'block'}, ()),
           ((), {'rock': 'block'}, (['rock'],))])
    f.subst({**{link[p, q]: f.g('path'+''.join(sorted((p, q)))) for p, q in link},
             **{g: f.g('floor') for g in seen.values()},
             'open': 'floor', 'source': f.g('start'), 'target': f.g('blocked')})
    # Some desktop shapers keep zero-length GSUB replacements. Rejoin
    # every strip of padding with its own slash instead, so no blank base
    # glyph can interrupt the positioning chain at the start of a new row.
    f.liga({(f'break{w}',)+('pad',)*(LIMIT-w): f'break{w}' for w in SIZE if w < LIMIT})


def make():
    f = Press(NAME, DESCRIPTION, KEYS, {k: v.split() for k, v in PALETTES.items()})
    parse(f)
    solve(f)
    draw(f, BOARDS, SIZE, DIRECTIONS)
    return f
