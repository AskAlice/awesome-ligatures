"""Writes index.html with every built font embedded, so the page is one portable file."""
import base64, collections, html, json, os, sys
sys.path.insert(0, 'src')
from build_valence import COLOUR
sys.path.insert(0, 'src/ember')
from build_ember import COLOURS
sys.path.insert(0, 'src/ohm')
from circuits import CIRCUITS, DEMO
from build_folio import FONTS
from specimen import font_downloads, fragment
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
rep = lambda n: json.load(open(f'dist/{n}.json', encoding='utf-8'))
n9, va = rep('ninefold-report'), rep('valence-report')
names = json.load(open('src/valence-names.json'))
easy, hard = '53..7....6..195....98....6.8...6...34..8.3..17...2...6.6....28....419..5....8..79', '8.........4.....59..5.7...3..9......61..42......38.6.....9..86.73.6...2...4.1....'
# ---- Ember Code and its icon list
L = json.load(open('dist/ember-names.json')); C = collections.Counter(x[0] for x in L)
T = dict(ember='Ember', fa='Font Awesome', dev='Devicons', oct='Octicons', cod='Codicons', md='Material Design', linux='Linux logos', seti='Seti', weather='Weather')
rest = {'fae', 'pom', 'iec', 'custom', 'ple', 'pl', 'extra', 'indent', 'indentation'}; assert set(C) <= set(T) | rest, set(C) - set(T) - rest
rows = [[x[0] if x[0] in T else 'other', x[1], ' '.join(dict.fromkeys(x[2:]))] for x in L]
sets = [['ember', f"Ember {C['ember']}"], ['', 'All']] + [[k, f'{v} {C[k]:,}'] for k, v in T.items() if k != 'ember'] + [['other', f'Other {sum(C[k] for k in rest):,}']]
SAMPLE = "// :rocket: deploy   :bug: fix   :sparkles: feature   :lock: security\n:folder-open: src\n  :python: app.py       :success: passed\n  :rust: main.rs        :warning: 2 warnings\n:branch: main  :commit: d314389  :pull-request:+3:\n\n:bell:+3:  :mail:+9:  :user:+check:  :folder:+plus:  :file:+x:  :wifi:+dot:\n:heart:+red:  :leaf:+green:  :drop:+blue:  :star:+yellow:  :bell:+purple:+3:\n\nif (a !== b && c >= 0) => x |> f   // Fira Code's ligatures still work"
E = [':rocket: deploy  :bug: fix  :lock: security', ':bell:+3:  :mail:+9:  :user:+check:  :folder:+plus:', ':heart:+red: :leaf:+green: :drop:+blue: :star:+yellow: :bell:+purple:+3:', ':python: :rust: :github: :docker: :apple:', 'if (a !== b) => :check: else :close:', ':star::star::star::star::star:']
file = lambda d: 'EmberCode-Regular' if d['fam'] == 'Ember' else d['fam']
D = [dict(fam='Ember', title='Ember Code', max=100, demo=E, labels=dict(zip(E, ['Commit notes', 'Badges', 'Colours', 'Logos', 'With code', 'Rating'])),
          what=f'Fira Code with {len(L):,} icons you type by name. Put a name between colons and the font draws it.',
          note='Badges go straight after an icon: +1: to +9:, +check:, +plus:, +minus:, +x: and +dot:. Colour a drawn icon’s fill the same way, as in :heart:+red:. A name right after a letter, digit or colon stays as text, so a:home: is safe. Up to five icons can touch. The Ember set was drawn for this font in two tones of whatever colour the text is; the rest come from Nerd Fonts under their own licences, and logos belong to their owners.'),
     dict(fam='Ohm', max=44, demo=DEMO, labels=dict(zip(DEMO, ['LED circuit', 'Low-pass filter', 'Crystal radio', 'Mains motor'])), circuits=CIRCUITS, parts=rep('Ohm'),
          what='Draws circuit diagrams from text. Put a part in square brackets, with its value after a space, and join parts with dashes.',
          note='Curly brackets stand a part upright: {r 10k}. Add < to mirror it and ^ to turn it upside down: [npn<], {d^}. Between lines, | is wire, . and \' are corners, + joins and o is a terminal. Transistor leads come out under the middle of the name; op-amps take their inputs from the lines above and below. Every part keeps its typed width, so columns stay lined up.'),
     dict(fam='Ninefold', tall=1, max=420, demo=[easy, hard, '55' + easy[2:]], labels={easy: 'Easy', hard: 'Hard', '55' + easy[2:]: 'Contradiction'}, ask='81 characters, with a dot for each blank',
          what='Solves Sudoku. As each clue arrives, the font works out what it can.',
          note=f"It never guesses: hard puzzles stop at pencil marks and contradictions turn red. {n9['puzzles']} generated puzzles, {n9['wrong_digits']} wrong digits, {n9['solved']} solved; a separate solver using the same techniques finished {n9['reference_solved']}."),
     dict(fam='Valence', tall=1, max=72, demo=['Caffeine', 'Aspirin', 'Testosterone', 'Cyclosporine', 'CC(=O)Nc1ccc(O)cc1'], names=list(names), ask='A compound’s name, or its SMILES',
          what='Draws molecules. Watch the notation grow into the structure, one character at a time.',
          note=f"It knows {len(names)} names. {sum('smiles' in v for v in names.values())} become SMILES that the font lays out by rule; the other {sum('atoms' in v for v in names.values())} (cages, crowded rings, mirror images) are stored drawings and are wiped in. "
               f"{va['random']:,} random molecules: {va['wrong']} wrong, {va['overlapping_layout']} with atoms colliding. SMILES it can’t lay out stays as text.")]
