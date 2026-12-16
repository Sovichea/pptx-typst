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

## Theme paint and editable fills

PPTX import now resolves the built-in Medium Style 2 accent family and solid
colors in embedded table styles in the active slide theme. It applies both
horizontal and vertical bands, conditional row/column/corner precedence,
and explicit cell fill or transparency. The resulting Typst records retain
explicit paints rather than depending on a PowerPoint-only palette. Unknown
built-in styles, gradient/image fills, and table-style fill references are
not equivalent to native solid cells and are not claimed as supported.

PowerPoint export keeps literal solid/alpha fills and borders, including a
literal table-level or repeated column fill, and does not silently enable
first-row or banding effects. Gradient/function paint is reported rather than
coerced to black. This preserves appearance, not the original live theme
link: reapplying a different theme to the generated PPTX is a separate edit.

In a synthetic 60-cell color fixture (four editable tables with row bands,
column bands, first/last row/column emphasis and a transparent override), the
mean per-cell maximum RGB channel error against LibreOffice Impress went
from 72.15 to 0.98 levels on the 0–255 scale. The editable PowerPoint round
trip scored 0.67; all 60 cells were within one level for both routes. These are
cell-interior samples, not a full-slide color-pixel or text-placement claim.

Reference behavior: [Microsoft table-style precedence](https://learn.microsoft.com/en-us/openspecs/office_standards/ms-oi29500/90de4085-5fbf-47a7-bc37-d59509481d0a),
[LibreOffice built-in table styles](https://docs.libreoffice.org/oox/html/predefined-table-styles_8cxx_source.html)
and [Typst table paint defaults](https://typst.app/docs/reference/model/table/).
