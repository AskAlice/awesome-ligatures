# Six bracket fonts

Extract the ZIP and open **Specimen.html** to try all six fonts offline. The circular arrows cycle through examples, the overlapping squares copy the bracketed text, and **Save PNG** saves the current picture. The longest edge of the PNG is 2,400 pixels. The colours and switches are independent for each font.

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

## Parallax

    [WAVE|TIDE]

Type two words with the same number of letters, from 1 to 8, separated by a vertical bar. Use A to Z in either case. Try changing WAVE to FIRE while leaving TIDE in place.

Each pair of letters shares a five-by-five-by-seven block of space. On each horizontal slice, a cube appears wherever a filled column in the first letter crosses a filled column in the second. Look straight at either wall and the cubes line up to spell that word. The blocks can float independently.

**Left wall** and **Right wall** select stylistic sets 1 and 2. Choose one at a time. Turn the selected view off to return to the gallery. The palettes are Solstice, Cyanotype and Orchid.

## Clockwork

    [12>36>18]

Join two to six gears with `>`. Each number gives a tooth count from 12 to 48. The first wheel turns clockwise. Each neighbour reverses direction. The number marked **OUT** gives the last wheel’s speed as a multiple of the first. For this example, 12 divided by 18 gives 2/3. Changing the middle gear moves the shafts but leaves that ratio alone.

**Pitch circles** turns on stylistic set 1 to show where neighbouring pitch circles touch. Press **Play** or drag **Turn** to advance the rims. The variable axis `TURN` goes from 0 to 10 in units of teeth. At 3 the 12-tooth input has turned 90°, the 36-tooth wheel 30° in reverse and the 18-tooth output 60°. **Save PNG** captures the current position.

Motion requires variable COLRv1 support. Other renderers can display the stationary train. The palettes are Marine, Enamel and Blueprint.

## Delta

    [98789/87678/76567/65456/54345]

Give each row the same number of digits. Use 2 to 9 columns and 2 to 9 rows, separated by slashes. A 0 is sea level and 9 is the highest ground. On the map, click a point to raise it by one, wrapping from 9 to 0. Shift-click lowers it. You can also edit the digits or paste rows separated by newlines into the specimen.

One unit of rain starts at each point. It flows to the steepest lower neighbour, accounting for the greater distance on diagonals. Ties use south, east, west, north, southeast, southwest, northeast, then northwest. Flow stops on level ground or at a local minimum. A hollow that collects a stream becomes a lake. The sea border around the map is decorative.

**Heights** shows the original digits with stylistic set 1. **Runoff** uses set 2 to show how many points drain through each location, including itself. Try the East and West examples with Runoff on. A change from 1 to 2 in row 7, column 6 diverts 27 units from the eastern outlet to the western one. The palettes are Survey, Frost and Mesa.

## On the web

Keep folio.css and the WOFF2 files together. The following examples work without JavaScript.

~~~html
<link rel="stylesheet" href="folio.css">
<div style="font-size: 220px">
  <div class="ridgeline">[98642100135789]</div>
  <div class="roseglass">[Iris]</div>
  <div class="ariadne">[S#..E/.#.#./.#.#./...#.]</div>
  <div class="parallax">[WAVE|TIDE]</div>
  <div class="clockwork">[12&gt;36&gt;18]</div>
  <div class="delta">[98789/87678/76567/65456/54345]</div>
</div>
~~~

Use CSS to choose a palette and features. Palette names use the lowercase font name followed by 0, 1 or 2, in the order given above.

~~~css
.ridgeline { font-palette: --ridgeline1; font-feature-settings: "ss01"; }
.roseglass { font-palette: --roseglass2; font-feature-settings: "ss01"; }
.ariadne   { font-palette: --ariadne0; font-feature-settings: "ss01", "ss02"; }
.parallax  { font-palette: --parallax1; font-feature-settings: "ss02"; }
.clockwork { font-palette: --clockwork2; font-variation-settings: "TURN" 3; }
.delta     { font-palette: --delta0; font-feature-settings: "ss02"; }
~~~

All six drawings use OpenType standard ligatures (`liga`) and colour layers (COLR and CPAL). Ariadne, Parallax, Clockwork and Delta also use mark-to-mark positioning (`mkmk`). There is a separate one-colour drawing for readers without colour support. If an app splits the text into separate runs or disables the required shaping features, the output can remain text or lose its layout. Tested in Chromium on Windows, HarfBuzz and Windows Presentation Foundation (single colour).
