# Editable table fidelity fixture

This two-slide community water dashboard uses synthetic operational data,
native banded tables, asymmetric insets, three text sizes, Khmer/Latin text,
soft breaks and distinct editable paragraphs. No production materials or
network access are required once the compiler, fonts and dependencies are present.

With `pptx-typst`, `pymupdf`, Noto Sans, Noto Sans Khmer, and LibreOffice
Impress installed, run from the checkout:

```sh
python benchmarks/table_fidelity/run.py /tmp/table-fidelity
```

Add `--before-src /path/to/baseline-checkout/src` to render an earlier
converter using the same Python environment. This produces the original
PowerPoint, both render routes, and `report.json`. It requires exactly 42
matching table baselines and samples the fill of all 24 native cells.
It checks geometry/color within tables, not full-slide pixel identity,
automatic line breaking, or actual desktop PowerPoint. The existing unit tests
also check the exported native cell/paragraph structure.
