<img src="assets/icon.svg" width="64" height="64" alt="">

# awesome-ligatures

Seven fonts that compute. The behaviour is in the font files: no page script, no Wasm shaper.

| Font | Type this | It does this |
|---|---|---|
| Ninefold | 81 characters of Sudoku | solves it |
| Valence | `Caffeine` or SMILES | draws the molecule, elements coloured |
| Codon | `ATGGCC...` | writes the protein under the DNA |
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
    python src/build_demo.py
    python src/ember/build_ember.py && python tests/test_ember.py   # downloads Fira Code and Nerd Font data to vendor/

`src/ten/kit.py` is the small compiler the last five share; `src/ten/trace.py` prints the glyphs after each pass.

## Limits
- Tested in HarfBuzz 15 and Chrome on Windows. Word, Safari and Adobe apps use other shapers and are untested.
- Ninefold uses singles and locked candidates only. It never guesses, so hard puzzles stop at pencil marks, and a few contradictory boards are not flagged.
- Valence knows 185 names. 165 become SMILES the rules lay out; 20 are stored drawings. Typed SMILES can have rings of 3, 5 and 6 atoms and 3 branch levels, with rings closed on the branch level where they opened. Handedness is drawn only in stored drawings. About 2% of random molecules draw with colliding atoms. Other input stays plain text.
- Plait cancels undoing pairs but does not recognise every trivial braid. Refrain takes 8 lines.
- Refrain draws several rows from one line of text, so it needs room below it.
- Ember Code needs an app that applies standard ligatures. Icons are two cells wide, so text after a name moves left. At most five icons can touch. The drawn icons show two tones of the text colour where the app supports COLR v1 fonts, a grey second tone where it only supports v0, and plain lines elsewhere; Nerd Font symbols stay one tone.

## Data
- Compound structures: PubChem (`src/fetch_compounds.py`). Finding layouts needs RDKit (`src/spell_compounds.py`).
- Rhymes: the CMU Pronouncing Dictionary and a common-word list (`src/fetch_rhymes.py`).

`docs/PLAN.md` records how the first ideas were chosen. `shelved/` holds fonts dropped at the owner's request: Lumen, Almanac, Dimension, Siteswap, Purl and Gate. To rebuild any but Lumen, move its `.py` back to `src/ten/`.
