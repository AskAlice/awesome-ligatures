<img src="assets/icon.svg" width="64" height="64" alt="">

# awesome-ligatures

Eight fonts that compute. The behaviour is in the font files: no page script, no Wasm shaper.

| Font | Type this | It does this |
|---|---|---|
| Ninefold | 81 characters of Sudoku | solves it |
| Valence | `Caffeine` or SMILES | draws the molecule, elements coloured |
| Codon | `ATGGCC...` | writes the protein under the DNA |
| Ohm | `[r 10k]--[led]--[gnd]` | draws the circuit diagram, over several lines if you like |
| Plait | `abAcBabC` | weaves a braid; crossings that undo each other pull straight |
| Refrain | lines split by `/` | colours the rhymes |
| Fifths | `G4 A4 / C4 D4` | sets the music, marks parallel fifths and octaves |
| Dragon | `F=F+F--F+F 60 4` | grows the fractal |

**[See the animated demo](https://askalice.github.io/awesome-ligatures/)**, or open `index.html`.

**Ember Code** is an icon font for code: Fira Code, the Nerd Font symbols and 155 duotone icons drawn here, all typed by name. `:rocket:` `:python:` `:nf-md-home:` become icons; `:bell:+3:` adds a badge and `:bell:+red:` colours the fill (red, orange, yellow, green, teal, blue, purple, pink; drawn icons only). On the web, `dist/ember.css` has classes for the same colours, `duo-red` for the fill and `duo-line-red` for the line, and shows how to add your own. Search them all in `index.html`. Fonts: `dist/EmberCode-*.ttf`. Credits and licences: `dist/EMBER-CREDITS.md`. Installable files are in `dist/`.

    pip install fonttools brotli uharfbuzz skia-pathops
    python src/build_ninefold.py && python tests/test_ninefold.py 400
    python src/build_valence.py  && python tests/test_valence.py 3000
    python tests/test_ten.py codon plait refrain fifths dragon   # builds, then checks
    python src/ohm/build_ohm.py && python tests/test_ohm.py
    python src/ohm/package.py && python tests/test_ohm_skill.py   # the skill and the release files, in dist/_release
    python src/build_demo.py
    python src/ember/build_ember.py && python tests/test_ember.py   # downloads Fira Code and Nerd Font data to vendor/

## Drawing circuits with Ohm

**[Download Ohm](https://github.com/AskAlice/awesome-ligatures/releases/latest)**: `ohm-1.1.0.zip` has the font to install, a style sheet for the web and a guide. As an npm package:

    npm install https://github.com/AskAlice/awesome-ligatures/releases/download/ohm-v1.1.0/ohm-font-1.1.0.tgz

**As a skill for an LLM.** It teaches the notation, checks a drawing for loose ends, lists what is connected to what, and renders to HTML, SVG or PNG. In Claude Code:

    /plugin marketplace add AskAlice/awesome-ligatures
    /plugin install ohm@awesome-ligatures

Elsewhere, upload `ohm-skill-1.1.0.zip` from the same release, or copy the folder `plugins/ohm/skills/ohm`. The checker also runs by itself: `python plugins/ohm/skills/ohm/scripts/ohm.py check circuit.txt`.

How to type:

    IN o----                                 .====NE555====.
            [op^ U1]--.--o OUT            --1!GND       VCC!8--
        .---          |                   --2!TRIG      DIS!7--
        +---[r 90k]---'                   --3!OUT       THR!6--
        {r 10k}                           --4!~RST     CTRL!5--
        {gnd}                                '============='

- `[r 10k]` lies on the wire, `{r 10k}` stands. Add `<` to mirror a part and `^` to turn it upside down: `[npn< Q2]`, `{d^}`. A transistor with a wire only on its right turns round by itself.
- Transistor leads, gate and wiper leads and supply pins leave under the middle of the `[name]`; the value, `<` and `^` don't move them.
- Op-amps, gates, transformers and optocouplers use the lines above and below. Stop those wires right before the column of the `[`.
- A chip is a box: `=` edges between two `.` or two `'`, and `!` walls. Names go inside against their wall, without spaces; numbers go outside. `~` draws a bar over a name, `o` at a wall is a bubble, `>` or `<` just inside a wall a clock mark. A `+` in an edge is a pin leaving up or down.
- 105 parts in 184 names: all of them, and a form that writes the box for you, are on the demo page.

`src/ten/kit.py` is the small compiler the last five share; `src/ten/trace.py` prints the glyphs after each pass.

## Limits
- Tested in HarfBuzz 15 and Chrome on Windows. Word, Safari and Adobe apps use other shapers and are untested.
- Ninefold uses singles and locked candidates only. It never guesses, so hard puzzles stop at pencil marks, and a few contradictory boards are not flagged.
- Valence knows 185 names. 165 become SMILES the rules lay out; 20 are stored drawings. Typed SMILES can have rings of 3, 5 and 6 atoms and 3 branch levels, with rings closed on the branch level where they opened. Handedness is drawn only in stored drawings. About 2% of random molecules draw with colliding atoms. Other input stays plain text.
- Plait cancels undoing pairs but does not recognise every trivial braid. Refrain takes 8 lines.
- Refrain draws several rows from one line of text, so it needs room below it.
- Ember Code needs an app that applies standard ligatures. Icons are two cells wide, so text after a name moves left. At most five icons can touch. The drawn icons show two tones of the text colour where the app supports COLR v1 fonts, a grey second tone where it only supports v0, and plain lines elsewhere; Nerd Font symbols stay one tone.
- Ohm lines up between rows only at the font's normal line height. A font can't see other lines, so corners are typed (`.` goes down, `'` goes up). Values take up to 10 characters without spaces, pin names up to 26. In a value, type `u` for micro and leave out Ω: Chrome treats Greek letters as separate text, which breaks the part. `u` after a digit becomes µ in passives and sources only, not in part numbers. Two `!` on a line, each at the edge of a word, can turn ordinary text into a box. It draws circuits but does not check them. Its letters are Fira Code's, under the licence in `dist/OHM-LICENSE.txt`.

## Data
- Compound structures: PubChem (`src/fetch_compounds.py`). Finding layouts needs RDKit (`src/spell_compounds.py`).
- Rhymes: the CMU Pronouncing Dictionary and a common-word list (`src/fetch_rhymes.py`).

`docs/PLAN.md` records how the first ideas were chosen. `shelved/` holds fonts dropped at the owner's request: Lumen, Almanac, Dimension, Siteswap, Purl and Gate. To rebuild any but Lumen, move its `.py` back to `src/ten/`.
