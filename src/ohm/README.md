# Ohm

A font that draws circuit diagrams. Type `[vcc 5V]--[r 330]--[led]--[gnd]`, set it in Ohm, and it becomes a schematic. The drawing is done by the font's own ligatures, so the text stays editable and searchable.

[Try it in the browser](https://askalice.github.io/awesome-ligatures/#ohm)

## Install

**Desktop:** open `Ohm.ttf` and choose Install. Use an app that applies standard ligatures, and keep the line spacing at the font's own (100%, or "normal").

**Web:** copy `ohm.css`, `Ohm.woff2` and `Ohm.ttf` into your site.

    <link rel="stylesheet" href="ohm.css">
    <pre class="ohm">[vcc 5V]--[sw S1]--[r 330]--[led]--[gnd]</pre>

In HTML, write `&lt;` for `<`. Add the class `ohm-iec` for box-shaped resistors.

**npm:** install the file from the release page. Bundlers can then `import 'ohm-font/ohm.css'`.

    npm install https://github.com/AskAlice/awesome-ligatures/releases/download/ohm-v1.1.0/ohm-font-1.1.0.tgz

## Type a circuit

    IN o----
            [op^ U1]--.--o OUT
        .---          |
        +---[r 90k]---'
        {r 10k}
        {gnd}

- `[r 10k]` lies on the wire, `{r 10k}` stands. `<` after the name mirrors a part, `^` turns it upside down.
- `--` and `|` are wires, `.` a corner going down, `'` a corner going up, `+` and `*` joints, `o` a terminal, `-|-` wires that cross without joining.
- Transistor leads leave under the middle of the name. Op-amps and gates take their inputs from the lines above and below; stop those wires right before the column of the `[`.
- Every token keeps its typed width, so things join when their columns match.
- Use `u` for micro and leave out the ohm sign. Browsers break a part at Greek letters.

A chip with your own pins:

       .====NE555====.
    --1!GND       VCC!8--
    --2!TRIG      DIS!7--
    --3!OUT       THR!6--
    --4!~RST     CTRL!5--
       '============='

The demo page lists all 105 parts and has a form that types the box for you. A skill for Claude and other agents, with a wiring checker, is in the same release.

## Limits

Tested in HarfBuzz and in Chrome on Windows. Safari, Word and Adobe apps are untested. The font draws circuits; it does not check them.

## Licence

SIL Open Font License 1.1, in `LICENSE.txt`. The letters come from Fira Code by The Fira Code Project Authors.
