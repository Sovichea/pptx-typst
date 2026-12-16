"""Round-trip explicit DrawingML spacing on editable table paragraphs."""
import os
from pathlib import Path
import subprocess
import sys

from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt

from pptx_typst.engine import compile_document
from pptx_typst.typst_to_pptx import convert

ROOT = Path(__file__).resolve().parents[1]


def _reconstruct(pptx, out):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(pptx), "--output",
         str(out), "--reconstruct"],
        cwd=ROOT, env=env, check=True, capture_output=True, text=True, timeout=120,
    )


def _properties(paragraph):
    ppr = paragraph._p.pPr
    return [tuple((x.tag.rsplit("}", 1)[-1], int(x.get("val"))) for x in ppr.xpath(f"./a:{prop}/*"))
            if ppr is not None else () for prop in ("lnSpc", "spcBef", "spcAft")]


def test_explicit_paragraph_layout_survives_native_table_roundtrip(tmp_path):
    source = tmp_path / "input.pptx"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(1, 2, Pt(20), Pt(24), Pt(540), Pt(250)).table
    cell = table.cell(0, 0)
    cell.vertical_anchor = MSO_ANCHOR.BOTTOM
    cell.margin_top = Pt(7.1)
    cell.margin_bottom = Pt(11.5)
    first = cell.text_frame.paragraphs[0]
    first.alignment = PP_ALIGN.CENTER
    first.line_spacing = Pt(25.25)
    first.space_before = Pt(0)
    first.space_after = Pt(6.75)
    a = first.add_run()
    a.text = "Measured output"
    a.font.name = "Noto Sans"
    a.font.size = Pt(18.5)
    first.add_line_break()
    a = first.add_run()
    a.text = "ទិន្នន័យ"
    a.font.name = "Noto Sans Khmer"
    a.font.size = Pt(18.5)
    second = cell.text_frame.add_paragraph()  # Keep an intentionally empty paragraph.
    second.alignment = PP_ALIGN.CENTER
    second.line_spacing = 1.25
    before = OxmlElement("a:spcBef")
    pct = OxmlElement("a:spcPct")
    pct.set("val", "12500")
    before.append(pct)
    second._p.pPr.insert(1, before)
    third = cell.text_frame.add_paragraph()
    third.alignment = PP_ALIGN.CENTER
    third.space_after = Pt(2.75)
    third.add_run().text = "Next sample"
    other = table.cell(0, 1)
    other.text = "No explicit spacing"
    expected = [_properties(p) for p in cell.text_frame.paragraphs]
    deck.save(source)

    project = tmp_path / "project"
    _reconstruct(source, project)
    main = project / "main.typ"
    text = main.read_text(encoding="utf-8")
    assert text.count("#PptxCellParagraph(") == 4
    assert 'line-kind:"points", line-value:25.250' in text
    assert 'line-kind:"percent", line-value:125.000' in text
    assert 'before-kind:"percent", before-value:12.500' in text
    assert '#import "table_paragraph.typ": PptxCellParagraph' in text
    pdf = project / "preview.pdf"
    compile_document(main, pdf)
    assert pdf.read_bytes().startswith(b"%PDF")

    out = tmp_path / "export.pptx"
    assert convert(main, out)["tables"] == 1
    slide = Presentation(out).slides[0]
    table = next(s.table for s in slide.shapes if s.has_table)
    returned = table.cell(0, 0)
    assert returned.vertical_anchor == MSO_ANCHOR.BOTTOM
    assert returned.margin_top.pt == 7.1 and returned.margin_bottom.pt == 11.5
    assert returned.text == cell.text
    for p in returned.text_frame.paragraphs:
        assert p.alignment == PP_ALIGN.CENTER
    assert [_properties(p) for p in returned.text_frame.paragraphs] == expected
    assert table.cell(0, 1).text == other.text
    assert _properties(table.cell(0, 1).text_frame.paragraphs[0]) == [(), (), ()]

    again = tmp_path / "reconstructed"
    _reconstruct(out, again)
    assert "#PptxCellParagraph(" in (again / "main.typ").read_text(encoding="utf8")
    compile_document(again / "main.typ", again / "preview.pdf")


def test_mixed_alignment_keeps_khmer_typeface_and_language(tmp_path):
    source = tmp_path / "mixed.pptx"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    cell = slide.shapes.add_table(1, 1, Pt(25), Pt(25), Pt(500), Pt(200)).table.cell(0, 0)
    text = "Plot A: ដំណាំស្រូវ"
    alignments = (PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.JUSTIFY)
    for index, alignment in enumerate(alignments):
        paragraph = cell.text_frame.paragraphs[0] if index == 0 else cell.text_frame.add_paragraph()
        paragraph.alignment = alignment
        run = paragraph.add_run()
        run.text = text
        run.font.name = "Noto Sans"
        run.font.size = Pt(18.5)
        props = run._r.get_or_add_rPr()
        props.set("lang", "km-KH")
        cs = OxmlElement("a:cs")
        cs.set("typeface", "Noto Serif Khmer")
        props.append(cs)
    deck.save(source)

    project = tmp_path / "project"
    _reconstruct(source, project)
    main = project / "main.typ"
    ir = main.read_text(encoding="utf-8")
    assert 'name:"Noto Serif Khmer",covers:regex(' in ir
    for alignment in ("left", "center", "right", "justify"):
        assert f'align:"{alignment}"' in ir
    compile_document(main, project / "preview.pdf")

    out = tmp_path / "export.pptx"
    assert convert(main, out)["tables"] == 1
    shape = next(s for s in Presentation(out).slides[0].shapes if s.has_table)
    returned = shape.table.cell(0, 0).text_frame.paragraphs
    assert [p.alignment for p in returned] == list(alignments)
    for paragraph in returned:
        run = paragraph.runs[0]
        assert run.text == text
        assert run.font.name == "Noto Sans"
        assert run.font.size.pt == 18.5
        assert run._r.rPr.get("lang") == "km-KH"
        assert run._r.xpath("./a:rPr/a:cs/@typeface") == ["Noto Serif Khmer"]
