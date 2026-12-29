---
name: ohm
description: Draw electronic circuit diagrams (schematics) and custom chip pinouts as plain text with the Ohm font, check their wiring, and render them to HTML, SVG or PNG. Use when someone asks for a schematic, circuit diagram, wiring diagram or IC pinout, wants a circuit drawn in a web page, README or document, or shares text in Ohm notation such as [r 10k]--[led]--[gnd].
license: OFL-1.1 (assets/OFL.txt)
---

# Ohm: circuits as text

Ohm is a font. Its ligatures turn `[r 10k]--[led]--[gnd]` into a drawn circuit. Every token is exactly as wide as its text, so a drawing is a grid of characters: parts on different lines join when their columns match.

## How to work

1. Decide the connections first: which pin goes to which.
2. Type the circuit into a text file, using the rules below.
3. Run `python scripts/ohm.py check circuit.txt` (path relative to this skill's folder). It reports loose ends and unknown parts by line and column, then lists every connection. Fix the problems, then **compare the connections with step 1**: a drawing can be free of loose ends and still be wired wrongly.
4. Render it: `python scripts/ohm.py render circuit.txt circuit.html`. If you can view images, render a `.png` and look at it.

Do not judge alignment by eye. Count columns, or let `check` do it. It names the column a lead ends in.

The checker knows wiring, not electronics. It will not notice a missing resistor or a reversed supply.

## Parts

`[name value]` lies along the line. `{name value}` stands, wired up and down. The value is optional: one space, then up to 10 characters without spaces.

- After the name, `<` mirrors left to right and `^` turns upside down: `[npn< Q2]`, `{d^ 1N4007}`, `[op^ U1]`.
- Common names: `r c cp l pot d zener schottky led photo npn pnp nmos pmos njf igbt op schmitt sw push spdt fuse bat vdc vac idc xtal lamp motor spk xfmr bridge reg opto`, gates `and or not nand nor xor`, and the ends `gnd vcc vee agnd ant`.
- All 105 parts with their pins: `python scripts/ohm.py parts`, or `parts mosfet` to search.
- Use `u` for micro. Leave out the ohm sign: write `4.7k`, `100`. Greek letters break the part in browsers.

Where leads are:

| Part | Leads |
|---|---|
| Two ends: `[r]` `[c]` `[d]` `[led]` | Left and right. Standing: the column of the `{`, up and down. Diodes point right (lying) or down (standing); batteries and `cp` have + on the left or on top. |
| Transistors | Base or gate on the left. The other two go up and down from the **lead column**. `npn`/`nmos`: collector/drain up. `pnp`/`pmos`: emitter/source up. |
| Pot, SCR, triac, regulator | Left and right, and a third lead down from the lead column. |
| Op-amps, gates | Output on their own line. Inputs on the **line above and the line below**, at the column of the `[`: those wires stop right before that column. `op` has − on top; `op^` has + on top. |
| `xfmr`, `opto`, `spdt`, `fda` | Like op-amps, also on the right: those wires start right after the `]`. |
| `bridge`, `oprail` | Left and right, and two leads from the lead column that run up and down **past** the neighbouring lines. Leave the lines directly above and below empty in that column and connect two lines away. |
| `[gnd]` `[vcc 5V]` | Joins the wire on either side. `{gnd}` hangs under its column; `{vcc 5V}` sits above it. |

**Lead column**: count `(letters in the name + 2) // 2` columns right of the `[`. That is column 2 for `[npn Q1]` (the `p`), 3 for `[nmos M1]` (the `o`), 2 for `[op U1]` (the `p`). `<`, `^` and the value do not move it.

A transistor with a wire only on its right turns round by itself.

## Wires

| Type | Draws |
|---|---|
| `--` | wire |
| `\|` | wire up and down |
| `.` | corner going down, or a joined tee down when there is wire on both sides |
| `'` | corner going up, or a joined tee up |
| `+` | up and down, joined to the wire at its left or right |
| `*` | a joint dot on a line |
| `-\|-` | wires that cross without joining |
| `o` | terminal: `IN o--`, `--o OUT` |

- `.`, `'` and `+` need a wire or part directly beside them.
- Put a space between a terminal and its label, and a `-` between a terminal and a part: `o OUT`, `IN o-[r]`.
- The same label, or the same supply with the same value, in two places is one net. Use that instead of long wires.
- `+` always reaches both up and down. Where nothing comes from above use `.`; where nothing goes below use `'`.

## Chips with your own pins

```
   .====NE555====.
--1!GND       VCC!8--
--2!TRIG      DIS!7--
--3!OUT       THR!6--
--4!~RST     CTRL!5--
   '============='
```

Let the script type it: `python scripts/ohm.py chip "NE555" "GND,TRIG,OUT,~RST" "VCC,DIS,THR,CTRL"`. Lists run top to bottom, `VCC 8` sets a number, `-` is a pin without a name, an empty item leaves a gap. It makes left and right pins only.

- `!` walls stand under the corners. Names touch their wall, without spaces; up to 26 characters. Numbers go outside, at most 3 digits, or a ball such as `A1` with a `-` behind it.
- `~` before a name draws a bar over it. `o` outside a wall is a bubble. `>` just inside the left wall (`<` at the right) is a clock mark.
- `+` in an edge is a pin leaving up or down, its number to the left. The word under it (or above it, for a bottom edge) names it:

```
       {vcc 5V}
   .==8+===AMP====.
   !  VCC         !
--3!IN+        OUT!1--o OUT
--2!IN-           !
   !  GND         !
   '==4+=========='
       {gnd}
```

- To connect chips, arrange the pins by function rather than by number. It saves crossings.

## Examples that check clean

Non-inverting amplifier, gain 10:

```
IN o----
        [op^ U1]--.--o OUT
    .---          |
    +---[r 90k]---'
    {r 10k}
    {gnd}
```

Common-emitter amplifier. The collector and emitter are in the lead column of `[npn Q1]`:

```
                 {vcc 12V}
            .----'----.
            {r 47k}   {r 4.7k}
            |         +--[cp 10u]--o OUT
IN o--[c 1u]+-------[npn Q1]
            |         |
            {r 10k}   {r 1k}
            {gnd}     {gnd}
```

Motor switch with a flyback diode, which points up:

```
                        {vcc 12V}
                        +-----------.
                        {motor M1}  {d^ 1N4007}
                        +-----------'
PWM o--[r 100]--.----[nmos IRLZ44N]
                {r 10k} |
                {gnd}   {gnd}
```

## Handing it over

The text only looks like a circuit in the Ohm font. In a chat, terminal or README it stays text, so give people a rendered file.

- `render x.html`: one file with the font inside, works offline.
- `render x.svg`: outlines on a white background, needs no font; good for READMEs. Needs `pip install uharfbuzz fonttools`. `--clear` drops the background and takes the text colour, for SVG placed inside a page.
- `render x.png`: needs Chrome, Chromium or Edge. `--dark` and `--size 32` work for all three.
- In an existing page: copy `assets/Ohm.woff2`, declare it with `@font-face`, and put the text in a `<pre>` with `font-family: Ohm; line-height: normal; letter-spacing: 0`. Any other line height breaks the vertical wires. Escape `<` and `&`.
- In a document: install `assets/Ohm.ttf` and use an app that applies standard ligatures. Only Chrome on Windows and HarfBuzz have been tested.

Always include the source text as well, so the drawing can be edited.
