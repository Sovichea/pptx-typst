import subprocess
import sys
from zipfile import ZipFile

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_FILL
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt

from pptx_typst.table_styles import srgb_tint, table_style_parts
from pptx_typst import typst_to_pptx

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def convert_and_rebuild(source, tmp_path):
    project = tmp_path / "import"
    subprocess.run(
        [sys.executable, "-m", "pptx_typst.pptx_to_typst", str(source), "--output", str(project), "--reconstruct"],
        check=True, capture_output=True, text=True, timeout=120,
    )
    result = tmp_path / "roundtrip.pptx"
    assert typst_to_pptx(project / "main.typ", result)["tables"] == 1
    return next(shape.table for shape in Presentation(result).slides[0].shapes if shape.has_table)


def color(cell):
    return str(cell.fill.fore_color.rgb) if cell.fill.type == MSO_FILL.SOLID else None


def test_builtin_medium2_resolves_theme_and_preserves_explicit_overrides(tmp_path):
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(4, 3, Pt(12), Pt(15), Pt(300), Pt(140)).table
    table.last_col = True
    for r, row in enumerate(table.rows):
        for c, cell in enumerate(row.cells):
            cell.text = f"{r} {c}"
    table.cell(0, 1).fill.background()
    table.cell(0, 1).text_frame.paragraphs[0].runs[0].font.color.rgb = RGBColor(0x34, 0x21, 0x77)
    table.cell(1, 2).fill.solid()
    table.cell(1, 2).fill.fore_color.rgb = RGBColor(0x82, 0x36, 0x54)
    source = tmp_path / "styled.pptx"
    deck.save(source)
    with ZipFile(source) as zf:
        theme = etree.fromstring(zf.read("ppt/theme/theme1.xml"))
    accent = theme.find(f"{A}themeElements/{A}clrScheme/{A}accent1/{A}srgbClr").get("val")
    body = ["".join(f"{srgb_tint(int(accent[j:j+2], 16), v):02X}" for j in (0, 2, 4)) for v in (.4, .2)]
    t = convert_and_rebuild(source, tmp_path)
    assert [[color(t.cell(r,c)) for c in range(3)] for r in range(4)] == [
        [accent, None, accent], [body[0], body[0], "823654"],
        [body[1], body[1], accent], [body[0], body[0], accent],
    ]
    assert all(not getattr(t, flag) for flag in ("first_row", "last_col", "horz_banding", "vert_banding"))
    first=t.cell(0, 0).text_frame.paragraphs[0].runs[0]
    assert str(first.font.color.rgb) == "FFFFFF"
    assert first.font.size.pt==18
    assert first.font.name=="Calibri"
    assert str(t.cell(0, 1).text_frame.paragraphs[0].runs[0].font.color.rgb) == "342177"
    assert str(t.cell(1, 0).text_frame.paragraphs[0].runs[0].font.color.rgb) == "000000"


def test_explicit_style_parts_resolve_band2_corners_and_no_fill(tmp_path):
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(5, 4, Pt(12), Pt(15), Pt(300), Pt(140)).table
    table.first_col = table.last_col = table.last_row = True
    for row in table.rows:
        for cell in row.cells:
            cell.text = "Editable"
    props = table._tbl.tblPr
    style_id = props.find(A + "tableStyleId").text
    custom = OxmlElement("a:tblStyle")
    custom.set("styleId",style_id)
    custom.set("styleName","Synthetic table fixture")
    for part, pigment in {
        "wholeTbl":"101010", "band1H":"202020", "band2H":"303030", "firstCol":"404040",
        "lastCol":"505050", "firstRow":"606060", "lastRow":"707070", "nwCell":"808080",
        "seCell":"909090", "neCell":None,
    }.items():
        zone = etree.SubElement(custom,A+part)
        fill = etree.SubElement(etree.SubElement(zone,A+"tcStyle"),A+"fill")
        if pigment:
            etree.SubElement(etree.SubElement(fill,A+"solidFill"),A+"srgbClr",val=pigment)
        else:
            etree.SubElement(fill,A+"noFill")
    unstyled = tmp_path / "unmodified.pptx"
    deck.save(unstyled)
    source = tmp_path / "custom.pptx"
    with ZipFile(unstyled) as zin, ZipFile(source, "w") as zout:
        for member in zin.infolist():
            data = zin.read(member.filename)
            if member.filename == "ppt/tableStyles.xml":
                styles = etree.fromstring(data)
                styles.append(custom)
                data = etree.tostring(styles)
            zout.writestr(member,data)
    t = convert_and_rebuild(source, tmp_path)
    assert [[color(t.cell(r,c)) for c in range(4)] for r in range(5)] == [
        ["808080","606060","606060",None], ["404040","202020","202020","505050"],
        ["404040","303030","303030","505050"], ["404040","202020","202020","505050"],
        ["707070","707070","707070","909090"],
    ]


