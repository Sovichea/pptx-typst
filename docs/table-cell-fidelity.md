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

## Initial geometry-pass limits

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
explicit paints rather than depending on a PowerPoint-only palette. Solid fill and line references resolve through the active theme matrix,
including placeholder colors, alpha and inner/outer edges. Unknown built-in
styles and complex gradient/image paints remain outside this scope.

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

## Paragraph edges, point sizes and Khmer typefaces

Imported cells use an explicit paragraph record for editable native text.
Before/after spacing and line pitch keep their DrawingML units (points or a
percentage), and separate paragraphs can use left, centered, right, and
justified alignment inside the same cell. Fixed and percentage line spacing
are not interchangeable. The Typst renderer uses a line-box approximation;
its per-run point edges account for smaller type on hard lines. The reopened
PPTX retains native paragraph settings, not the Typst approximation.
If hand-editing an imported mixed-size line, recheck any explicit run edges
when changing its size or the paragraph's pitch.

For Khmer runs with a distinct explicit complex-script font, the intermediate
uses a Khmer-only fallback descriptor and preserves the separate Latin family
and language on re-export. Typefaces still need to be available to the
renderer. This does not claim coverage of every complex-script or East Asian
font declaration.

In LibreOffice Impress 26.8 and Typst 0.15.2, six controlled cases covering
189 matched baselines (Latin, Khmer, and mixed text, all three vertical anchors,
point/percentage/default spacing, hard/soft breaks, and 10–24 pt runs) had a
maximum Typst vertical error of **0.067 pt** and a maximum editable PPTX
round-trip error of **0.000 pt** at the reported precision. One mixed-size
absolute-pitch case improved from 17.900 to 0.051 pt worst case. These results
measure known baselines, not glyph-by-glyph equality or line-wrap equivalence.

For a new presentation, `pptx-typst init` and `pptx-typst module` include the
same helper. Use literal arguments in a native editable cell, for example:

```typst
table.cell(align: left + top)[
  #PptxCellParagraph(
    font-size: 18pt, align: "left", first: true, last: true,
    line-kind: "points", line-value: 24,
  )[#text(size: 18pt)[Field inspection]]
]
```

## Merged grids

Editable rectangular horizontal, vertical, and two-axis spans are now mapped
between native PowerPoint merge origins and Typst's `colspan`/`rowspan`.
Export requires literal physical track lengths and a complete grid with no
gutters. Use either both literal `x` and `y` coordinates, or leave both to
row-major placement. Out-of-bounds cells, overlaps and orphan PowerPoint
continuations are reported instead of being flattened or silently rearranged.
Different border paints on the segments of a single merged edge are not
reconstructed.

On a synthetic three-merge fixture the exported slide kept all three native
merge extents, all seven text locations and all seven colored cell rectangles
in the same LibreOffice rendering environment. The six existing no-table
example decks also retained all 56 page rasters on forced reconstruction.


## Portable fonts and reproducible visual checks

The Typst preview prefers the source font when it is available, then tries a
metric-compatible fallback for Calibri, Arial, or Times New Roman. The editable
PPTX still names the original family. In a nine-cell fallback control, the
worst horizontal error versus Impress dropped from 28.240 to 0.497 pt, and
vertical error remained below 0.068 pt. Compatibility of the available
substitute fonts matters: an arbitrary generic fallback is not interchangeable.

The [bilingual dashboard benchmark](../benchmarks/table_fidelity/README.md)
rebuilds both directions with 42 known baselines and 24 fill samples. For its
two synthetic slides, worst vertical drift went from 8.570 to 0.050 pt in
Typst, and 2.495 to 0.000 pt in the native Impress round trip. Maximum paint
error fell from 95 to 1 level in Typst and 94 to 1 in Impress. The built-in
grid rendered at 0.850 pt in both the source and round-tripped Impress PDFs
(0.450 pt before). These tests do not reproduce desktop PowerPoint or validate
PDF text extraction for Khmer.

## Related check: single-paragraph text boxes

A separate preview adjustment uses Office-like top and bottom text edges for
simple single-paragraph frames with no bullets or hard breaks. It does not
change the layout model for lists and multiple paragraphs, or alter editable
PowerPoint runs. On six repository decks plus the bilingual dashboard, 729
unique text labels present in all three renders had mean absolute vertical
error **6.838 → 0.252 pt** versus the LibreOffice source render; none worsened
by more than one point. The dashboard's two 32 pt headings improved from
about 9.1 pt to under 0.1 pt. Matched labels are not a claim that all text is
matched, and wrapping or complex text frames can still differ substantially.
