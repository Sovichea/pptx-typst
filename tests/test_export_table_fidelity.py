from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

from pptx_typst.typst_to_pptx import convert


def test_native_table_keeps_independent_insets_alignments_and_text(tmp_path):
    source = tmp_path / "main.typ"
    source.write_text(
        '''#PptxSlide(width:480pt,height:270pt,fill:rgb("#FFFFFF"),children:[
  #PptxPlace(x:22pt,y:26pt,child:table(columns:(145pt, 115pt),rows:(55pt, 42pt),
    align: right + horizon, inset:(y: 7pt, x: 4pt),
    table.cell(inset:(bottom: 6pt, right: 11pt, top: 3pt, left: 5pt),
      align: center + top)[#text(size: 12.5pt, style: "italic")[Pilot]
      #linebreak()#text(size: 11pt)[North#linebreak()site]#parbreak()#text(size: 10.5pt)[Week 1]],
    table.cell(align: left + bottom, inset:2pt)[Lead #text(size: 11pt, "operator #linebreak()") assigned],
    [Field team],
    table.cell(inset:(top: 9pt))[River workshop]))
])
''',
        encoding="utf-8",
    )
    output = tmp_path / "result.pptx"
    report = convert(source, output)
    assert report["tables"] == 1
    slide = Presentation(output).slides[0]
    shape = next(shape for shape in slide.shapes if shape.has_table)
    assert tuple(getattr(shape, k).pt for k in ('left','top','width','height')) == (22,26,260,97)

    def margins(cell):
        return tuple(getattr(cell, f'margin_{side}').pt for side in ('left','right','top','bottom'))

    a, b, c, d = (shape.table.cell(i,j) for i in range(2) for j in range(2))
    assert margins(a) == (5,11,3,6)
    assert margins(b) == (2,2,2,2)
    assert margins(c) == (4,4,7,7)
    assert margins(d) == (4,4,9,7)
    assert tuple(cell.vertical_anchor for cell in (a,b,c,d)) == (
        MSO_ANCHOR.TOP, MSO_ANCHOR.BOTTOM, MSO_ANCHOR.MIDDLE, MSO_ANCHOR.MIDDLE)
    assert tuple(cell.text_frame.paragraphs[0].alignment for cell in (a,b,c,d)) == (
        PP_ALIGN.CENTER, PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT)
    assert (a.text,b.text,c.text,d.text) == ('Pilot\vNorth\vsite\nWeek 1','Lead operator #linebreak() assigned','Field team','River workshop')
    assert [run.font.size.pt for p in a.text_frame.paragraphs for run in p.runs] == [12.5,11,11,10.5]
    assert a.text_frame.paragraphs[0].runs[0].font.italic
    assert b.text_frame.paragraphs[0].runs[0].font.size.pt == 11
