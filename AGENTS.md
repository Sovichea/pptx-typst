# Working on pptx-typst

These instructions are for coding and presentation agents. The [README](README.md)
is the user-facing guide. Read the
[conversion skill](.agents/skills/pptx-typst/SKILL.md) before importing or
exporting an existing deck and the
[design skill](.agents/skills/pptx-typst-design/SKILL.md) before authoring or
restyling a deck.

## Choose the source route

- **Existing PPTX:** Keep the original. Import to a separate project with
  `pptx-to-typst INPUT.pptx --output PROJECT`. Read the reports and asset
  manifest; retain `main.typ`, the generated helper, media, master/layout
  relationships, and source object markers. Edit that project directly; do not
  re-import over hand-edited source.
- **Existing general Typst:** Preserve the original entrypoint and assets.
  Inspect the rendered presentation, slide sizes, objects and ordering before
  adapting it. Use `pptx-typst init PROJECT` for a separate baseline and move the
  visible content into supported static declarations. Materialize macros,
  loops, layout computations, and data lookups into static values. Keep
  `PptxStatic` only for artwork whose contents need not be editable in Office.
  Do not rasterize whole slides to conceal unsupported objects.
- **New deck:** Initialize with `pptx-typst init PROJECT`. Put common elements in
  `PptxMaster` and `PptxLayout`; put slide content in `PptxSlide` and place native
  text, shapes, or tables using the generated helper. The starter initializes
  local Git by default; use `--no-git` when the parent repository should track
  the deck. Do not add a remote or push without authorization.

## Author for the supported subset

- Use literal point geometry and supported static declarations. Preserve
  slide boundaries, artwork aspect ratios, alignment, z-order, and explicit
  dimensions. Use 0.5 pt steps for new font sizes; preserve authored source
  sizes during import rather than quantizing them.
- Keep text, table cells, hard line breaks, and paragraph boundaries editable.
  Preserve four independent insets and the source spacing units. Distinguish
  literal point pitch from percentage pitch. Keep solid/alpha table paints and
  supported rectangular merges native. See
  [table constraints and benchmark](docs/table-cell-fidelity.md).
- Keep visible copy in content blocks when authoring. Preserve existing
  imported paragraph records unless you are intentionally rewriting their
  content. Review fallback reports instead of silently dropping content or
  changing fonts to fit.
- Static vector artwork is a picture after export, not native PowerPoint
  chart data or independent editable text. Do not make native claims for
  SmartArt previews, animation, or arbitrary Typst programs.

## Verify the actual export

1. Compile the structured project:
   `pptx-typst compile PROJECT/main.typ --output PROJECT/preview.pdf`.
2. Export to a separate folder:
   `typst-to-pptx PROJECT/main.typ --output OUT/deck.pptx`. Check the import
   and export reports; call out incomplete or non-editable content.
3. Reopen the PPTX and inspect native objects, fonts, alignment, and
   representative slides. For a real independent round trip, re-import
   using `pptx-to-typst OUT/deck.pptx --output CHECK --reconstruct`.
   An import reporting `source_restoration: "exact"` recovered embedded
   source bytes; it did not check the current OOXML geometry or render.
4. Compare actual renderers at equal slide dimensions and with compatible
   fonts. Distinguish structural fidelity (e.g. native cells and point
   margins), Typst preview fidelity, and actual desktop PowerPoint behavior.
   Label LibreOffice results as LibreOffice. Report unmeasured or unmatched
   content rather than treating it as a pass.
5. The current exporter embeds source and discoverable local dependencies.
   Inspect the payload before sharing editable files; it may contain private
   source-only material. Do not assume that invisible content is absent.
   Never put client data, non-redistributable fonts, or confidential design
   material into this public repository, its tests, or its examples.

## Change the converter

- Keep fixes scoped. Add a synthetic regression, run
  `python -m pip install -e ".[test]"` and `python -m pytest -q`, and exercise
  the installed entry points if CLI behavior changes.
- For fidelity changes, measure both directions where applicable. Favor exact
  editable geometry, spacing, text, and font sizes over renderer-dependent line
  wrapping. Use the [bilingual table fixture](benchmarks/table_fidelity/README.md)
  where appropriate.
- Keep `init`, `module`, and installed wheel/sdist resources aligned. Build
  distributions and smoke-test one installed wheel with `init`, compilation,
  and a small round trip before tagging a release. Update the README and
  release notes with verified capabilities and known limits.
