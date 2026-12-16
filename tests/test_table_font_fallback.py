"""Office-compatible preview fonts must not replace native PPTX font names."""
import subprocess
import sys

from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt

from pptx_typst.engine import compile_document
from pptx_typst.typst_to_pptx import convert


def test_compatible_font_fallback_keeps_office_typefaces(tmp_path):
    src = tmp_path / "fixture.pptx"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(1, 3, Pt(20), Pt(20), Pt(660), Pt(90)).table
    pairings = (("Calibri", "Carlito"), ("Arial", "Liberation Sans"), ("Times New Roman", "Liberation Serif"))
    for col, (requested, _) in enumerate(pairings):
        cell = table.cell(0, col)
        para = cell.text_frame.paragraphs[0]
        para.alignment = PP_ALIGN.RIGHT
        run = para.add_run()
        run.text = "Rows reviewed: 27"
        run.font.name = requested
        run.font.size = Pt(20)
        if col == 0:
            run.text += " ស្រូវ"
            cs = OxmlElement("a:cs")
            cs.set("typeface", "Noto Sans Khmer")
            run._r.get_or_add_rPr().append(cs)
    deck.save(src)
    project=tmp_path / "import"
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(src), "--output", str(project), "--reconstruct"],
        check=True, capture_output=True, text=True, timeout=120,
    )
    main = project / "main.typ"
    ir = main.read_text(encoding="utf-8")
    for requested, fallback in pairings:
        assert f'"{requested}", "{fallback}", "Libertinus Serif")' in ir
    assert 'name:"Noto Sans Khmer",covers:regex(' in ir
    compile_document(main, project / "preview.pdf")
    out = tmp_path / "roundtrip.pptx"
    report=convert(main,out)
    assert report["tables"]==1 and not report["unsupported"]
    native=next(shape.table for shape in Presentation(out).slides[0].shapes if shape.has_table)
    for col, (requested, _) in enumerate(pairings):
        run=native.cell(0,col).text_frame.paragraphs[0].runs[0]
        assert run.font.name==requested
        assert run.text==table.cell(0,col).text
    assert native.cell(0,0).text_frame.paragraphs[0].runs[0]._r.xpath('./a:rPr/a:cs/@typeface') == ["Noto Sans Khmer"]
