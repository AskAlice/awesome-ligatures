<img src="assets/icon.svg" width="64" height="64" alt="">

# awesome-ligatures

Fifteen fonts that draw and compute. The behaviour lives in the font files. An OpenType text engine does the work.

**[Try all 15 families](https://askalice.github.io/awesome-ligatures/)** · **[Download the six bracket fonts](dist/Bracket-Fonts.zip)** · [Typing guide](src/folio/README.md)

Every family has desktop (TTF) and web (WOFF2) downloads below its description. The ZIP includes both formats, CSS and an offline specimen.

![Parallax casts WAVE and TIDE on perpendicular walls. Clockwork turns its final gear at two thirds of the input speed. Delta draws streams that converge in a lake.](assets/parallax-clockwork-delta.png)

![Ridgeline draws a mountain lake, Roseglass spells Alice around a window, and Ariadne solves a maze. The source text is shown under each drawing.](assets/bracket-fonts.png)

| Font | Type this | It does this |
|---|---|---|
| [Ridgeline](dist/Ridgeline.ttf) | `[468964201357642]` | turns heights into an alpine lake and places the sun above the lowest pair |
| [Roseglass](dist/Roseglass.ttf) | `[Alice]` | spells the name clockwise around a stained-glass window |
| [Ariadne](dist/Ariadne.ttf) | `[S#..E/.#.#./.#.#./...#.]` | finds a shortest path and draws the maze as an isometric island or a flat map |
| [Parallax](dist/Parallax.ttf) | `[WAVE\|TIDE]` | builds a sculpture whose two shadows spell different words |
| [Clockwork](dist/Clockwork.ttf) | `[12>36>18]` | meshes the gears, shows the output speed and turns the wheels on a variable axis |
| [Delta](dist/Delta.ttf) | `[98789/87678/76567/65456/54345]` | turns elevations into a contour map and routes rain downhill |
| Ember Code | `:bell:+red:+3:` | adds colour and a badge to a named icon |
| Ninefold | 81 characters of Sudoku | solves it |
| Valence | `Caffeine` or SMILES | draws the molecule, elements coloured |
| Codon | `ATGGCC...` | writes the protein under the DNA |
| Ohm | `[r 10k]--[led]--[gnd]` | draws the circuit diagram, over several lines if you like |
| Plait | `abAcBabC` | weaves a braid; crossings that undo each other pull straight |
| Refrain | lines split by `/` | colours the rhymes |
| Fifths | `G4 A4 / C4 D4` | sets the music, marks parallel fifths and octaves |
| Dragon | `F=F+F--F+F 60 4` | grows the fractal |

For the local demo, open `index.html` in the repository. Keep the `dist` folder next to it for downloads.

**Ember Code** is an icon font for code: Fira Code, the Nerd Font symbols and 155 duotone icons drawn here, all typed by name. `:rocket:` `:python:` `:nf-md-home:` become icons; `:bell:+3:` adds a badge and `:bell:+red:` colours the fill (red, orange, yellow, green, teal, blue, purple, pink; drawn icons only). On the web, `dist/ember.css` has classes for the same colours, `duo-red` for the fill and `duo-line-red` for the line, and shows how to add your own. Search them all in `index.html`. Fonts: `dist/EmberCode-*.ttf`. Credits and licences: `dist/EMBER-CREDITS.md`. Installable files are in `dist/`.

    pip install fonttools brotli uharfbuzz skia-pathops
    python src/build_folio.py && python tests/test_folio.py
    python src/build_ninefold.py && python tests/test_ninefold.py 400
    python src/build_valence.py  && python tests/test_valence.py 3000
    python tests/test_ten.py codon plait refrain fifths dragon   # builds, then checks
    python src/ohm/build_ohm.py && python tests/test_ohm.py
    python src/ohm/package.py && python tests/test_ohm_skill.py   # the skill and the release files, in dist/_release
    python src/ember/build_ember.py && python tests/test_ember.py   # downloads Fira Code and Nerd Font data to vendor/
    python src/build_demo.py

## Drawing with the bracket fonts

Open `index.html` to edit the artwork. The specimen copies the bracketed text and can save a 2,400-pixel PNG in any of the three palettes per font.

- **Ridgeline** pairs neighbouring digits to build a continuous skyline. A running minimum in the font tracks the first interval with the lowest sum. It places the sun, the reflection and the canoe together. Use 2–48 digits. Stylistic set 1 shows the samples.
- **Roseglass** assigns each letter its own combination of glass colour and ornament. The word length controls the angles and repetitions. Use 1–12 letters from A to Z. Stylistic set 1 replaces the ornaments with letters.
- **Ariadne** uses one start `S`, one exit `E`, `.` for open ground, `#` for a wall and `/` between rows. It accepts rectangles up to 9 by 9. It grows a search one step at a time and follows the parent pointers back from the exit. A cross marks an unreachable exit. Stylistic set 1 selects the overhead view. Set 2 hides the solution.
- **[Parallax](https://askalice.github.io/awesome-ligatures/#parallax)** pairs letters in two words of equal length, up to eight letters each. Each pair shares a sculpture assembled from cubes. Stylistic sets 1 and 2 show its projections on the left and right walls.
- **[Clockwork](https://askalice.github.io/awesome-ligatures/#clockwork)** accepts 2–6 gears with 12–48 teeth each. It aligns odd and even gears, alternates their rotation and prints the reduced speed ratio. The variable `TURN` axis advances every rim by the same number of teeth. Stylistic set 1 draws pitch circles.
- **[Delta](https://askalice.github.io/awesome-ligatures/#delta)** accepts a rectangular grid of heights from 0 to 9 with 2–9 rows and columns. A drop from each point follows the steepest downhill slope. Rivers widen as they collect tributaries. Stylistic set 1 shows heights and set 2 shows the exact number of contributing cells.

Keep the brackets and their contents in one text run with standard ligatures enabled. Ariadne, Parallax, Clockwork and Delta also use mark-to-mark positioning. In apps without COLR colour support the fonts have separate single-ink outlines. Clockwork turns in renderers with variable COLRv1 support. Its static version retains the gears, direction arrows and ratio.

`python src/build_folio.py` builds all six fonts, the web stylesheet and the ZIP. Rebuild the catalogue with `python src/build_demo.py`. The optional browser checks in `python tests/test_folio_browser.py` use Playwright with Chromium and Pillow. On Windows, run `./tests/test_folio_windows.ps1` in PowerShell to check desktop shaping without installing the fonts.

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
- Tested in HarfBuzz 15 and Chromium on Windows. The six bracket fonts were also checked in Windows Presentation Foundation in a single colour. Word, Safari and Adobe apps are untested.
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
