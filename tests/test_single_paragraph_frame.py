"""A simple editable text frame uses the full Office line box, not cap height."""
from pathlib import Path
import subprocess
import sys

import pytest
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Pt

from pptx_typst.engine import compile_document
from pptx_typst.typst_to_pptx import convert


def test_single_paragraph_frame_respects_first_baseline_and_vertical_anchors(tmp_path: Path):
    pymupdf=pytest.importorskip("pymupdf")
    source=tmp_path/"office.pptx"
    deck=Presentation()
    deck.slide_width,deck.slide_height=Pt(720),Pt(450)
    slide=deck.slides.add_slide(deck.slide_layouts[6])
    names=["Top heading","Middle heading","Bottom heading"]
    anchors=[MSO_ANCHOR.TOP,MSO_ANCHOR.MIDDLE,MSO_ANCHOR.BOTTOM]
    font_size=24
    y,height,margin=30,270,6
    for i,(name,anchor) in enumerate(zip(names,anchors)):
        box=slide.shapes.add_textbox(Pt(20+i*220),Pt(y),Pt(200),Pt(height))
        tf=box.text_frame
        tf.margin_top=tf.margin_bottom=Pt(margin)
        tf.vertical_anchor=anchor
        tf.word_wrap=False
        run=tf.paragraphs[0].add_run()
        run.text=name
        run.font.name="Libertinus Serif"
        run.font.size=Pt(font_size)
    deck.save(source)

    project=tmp_path/"project"
    subprocess.run(
        [sys.executable,"-m","pptx_typst.pptx_to_typst",str(source),"--output",str(project),"--reconstruct"],
        check=True,capture_output=True,text=True,timeout=120,
    )
    main=project/"main.typ"
    pdf=project/"preview.pdf"
    compile_document(main,pdf)
    with pymupdf.open(pdf) as doc:
        baselines={span["text"].strip():span["origin"][1] for block in doc[0].get_text("dict")["blocks"]
                   for line in block.get("lines",[]) for span in line["spans"]}
    assert baselines["Top heading"]==pytest.approx(y+margin+font_size,abs=.05)
    assert baselines["Middle heading"]==pytest.approx(y+height/2+.4*font_size,abs=.05)
    assert baselines["Bottom heading"]==pytest.approx(y+height-margin-.2*font_size,abs=.05)

    output=tmp_path/"roundtrip.pptx"
    assert convert(main,output)["text_boxes"]==3
    frames=[shape.text_frame for shape in Presentation(output).slides[0].shapes if shape.has_text_frame]
    assert [tf.text for tf in frames]==names
    assert [tf.vertical_anchor for tf in frames]==anchors
