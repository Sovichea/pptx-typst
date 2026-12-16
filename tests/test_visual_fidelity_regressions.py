from __future__ import annotations

from pptx_typst.engine import run_typst

import os
from pathlib import Path
import shutil
import subprocess
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Pt
from pptx.oxml.xmlchemy import OxmlElement

from pptx_typst.typst_to_pptx import convert as typst_to_pptx


ROOT = Path(__file__).resolve().parents[1]


def convert_forward(source: Path, project: Path) -> None:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(source), "--output", str(project)],
        cwd=ROOT, env=env, check=True, capture_output=True, text=True, timeout=120,
    )


def test_table_rows_retain_source_frame_height_and_proportions(tmp_path: Path) -> None:
    source = tmp_path / "table.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(4, 1, Pt(20), Pt(30), Pt(300), Pt(80)).table
    for row in table.rows:
        row.height = Pt(10)
    slide.shapes[-1].height = Pt(80)
    deck.save(source)

    convert_forward(source, project)
    typst_source = (project / "main.typ").read_text(encoding="utf-8")
    assert "rows:(20.000pt, 20.000pt, 20.000pt, 20.000pt)" in typst_source


def test_table_cell_geometry_retains_four_insets_and_independent_anchors(tmp_path: Path) -> None:
    source = tmp_path / "operations-kpi.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(3, 3, Pt(24), Pt(40), Pt(660), Pt(330)).table
    for row, anchor in enumerate((MSO_ANCHOR.TOP, MSO_ANCHOR.MIDDLE, MSO_ANCHOR.BOTTOM)):
        for col, alignment in enumerate((PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT)):
            cell = table.cell(row, col)
            cell.margin_left, cell.margin_right = Pt(26), Pt(2)
            cell.margin_top, cell.margin_bottom = Pt(18), Pt(4)
            if (row, col) != (0, 0):  # Exercise the OOXML default top anchor too.
                cell.vertical_anchor = anchor
            paragraph = cell.text_frame.paragraphs[0]
            paragraph.alignment = alignment
            first = paragraph.add_run()
            first.text = f"KPI {row * 3 + col + 1}"
            first.font.size = Pt(20.5)
            first.font.name = "Liberation Sans"
            if (row, col) == (0, 0):
                paragraph.add_line_break()
                second = paragraph.add_run()
                second.text = "Weekly target"
                second.font.size = Pt(14)
                subparagraph = cell.text_frame.add_paragraph()
                subparagraph.add_run().text = "Next period"
    deck.save(source)

    convert_forward(source, project)
    generated = (project / "main.typ").read_text(encoding="utf-8")
    inset = "inset:(left:26.000pt, right:2.000pt, top:18.000pt, bottom:4.000pt)"
    for vertical in ("top", "horizon", "bottom"):
        for horizontal in ("left", "center", "right"):
            assert f"{inset},align:{horizontal} + {vertical}" in generated
    assert 'size: 20.50pt' in generated
    assert '"KPI 1")#linebreak()#text' in generated
    assert '"Weekly target")]#PptxCellParagraph(' in generated
    run_typst(
        ["typst-py", "compile", "main.typ", "output.pdf"], cwd=project,
        check=True, capture_output=True, text=True, timeout=120,
    )
    assert (project / "output.pdf").stat().st_size > 0

    roundtrip = tmp_path / "operations-kpi-roundtrip.pptx"
    assert typst_to_pptx(project / "main.typ", roundtrip)["tables"] == 1
    returned = next(s.table for s in Presentation(roundtrip).slides[0].shapes if s.has_table)
    for row, anchor in enumerate((MSO_ANCHOR.TOP, MSO_ANCHOR.MIDDLE, MSO_ANCHOR.BOTTOM)):
        for col, alignment in enumerate((PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT)):
            cell = returned.cell(row, col)
            assert tuple(getattr(cell, f"margin_{side}").pt for side in ("left", "right", "top", "bottom")) == (26, 2, 18, 4)
            assert cell.vertical_anchor == anchor
            assert cell.text_frame.paragraphs[0].alignment == alignment
            assert cell.text_frame.paragraphs[0].runs[0].font.size.pt == 20.5
            assert cell.text_frame.paragraphs[0].runs[0].font.name == "Liberation Sans"
    assert returned.cell(0, 0).text == "KPI 1\vWeekly target\nNext period"


