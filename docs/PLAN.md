# Plan: three fonts that compute

Ten agents each pitched a font; an eleventh pitch (the orchestrator's own) was entered unlabelled.
Three judges (OpenType engineer, art director, prior-art historian) scored all eleven blind.

| Rank | Font | Votes | Mean /40 | Table it abuses |
|---|---|---|---|---|
| 1 | **Ninefold**: solves the Sudoku you type | 2 | 29.7 | GSUB + GDEF mark filtering sets |
| 2 | **Lumen**: a Phong shader inside the letters | 1 | 27.3 | COLRv1 blend modes + variation store |
| 3 | **Valence**: draws molecules from SMILES | 0 (highest mean) | 30.0 | GSUB state machines + GPOS mark-to-mark |

Rule for all three: the behaviour lives in the font file. No page script, no Wasm shaper.

## Order of work
1. Ninefold: size/speed spike, compiler, locked candidates, contradictions, independent solver as oracle.
2. Lumen: built and working, then dropped at the owner's request. Files are in `shelved/lumen`.
3. Valence: tokeniser, tree passes, GPOS tree, independent turtle as oracle, visible fallback to text.
4. One demo page for Ninefold and Valence; measured results and limits stated.

## Changes the judges forced
- One class-based subtable per Sudoku constraint (HarfBuzz rejects GSUB beyond 16,384 subtables).
- Contradictions get their own rules; locked candidates are core scope; no guessing.
- Lumen assembles each normal buffer before arithmetic and clips once; judged against numpy.
- Valence falls back to plain text for anything outside its subset instead of drawing wrong chemistry.
