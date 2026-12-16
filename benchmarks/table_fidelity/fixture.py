"""Create a stand-alone bilingual dashboard with synthetic data only."""
import argparse
from pathlib import Path
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Pt


def text(slide,value,x,y,w,h,size,bold=False,color='173049'):
    p=slide.shapes.add_textbox(Pt(x),Pt(y),Pt(w),Pt(h)).text_frame.paragraphs[0]
    p.line_spacing=1.0
    r=p.add_run()
    r.text=value
    r.font.name='Noto Sans'
    r.font.size=Pt(size)
    r.font.bold=bold
    r.font.color.rgb=RGBColor.from_string(color)
def title(d,label,subtitle,index):
    s=d.slides.add_slide(d.slide_layouts[6])
    text(s,"COMMUNITY WATER ACCESS",36,27,550,32,11,True,'146B75')
    text(s,label,36,58,870,52,32,True)
    text(s,subtitle,36,110,870,35,15)
    text(s,"Illustrative field operations review",36,491,690,28,10,color='526174')
    text(s,f"{index:02}",897,491,45,28,10,True,'146B75')
    return s
def run(p,value,size=18,weight=False,color=None):
    r=p.add_run();r.text=value;r.font.name='Noto Sans';r.font.size=Pt(size);r.font.bold=weight
    pr=r._r.get_or_add_rPr()
    pr.set('lang','en-US')
    cs=OxmlElement('a:cs');cs.set('typeface','Noto Sans Khmer');pr.append(cs)
    if color: r.font.color.rgb=RGBColor.from_string(color)
def row_table(slide,headers,values):
    table=slide.shapes.add_table(len(values)+1,len(headers),Pt(42),Pt(166),Pt(876),Pt(299)).table
    table.first_row=True
    table.horz_banding=True
    for j,w in enumerate((264,172,440)): table.columns[j].width=Pt(w)
    for row,height in zip(table.rows,(50,83,83,83)):row.height=Pt(height)
    for i,row in enumerate((headers,*values)):
        for j,value in enumerate(row):
            c=table.cell(i,j);c.margin_left,c.margin_right=Pt(13),Pt(8);c.margin_top,c.margin_bottom=Pt(5),Pt(4)
            c.vertical_anchor=MSO_ANCHOR.MIDDLE
            p=c.text_frame.paragraphs[0]
            p.alignment=PP_ALIGN.RIGHT if j==1 else PP_ALIGN.LEFT
            if i:
                run(p,value[0],19 if j<2 else 18,j<2,'182A3C')
                if value[1]:
                    p.line_spacing=(1.10 if j==0 else Pt(24))
                    if j==0:
                        p.add_line_break()
                        run(p,value[1],11.5,color='364E60')
                    else:
                        p.space_after=Pt(2.0)
                        p=c.text_frame.add_paragraph()
                        p.alignment=PP_ALIGN.RIGHT if j==1 else PP_ALIGN.LEFT
                        p.line_spacing=Pt(15)
                        run(p,value[1],12,color='364E60')
                else:
                    p.line_spacing=Pt(22)
            else:
                p.line_spacing=Pt(24)
                run(p,value,16,True)
def make_fixture(destination):
    deck=Presentation()
    deck.slide_width,deck.slide_height=Pt(960),Pt(540)
    row_table(
        title(deck,'Weekly delivery snapshot','Three service areas · 7–13 December · Demonstration data',1),
        ('Service area','Delivered','Field observation'),
        (
            (('North intake','ស្ថានីយខាងជើង'),('24,600 L','98% of plan'),('Pump inspection complete','No further action this week')),
            (('East market','ផ្សារខាងកើត'),('18,200 L','91% of plan'),('Repair required','ត្រូវការជួសជុល')),
            (('South depot','ស្ថានីយខាងត្បូង'),('31,300 L','104% of plan'),('Evening route added','Review distribution on Monday')),
        ),
    )
    row_table(
        title(deck,'Next-week service priorities','Scheduled work · Owners and targets · Demonstration data',2),
        ('Activity','Target','Responsible team'),
        (
            (('Replace east valve','ប្តូរវ៉ាល់'),('Tuesday','09:00'),('Field maintenance','Bring spare seal and valve')),
            (('Check north intake','ពិនិត្យស្ថានីយ'),('Thursday','08:30'),('Water quality','Collect upstream and outlet samples')),
            (('Review route coverage','ពិនិត្យផ្លូវចែកចាយ'),('Friday','14:00'),('Dispatch and logistics','Confirm two volunteers')),
        ),
    )

    destination.parent.mkdir(parents=True,exist_ok=True)
    deck.save(destination)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    make_fixture(parser.parse_args().output)