def test_theme_fill_reference_is_resolved_to_native_vector_color(tmp_path: Path) -> None:
    source = tmp_path / "theme-fill.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Pt(100), Pt(100), Pt(200), Pt(200))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(1, 2, 3)
    shape._element.spPr.remove(shape._element.spPr.xpath("./a:solidFill")[0])
    fill_ref = shape._element.xpath("./p:style/a:fillRef")[0]
    fill_ref.set("idx", "1")
    fill_ref[0].set("val", "accent2")
    deck.save(source)

    convert_forward(source, project)
    vector_assets = list((project / "assets" / "media").glob("shape_*.svg"))
    assert any('#C0504D' in path.read_text(encoding="utf-8") for path in vector_assets)


def test_wingdings_section_sign_bullet_maps_to_square(tmp_path: Path) -> None:
    source = tmp_path / "wingdings-bullet.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    text_box = slide.shapes.add_textbox(Pt(40), Pt(40), Pt(400), Pt(100))
    paragraph = text_box.text_frame.paragraphs[0]
    paragraph.add_run().text = "List item"
    ppr = paragraph._p.get_or_add_pPr()
    bullet = OxmlElement("a:buChar")
    bullet.set("char", chr(0x00A7))
    font = OxmlElement("a:buFont")
    font.set("typeface", "Wingdings")
    ppr.append(bullet)
    ppr.append(font)
    deck.save(source)

    convert_forward(source, project)
    typst_source = (project / "main.typ").read_text(encoding="utf-8")
    assert chr(0x25AA) in typst_source
    assert chr(0x00A7) not in typst_source


def test_placeholder_run_formatting_roundtrips(tmp_path: Path) -> None:
    source = tmp_path / "rich-placeholder.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[5])
    paragraph = slide.shapes.title.text_frame.paragraphs[0]
    bold = paragraph.add_run()
    bold.text = "Bold title "
    bold.font.bold = True
    italic = paragraph.add_run()
    italic.text = "italic ending"
    italic.font.italic = True
    line_break = OxmlElement("a:br")
    paragraph._p.insert(list(paragraph._p).index(bold._r) + 1, line_break)
    deck.save(source)

    convert_forward(source, project)
    typst_source = (project / "main.typ").read_text(encoding="utf-8")
    assert "PptxPlaceholderRun" in typst_source
    assert 'weight:"bold"' in typst_source
    assert "italic:true" in typst_source
    assert 'PptxPlaceholderRun(text:"\\n", font:"Calibri", size:44.000pt' in typst_source

    typst = "typst-py"
    if typst:
        run_typst(
            [typst, "compile", "main.typ", "output.pdf"], cwd=project,
            check=True, capture_output=True, text=True, timeout=120,
        )
    output = tmp_path / "rich-roundtrip.pptx"
    typst_to_pptx(project / "main.typ", output)
    converted = Presentation(output)
    title = next(shape for shape in converted.slides[0].shapes if shape.is_placeholder and shape.text)
    runs = title.text_frame.paragraphs[0].runs
    assert [run.text for run in runs] == ["Bold title ", "italic ending"]
    assert runs[0].font.bold is True
    assert runs[1].font.italic is True
    assert len(title.text_frame.paragraphs[0]._p.xpath('./a:br')) == 1


def test_connector_uses_editable_typst_line_and_roundtrips(tmp_path: Path) -> None:
    source = tmp_path / "connector.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    connector = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Pt(80), Pt(90), Pt(420), Pt(260)
    )
    connector.line.color.rgb = RGBColor(210, 25, 35)
    connector.line.width = Pt(2.25)
    deck.save(source)

    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(source), "--output", str(project)],
        cwd=ROOT, env=env, check=True, capture_output=True, text=True, timeout=120,
    )
    typst_source = (project / "main.typ").read_text(encoding="utf-8")
    assert "PptxLine(start:" in typst_source
    assert "#D21923" in typst_source

    typst = "typst-py"
    if typst:
        run_typst(
            [typst, "compile", "main.typ", "output.pdf"], cwd=project,
            check=True, capture_output=True, text=True, timeout=120,
        )

    output = tmp_path / "roundtrip.pptx"
    typst_to_pptx(project / "main.typ", output)
    converted = Presentation(output)
    lines = [shape for shape in converted.slides[0].shapes
             if shape.shape_type == MSO_SHAPE_TYPE.LINE]
    assert len(lines) == 1
    assert lines[0].line.color.rgb == RGBColor(210, 25, 35)


