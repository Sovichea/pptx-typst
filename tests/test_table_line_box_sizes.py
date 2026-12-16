"""Static line boxes may differ within one editable table paragraph."""
from pathlib import Path
import os
import subprocess
import sys

from pptx import Presentation
from pptx.util import Pt
import pytest

from pptx_typst.engine import compile_document
from pptx_typst.typst_to_pptx import convert


@pytest.mark.parametrize(
    "spacing,small_top",
    [(None, 12.0), (1.25, 15.6), (Pt(26), 23.6)],
)
def test_table_soft_break_does_not_keep_prior_font_height(tmp_path, spacing, small_top):
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(1, 1, Pt(20), Pt(25), Pt(440), Pt(250)).table
    paragraph = table.cell(0, 0).text_frame.paragraphs[0]
    paragraph.line_spacing = spacing
    big = paragraph.add_run()
    big.text = "Field population"
    big.font.name = "Noto Sans"
    big.font.size = Pt(18)
    paragraph.add_line_break()
    small = paragraph.add_run()
    small.text = "កំណត់សម្គាល់"
    small.font.name = "Noto Sans Khmer"
    small.font.size = Pt(12)
    source = tmp_path / "fixture.pptx"
    deck.save(source)
    project = tmp_path / "project"
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, PYTHONPATH=str(root / "src"))
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(source),
         "--output", str(project), "--reconstruct"],
        cwd=root, env=env, check=True, capture_output=True, text=True, timeout=120,
    )
    main = project / "main.typ"
    generated = main.read_text(encoding="utf-8")
    assert f'#linebreak()#text(top-edge: {small_top:.3f}pt, bottom-edge: -2.400pt,' in generated
    assert generated.count("top-edge:") == 1  # Avoid positional overrides on the dominant size.
    compile_document(main, project / "table.pdf")

    target = tmp_path / "editable.pptx"
    assert convert(main, target)["tables"] == 1
    table_shape = next(s for s in Presentation(target).slides[0].shapes if s.has_table)
    editable = table_shape.table.cell(0, 0).text_frame.paragraphs[0]
    assert editable.line_spacing == spacing
    assert editable.text == paragraph.text
    assert tuple(run.font.size.pt for run in editable.runs) == (18, 12)
