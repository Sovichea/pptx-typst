# Editable table fidelity

PowerPoint cells now retain four separate insets and independently resolved
horizontal and vertical anchors. The Typst project uses explicit point-valued
edges and keeps manual line breaks distinct from paragraph breaks. Export to
PowerPoint reads keyed and inherited absolute insets and emits native cells and
paragraphs, including mixed plain and styled text. For the importer’s standard
two-font list, the final Libertinus Serif fallback is for rendering; it no
longer replaces the requested Latin family in the exported table.

## Measurements

The synthetic KPI slide has nine cells spanning left, center, and right
alignment and top, middle, and bottom anchoring, with 26/2/18/4 pt insets.
Import was forced to reconstruct native PPTX with `--reconstruct`. The input
and re-export were rendered in the same LibreOffice Impress environment;
the intermediate PDF used Typst 0.15.2. The values below are mean absolute
displacements of the first visible word bounding box, in points, for nine
matched labels. They describe these controls, not arbitrary presentations.

| Route | Horizontal before → after | Vertical before → after |
| --- | ---: | ---: |
| PPTX → Typst PDF, against the LibreOffice input render | 11.947 → 0.053 | 33.850 → 3.910 |
| PPTX → editable Typst → editable PPTX, both PDFs from LibreOffice | 11.669 → 0.000 | 32.413 → 0.000 |

An independently authored four-cell Typst slide also exercised reordered,
scalar, inherited and partial inset settings. Exported DrawingML maximum
error across its 16 insets fell from 8 pt to 0 pt. All eight alignment axes
and four cell texts (including breaks) matched, compared with three axes and
no fully matching cell texts before. This is a structural result.

The existing ten-slide River Commons demo is a no-table regression control.
Forced reconstruction and authored export both rendered; the four output
variants had 10/10 raster-identical slides before versus after the change.
The test suite also exercises the nine-way anchor/inset matrix through both
converters, including editable content, a 20.5 pt run and native breaks.

## Limits and next test

This was not tested with desktop PowerPoint. Merged cells, mixed horizontal
alignment within a single cell, and variable or computed insets remain outside
this pass. For the next pass, measure cell content origins and native baseline
pitch for single- and multi-line cells, including mixed Khmer/Latin and
explicit paragraph before/after spacing. Stop when a small controlled corpus
meets a 0.5 pt baseline/gap tolerance, or identify which measured difference
requires an Office-rendered reference. Do not tune to soft wrapping or erase
editable structure to force visual agreement.
