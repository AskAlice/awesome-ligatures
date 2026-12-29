# Three bracket fonts

Open **Specimen.html** to try all three fonts offline. The two arrows cycle through examples, the overlapping squares copy the bracketed text, and **PNG** saves the current picture. The longest edge of the PNG is 2,400 pixels. The colours and switches are independent for each font.

To install a font, open its TTF file and choose Install. In your app, select the whole example including the square brackets, apply the corresponding font, and enable standard ligatures. Start at 144 pt or larger. Keep the entire example on one line with one font, style and colour. Use normal character spacing. Copying the picture as text preserves the original input.

## Ridgeline

    [468964201357642]

Each digit is a point along the skyline. Type 2 to 48 digits. The lowest point is 0 and the highest is 9. The sun and its reflection sit between the adjacent digits with the smallest sum. The leftmost pair wins a tie. Each extra digit adds 0.264 em to the print.

In the specimen, drag across the ridge to change the numbers. **Heights** turns on stylistic set 1 to mark each sample. The palettes are Apricot, Blue hour and Evergreen.

## Roseglass

    [Alice]

Use 1 to 12 letters, A to Z, in either case. The first letter sits in the centre. Each letter chooses a distinct combination of colour and ornament. Starting at twelve o’clock, the word repeats clockwise around the window. Short words repeat extra times to fill at least eight panes.

**Letters** turns on stylistic set 1, replacing the ornament in each pane with its corresponding letter. The palettes are Cathedral, Pomegranate and Lagoon.

## Ariadne

    [S#..E/.#.#./.#.#./...#.]

Write the rows of a rectangle separated by a slash. Use up to 9 rows and 9 columns. Each row has the same number of cells. Type exactly one S for the start and one E for the exit. A dot is open ground and a # is a wall. Lowercase s and e also work.

The example above encodes these four rows.

    S#..E
    .#.#.
    .#.#.
    ...#.

Ariadne finds a shortest path using only horizontal and vertical steps. The bright ring is the start. The jewel is the exit. A cross marks a blocked exit. To resolve ties, the font traces back from E, preferring the square above, then left, right and below. In the isometric view, the first row slopes down towards the right.

Click a tile to toggle a wall. To move the ends, edit the text. **Overhead** turns on stylistic set 1 for a flat map. **Hide route** turns on stylistic set 2 to conceal the path and blocked indicator. The palettes are Jade, Porcelain and Amethyst.

## On the web

Keep folio.css and the three WOFF2 files together. The following examples work without JavaScript.

~~~html
<link rel="stylesheet" href="folio.css">
<div style="font-size: 220px">
  <div class="ridgeline">[98642100135789]</div>
  <div class="roseglass">[Iris]</div>
  <div class="ariadne">[S#..E/.#.#./.#.#./...#.]</div>
</div>
~~~

Use CSS to choose a palette and features. Palette names use the lowercase font name followed by 0, 1 or 2, in the order given above.

~~~css
.ridgeline { font-palette: --ridgeline1; font-feature-settings: "ss01"; }
.roseglass { font-palette: --roseglass2; font-feature-settings: "ss01"; }
.ariadne   { font-palette: --ariadne0; font-feature-settings: "ss01", "ss02"; }
~~~

The drawings use OpenType standard ligatures (liga) and colour layers (COLR v0 and CPAL). Ariadne also needs mark-to-mark positioning (mkmk). There is a separate one-colour drawing for readers without colour support. If an app splits the text into separate runs or disables the required shaping features, the output can remain text or lose its layout. The supplied specimen uses a browser’s text engine. Tested in Chromium on Windows, HarfBuzz and Windows Presentation Foundation (single colour).