def test_triangle_connector_marker_renders_and_roundtrips(tmp_path: Path) -> None:
    source = tmp_path / "connector-arrow.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    connector = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Pt(80), Pt(90), Pt(420), Pt(260)
    )
    connector.line.color.rgb = RGBColor(210, 25, 35)
    connector.line.width = Pt(2.25)
    marker = OxmlElement("a:tailEnd")
    marker.set("type", "triangle")
    marker.set("w", "med")
    marker.set("len", "med")
    connector._element.spPr.get_or_add_ln().append(marker)
    start_marker = OxmlElement("a:headEnd")
    start_marker.set("type", "triangle")
    start_marker.set("w", "sm")
    start_marker.set("len", "lg")
    connector._element.spPr.get_or_add_ln().append(start_marker)
    deck.save(source)

    convert_forward(source, project)
    typst_source = (project / "main.typ").read_text(encoding="utf-8")
    assert 'tail-end:"triangle"' in typst_source
    assert 'head-end:"triangle"' in typst_source
    assert "tail-points:" in typst_source
    assert "head-points:" in typst_source
    typst = "typst-py"
    if typst:
        run_typst(
            [typst, "compile", "main.typ", "output.pdf"], cwd=project,
            check=True, capture_output=True, text=True, timeout=120,
        )

    output = tmp_path / "connector-arrow-roundtrip.pptx"
    typst_to_pptx(project / "main.typ", output)
    converted = Presentation(output)
    lines = [shape for shape in converted.slides[0].shapes
             if shape.shape_type == MSO_SHAPE_TYPE.LINE]
    assert len(lines) == 1
    tail_markers = lines[0]._element.spPr.xpath("./a:ln/a:tailEnd")
    head_markers = lines[0]._element.spPr.xpath("./a:ln/a:headEnd")
    assert len(tail_markers) == 1
    assert len(head_markers) == 1
    assert tail_markers[0].get("type") == "triangle"
    assert tail_markers[0].get("w") == "med"
    assert tail_markers[0].get("len") == "med"
    assert head_markers[0].get("type") == "triangle"
    assert head_markers[0].get("w") == "sm"
    assert head_markers[0].get("len") == "lg"


def test_group_transform_does_not_inflate_vector_stroke(tmp_path: Path) -> None:
    source = tmp_path / "grouped-stroke.pptx"
    project = tmp_path / "typst-project"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    group = slide.shapes.add_group_shape()
    shape = group.shapes.add_shape(MSO_SHAPE.RECTANGLE, Pt(0), Pt(0), Pt(50), Pt(40))
    shape.fill.background()
    shape.line.color.rgb = RGBColor(220, 0, 0)
    shape.line.width = Pt(2.25)

    # The child artwork is 50 x 40 pt, while the enclosing group maps it to
    # 500 x 400 pt. Its line should remain 2.25 pt after the SVG is scaled.
    transform = group._element.grpSpPr.xfrm
    transform.ext.cx = int(transform.ext.cx) * 10
    transform.ext.cy = int(transform.ext.cy) * 10
    deck.save(source)

    convert_forward(source, project)
    vector_assets = list((project / "assets" / "media").glob("shape_*.svg"))
    assert len(vector_assets) == 1
    svg = vector_assets[0].read_text(encoding="utf-8")
    assert 'stroke="#DC0000"' in svg
    assert 'stroke-width="0.225"' in svg

    typst = "typst-py"
    if typst:
        run_typst(
            [typst, "compile", "main.typ", "output.pdf"], cwd=project,
            check=True, capture_output=True, text=True, timeout=120,
        )
