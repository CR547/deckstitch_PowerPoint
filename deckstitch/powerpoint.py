"""Translate layout primitives to native, independently editable PowerPoint objects."""

from io import BytesIO

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Pt

from .canvas import HEIGHT, WIDTH, Picture, Text

UNIT = 9525  # EMU per pixel at 96 dpi


def unit(px):
    return Emu(round(px * UNIT))


def rgb(hex_color):
    return RGBColor.from_string(hex_color[1:].upper())


def draw_text(shapes, element, family):
    height = len(element.lines) * element.leading
    box = shapes.add_textbox(unit(element.x), unit(element.y), unit(element.width), unit(height))
    box.name = element.name
    frame = box.text_frame
    frame.auto_size = MSO_AUTO_SIZE.NONE
    frame.word_wrap = False
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = Emu(0)
    for index, line in enumerate(element.lines):
        para = frame.add_paragraph() if index else frame.paragraphs[0]
        para.alignment = PP_ALIGN.LEFT
        para.space_before = para.space_after = Pt(0)
        para.line_spacing = unit(element.leading)
        run = para.add_run()
        run.text = line
        run.font.color.rgb = rgb(element.color)
        run.font.bold = element.bold
        run.font.size = unit(element.size)
        run.font.name = family
        # python-pptx sets the Latin face. PowerPoint looks for a separate East Asian face.
        east_asian = OxmlElement("a:ea")
        east_asian.set("typeface", family)
        run._r.get_or_add_rPr().append(east_asian)


def draw_geometry(shapes, element):
    if element.kind == "polygon":
        builder = shapes.build_freeform(*element.points[0], scale=UNIT)
        builder.add_line_segments(element.points[1:])
        obj = builder.convert_to_shape()
    else:
        kind = MSO_SHAPE.OVAL if element.kind == "ellipse" else MSO_SHAPE.RECTANGLE
        obj = shapes.add_shape(kind, *(unit(v) for v in element.points))
    obj.fill.solid()
    obj.fill.fore_color.rgb = rgb(element.color)
    obj.line.fill.background()
    obj.shadow.inherit = False


def powerpoint(canvases) -> bytes:
    deck = Presentation()
    deck.slide_width = unit(WIDTH)
    deck.slide_height = unit(HEIGHT)
    deck.core_properties.title = canvases[0].title
    deck.core_properties.author = ""
    deck.core_properties.comments = ""
    for page in canvases:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = rgb(page.background)
        for element in page.elements:
            if isinstance(element, Text):
                draw_text(slide.shapes, element, page.font)
            elif isinstance(element, Picture):
                picture = slide.shapes.add_picture(
                    BytesIO(element.photo.data), *(unit(v) for v in element.frame)
                )
                picture._element.nvPicPr.cNvPr.set("descr", element.alt)
                picture.name = "配图"
            else:
                draw_geometry(slide.shapes, element)
        if page.notes:
            slide.notes_slide.notes_text_frame.text = page.notes
    stream = BytesIO()
    deck.save(stream)
    return stream.getvalue()
