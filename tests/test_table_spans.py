"""Rectangular merged cells remain native and editable in both directions."""
import subprocess
import sys

from pptx import Presentation
from pptx.util import Pt
from pptx_typst.engine import compile_document
from pptx_typst.typst_to_pptx import convert


def test_import_and_rebuild_native_merges(tmp_path):
    source = tmp_path / "source.pptx"
    project = tmp_path / "typst"
    deck = Presentation()
    t = deck.slides.add_slide(deck.slide_layouts[6]).shapes.add_table(
        3, 4, Pt(32), Pt(36), Pt(480), Pt(180)
    ).table
    t.cell(0, 0).merge(t.cell(1, 1))
    t.cell(0, 2).merge(t.cell(0, 3))
    t.cell(1, 3).merge(t.cell(2, 3))
    for r, row in enumerate(t.rows):
        for c, cell in enumerate(row.cells):
            if not cell.is_spanned:
                cell.text = f"Editable {r},{c}"
    deck.save(source)
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(source), "--output", str(project), "--reconstruct"],
        check=True,
    )
    main = project / "main.typ"
    generated = main.read_text()
    assert "x:0,y:0,colspan:2,rowspan:2" in generated
    assert "x:2,y:0,colspan:2,rowspan:1" in generated
    assert "x:3,y:1,colspan:1,rowspan:2" in generated
    assert generated.count("table.cell(") == 7
    compile_document(main, project / "preview.pdf")
    out = tmp_path / "roundtrip.pptx"
    report = convert(main, out)
    assert report["tables"] == 1 and not report["unsupported"]
    actual = next(s.table for s in Presentation(out).slides[0].shapes if s.has_table)
    for r, row in enumerate(t.rows):
        for c, cell in enumerate(row.cells):
            rebuilt = actual.cell(r,c)
            assert rebuilt.text == cell.text
            assert rebuilt.is_merge_origin == cell.is_merge_origin
            assert rebuilt.is_spanned == cell.is_spanned
            if cell.is_merge_origin:
                assert (rebuilt.span_height,rebuilt.span_width)==(cell.span_height,cell.span_width)


def test_static_implicit_cells_and_malformed_overlap(tmp_path):
    project = tmp_path / "author.typ"
    out = tmp_path / "export.pptx"
    head = '''#Root(width:400pt,height:300pt,children:[
        #Place(x:20pt,y:20pt,child:table(columns:(80pt,80pt,80pt),rows:(30pt,30pt),'''
    project.write_text(head + 'table.cell(colspan:2)[Header], [A], [B], [C], [D]))])')
    assert convert(project,out)["tables"] == 1
    t = next(s.table for s in Presentation(out).slides[0].shapes if s.has_table)
    assert t.cell(0,0).span_width == 2
    assert t.cell(1,2).text == "D"
    project.write_text(head + 'table.cell(x:0,y:0,colspan:2)[Header], table.cell(x:1,y:0)[Overlap]))])')
    report = convert(project,out)
    assert report["tables"] == 0
    assert report["unsupported"][0]["kind"] == "invalid_table_grid"


def test_malformed_source_merge_is_reported_without_flattening(tmp_path):
    import json

    pptx = tmp_path / "orphan.pptx"
    target = tmp_path / "result"
    p = Presentation()
    table = p.slides.add_slide(p.slide_layouts[6]).shapes.add_table(
        2, 2, Pt(20), Pt(20), Pt(100), Pt(80)
    ).table
    table.cell(0,0)._tc.set("hMerge","1")
    p.save(pptx)
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(pptx), "--output", str(target), "--reconstruct"],
        check=True,
    )
    report = json.loads((target / "conversion_report.json").read_text())
    assert not report["counts"].get("table_placements")
    assert any(warning["source_type"] == "invalid_table_grid" for warning in report["warnings"])


def test_reports_partially_explicit_grid_without_guessing(tmp_path):
    source=tmp_path / "partial.typ"
    source.write_text('''#Root(width:200pt,height:160pt,children:[
        #Place(x:0pt,y:0pt,child:table(columns:(45pt,45pt),rows:(30pt,30pt),
            [A], table.cell(x:0)[B], [C], [D]))
    ])''',encoding="utf-8")
    report=convert(source,tmp_path / "partial.pptx")
    assert report["tables"]==0
    assert report["unsupported"][0]["kind"]=="invalid_table_grid"
    assert "both explicit coordinates" in report["unsupported"][0]["example"]


def test_native_absolute_mixed_units_keep_merge_geometry(tmp_path):
    source=tmp_path / "mixed-length-units.typ"
    source.write_text('''#Root(width:220pt,height:160pt,children:[
        #Place(x:10pt,y:15pt,child:table(columns:(1in,25.4mm),rows:(2.54cm,.5in),
            gutter:0pt, table.cell(colspan:2)[Heading], [Left], [Right]))
    ])''',encoding="utf-8")
    pptx=tmp_path / "units.pptx"
    report=convert(source,pptx)
    assert report["tables"]==1 and not report["unsupported"]
    shape=next(s for s in Presentation(pptx).slides[0].shapes if s.has_table)
    assert (shape.left.pt,shape.top.pt,shape.width.pt,shape.height.pt)==(10,15,144,108)
    assert shape.table.cell(0,0).span_width==2
    assert report["items"][0]["merged_cells"]==[{"row":0,"column":0,"rowspan":1,"colspan":2}]