def test_authored_table_column_fills_borders_and_no_fill_remain_editable(tmp_path):
    source = tmp_path / "authored.typ"
    source.write_text('''
#Root(width: 400pt, height: 280pt, children: [
  #Place(x:20pt,y:20pt,child:table(columns:(100pt,100pt,100pt), rows:(50pt,50pt),
    fill:(rgb("#33669966"), rgb("#ECF0F4")), stroke:none,
    [North], [East], [West],
    table.cell(fill:none, stroke:(bottom: 0.5mm + rgb("#AB342A88")))[South],
    table.cell(stroke:none)[Central],
    table.cell(fill:color.navy)[Offsite]))
])''', encoding="utf-8")
    result = tmp_path / "authored.pptx"
    report = typst_to_pptx(source,result)
    assert report["tables"] == 1
    assert not report["unsupported"]
    t = next(s.table for s in Presentation(result).slides[0].shapes if s.has_table)
    assert [color(t.cell(r,c)) for r in range(2) for c in range(3)] == [
        "336699", "ECF0F4", "336699", None, "ECF0F4", "001F3F"
    ]
    assert t.cell(0,0)._tc.xpath('./a:tcPr/a:solidFill/a:srgbClr/a:alpha')[0].get('val') == '40000'
    a=t.cell(1,0)
    assert a.text=="South"
    assert a._tc.xpath('./a:tcPr/a:lnT/a:noFill')
    edge=a._tc.xpath('./a:tcPr/a:lnB')[0]
    assert edge.get("w") == "18000"
    assert edge.find(A+'solidFill/'+A+'srgbClr').get('val') == "AB342A"
    assert edge.find(A+'solidFill/'+A+'srgbClr/'+A+'alpha').get('val') == "53333"


def test_both_band_axes_and_degenerate_corner_precedence():
    props = etree.Element(A+"tblPr",firstRow="on",lastRow="on",firstCol="1",lastCol="true",bandRow="true",bandCol="1")
    assert table_style_parts(props, 2, 2, 4, 4) == ["wholeTbl","band2H","band2V"]
    assert table_style_parts(props, 0, 0, 1, 1)[-1] == "nwCell"


def test_table_fill_reference_resolves_phclr_in_theme(tmp_path):
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(2, 2, Pt(12), Pt(15), Pt(260), Pt(75)).table
    style_id = "{45F7B06F-9E58-4F87-98DF-388736D50F8B}"
    table._tbl.tblPr.find(A + "tableStyleId").text = style_id
    for row in table.rows:
        for cell in row.cells:
            cell.text = "Inspection result"
    table.cell(1, 1).fill.background()
    raw = tmp_path / "raw.pptx"
    deck.save(raw)
    source = tmp_path / "theme-ref.pptx"
    with ZipFile(raw) as zin, ZipFile(source, "w") as zout:
        for member in zin.infolist():
            data=zin.read(member.filename)
            if member.filename=="ppt/tableStyles.xml":
                styles=etree.fromstring(data)
                custom=etree.SubElement(styles,A+"tblStyle",styleId=style_id,styleName="Theme references")
                whole=etree.SubElement(custom,A+"wholeTbl")
                material=etree.SubElement(whole,A+"tcStyle")
                fillref=etree.SubElement(material,A+"fillRef",idx="1")
                pigment=etree.SubElement(fillref,A+"srgbClr",val="2255A0")
                etree.SubElement(pigment,A+"alpha",val="80000")
                header=etree.SubElement(custom,A+"firstRow")
                style=etree.SubElement(header,A+"tcStyle")
                etree.SubElement(style,A+"fillRef",idx="0")
                data=etree.tostring(styles)
            if member.filename=="ppt/theme/theme1.xml":
                root=etree.fromstring(data)
                first=root.find(f"./{A}themeElements/{A}fmtScheme/{A}fillStyleLst")[0]
                assert first.tag==A+"solidFill"
                pigment=first.find(A+"schemeClr")
                assert pigment.get("val")=="phClr"
                etree.SubElement(pigment,A+"alphaMod",val="50000")
                data=etree.tostring(root)
            zout.writestr(member,data)
    rebuilt = convert_and_rebuild(source, tmp_path)
    assert [[color(rebuilt.cell(r,c)) for c in range(2)] for r in range(2)] == [[None,None],["2255A0",None]]
    alpha=rebuilt.cell(1,0)._tc.xpath('./a:tcPr/a:solidFill/a:srgbClr/a:alpha')
    assert alpha[0].get("val")=="40000"