TEN = dict(
 Codon=('Reads DNA. From the first ATG, each three letters become an amino acid until a stop.', 'Colours group the amino acids: water-avoiding, polar, positive and negative.'),
 Plait=('Weaves four strands. a, b and c cross neighbours one way, capitals the other. Crossings that undo each other pull straight.', 'It finds undoing pairs, including ones far apart. It doesn’t find every tangle that is secretly loose.'),
 Refrain=('Finds the rhymes in a poem and colours each rhyme alike.', 'Rhymes come from pronunciation, not spelling, for the common words it knows. Lines are split by a slash.'),
 Fifths=('Sets two melodies on a staff and marks parallel fifths and octaves in red.', 'Up to twelve notes a voice, C3 to B5. The voices are split by a slash.'),
 Dragon=('Grows fractals. Type a rule, a turning angle and a depth.', 'F and G draw a line; + and - turn. Angles: 30, 36, 45, 60, 72, 90, 120. Depth 1 to 8.'))
for n, (what, note) in TEN.items():
    if os.path.exists(f'dist/{n}.json') and os.path.exists(f'dist/{n}.woff2'):
        r = rep(n); D.append(dict(fam=n, demo=r['demo'], tall=n == 'Dragon', max=dict(Refrain=60, Dragon=300).get(n, 90), labels={s: s.split(',')[0].split(' /')[0] for s in r['demo']} if n == 'Refrain' else {}, what=what, note=f"{note} Checked: {r['checked']}."))
FULL = dict(N='Nitrogen', O='Oxygen', S='Sulfur', P='Phosphorus', F='Fluorine', Cl='Chlorine', Br='Bromine', I='Iodine', B='Boron')
js = lambda x: json.dumps(x, ensure_ascii=False).replace('</', '<\\/')
page = open('src/demo.html', encoding='utf-8').read()
css, samples = fragment(FONTS, 'index')
# Keep navigation, descriptions and downloads usable before the demo fonts load.
families = [(f.NAME.lower(), f.NAME) for f in FONTS]
sections = []
for d in D:
    family = d['fam']
    key, title = family.lower(), d.pop('title', family)
    families.append((key, title))
    heading = 'Valence' if family == 'Ninefold' else family
    sections.append(f'<section id="{key}" aria-labelledby="title-{key}"><div>'
                    f'<h2 id="title-{key}" style="font-family:{heading}">{html.escape(title)}</h2>'
                    f'<p>{html.escape(d.pop("what"))}</p>{font_downloads(title)}</div></section>')
nav = ''.join(f'<a href="#{key}">{html.escape(title)}</a>' for key, title in families)
page = page.replace('@@FOLIO_STYLES@@', css).replace('@@NAV@@', nav).replace('@@COUNT@@', str(len(families)))
page = page.replace('@@FOLIO@@', samples).replace('@@SECTIONS@@', '\n'.join(sections))
for k, x in {'@@FACES@@': '\n'.join(f"@font-face{{font-family:{d['fam']};src:url(data:font/woff2;base64,{b64('dist/' + file(d) + '.woff2')})}}" for d in D), '@@DATA@@': js(D), '@@CSS@@': open('dist/ember.css').read().split('/* classes */')[1].strip(), '@@HUES@@': js(COLOURS), '@@ICONS@@': js(rows), '@@SETS@@': js(sets), '@@SAMPLE@@': js(SAMPLE),
             '@@NAMES@@': js({n.lower(): v.get('smiles', '') for n, v in names.items()}), '@@KEY@@': js([[f'{e} {FULL[e]}', *c] for e, c in COLOUR.items()])}.items(): page = page.replace(k, x)
assert '@@' not in page
open('index.html', 'w', encoding='utf-8').write(page)
print(len(families), 'fonts,', len(page) // 1024, 'KB')