def test_interior_line_reference_resolves_width_without_replacing_outer_edges(tmp_path):
    deck=Presentation()
    slide=deck.slides.add_slide(deck.slide_layouts[6])
    table=slide.shapes.add_table(2,2,Pt(20),Pt(20),Pt(260),Pt(90)).table
    table.first_row=False
    table.horz_banding=False
    style_id="{5BA1BC10-CB8A-4213-9A94-960F449E3369}"
    table._tbl.tblPr.find(A+"tableStyleId").text=style_id
    for row in table.rows:
        for cell in row.cells:
            cell.text="Site update"
    raw=tmp_path / "raw-grid.pptx"
    deck.save(raw)
    source=tmp_path / "referenced-grid.pptx"
    with ZipFile(raw) as zin, ZipFile(source,"w") as zout:
        for member in zin.infolist():
            data=zin.read(member.filename)
            if member.filename=="ppt/tableStyles.xml":
                styles=etree.fromstring(data)
                style=etree.SubElement(styles,A+"tblStyle",styleId=style_id,styleName="Inside/Outside")
                whole=etree.SubElement(style,A+"wholeTbl")
                tc_style=etree.SubElement(whole,A+"tcStyle")
                edge=etree.SubElement(tc_style,A+"tcBdr")
                outer=etree.SubElement(etree.SubElement(edge,A+"left"),A+"ln",w="12700")
                etree.SubElement(etree.SubElement(outer,A+"solidFill"),A+"srgbClr",val="D02000")
                inner=etree.SubElement(etree.SubElement(edge,A+"insideV"),A+"lnRef",idx="1")
                pigment=etree.SubElement(inner,A+"srgbClr",val="005599")
                etree.SubElement(pigment,A+"alpha",val="80000")
                data=etree.tostring(styles)
            if member.filename=="ppt/theme/theme1.xml":
                theme=etree.fromstring(data)
                first=theme.find(f"./{A}themeElements/{A}fmtScheme/{A}lnStyleLst")[0]
                first.set("w","38100")
                pigment=first.find(f"./{A}solidFill/{A}schemeClr")
                for transform in list(pigment):
                    pigment.remove(transform)
                data=etree.tostring(theme)
            zout.writestr(member,data)
    t=convert_and_rebuild(source,tmp_path)
    left=t.cell(0,0)._tc.xpath('./a:tcPr/a:lnL')[0]
    assert left.get("w")=="12700"
    assert left.find(f"./{A}solidFill/{A}srgbClr").get("val")=="D02000"
    for cell, edge in ((t.cell(0,0),"lnR"),(t.cell(0,1),"lnL")):
        line=cell._tc.xpath(f'./a:tcPr/a:{edge}')[0]
        color=line.find(f"./{A}solidFill/{A}srgbClr")
        assert line.get("w")=="38100"
        assert color.get("val")=="005599"
        assert color.find(A+"alpha").get("val")=="80000"


def test_medium2_intersecting_row_and_column_bands(tmp_path):
    deck=Presentation()
    slide=deck.slides.add_slide(deck.slide_layouts[6])
    table=slide.shapes.add_table(3,3,Pt(20),Pt(20),Pt(270),Pt(100)).table
    table.first_row=False
    table.horz_banding=table.vert_banding=True
    for row in table.rows:
        for cell in row.cells:
            cell.text="Row and column bands"
    source=tmp_path / "both-bands.pptx"
    deck.save(source)
    rebuilt=convert_and_rebuild(source,tmp_path)
    tinted=color(rebuilt.cell(0,0))
    assert color(rebuilt.cell(0,1))==tinted
    assert color(rebuilt.cell(1,0))==tinted
    assert color(rebuilt.cell(1,1))!=tinted
