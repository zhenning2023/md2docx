from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / 'templates' / 'reference.docx'


BODY_LATIN = 'Times New Roman'
BODY_CJK = '宋体'
TITLE_CJK = '黑体'
META_CJK = '仿宋'
QUOTE_CJK = '楷体'
CODE_LATIN = 'Consolas'
CODE_CJK = '等线'


def main() -> int:
    pandoc = shutil.which('pandoc')
    if pandoc is None:
        raise SystemExit('Pandoc is required to generate reference.docx')

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    default_doc = subprocess.run(
        [pandoc, '--print-default-data-file', 'reference.docx'],
        check=True,
        capture_output=True,
    ).stdout
    OUTPUT_PATH.write_bytes(default_doc)

    document = Document(str(OUTPUT_PATH))
    section = document.sections[0]
    section.start_type = WD_SECTION_START.NEW_PAGE
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.3)
    section.right_margin = Cm(2.3)
    section.header_distance = Cm(1.2)
    section.footer_distance = Cm(1.2)
    _force_single_column(section)
    _configure_footer_with_page_number(section)

    normal = _ensure_style(document, 'Normal')
    _set_paragraph_style(normal, latin=BODY_LATIN, east_asia=BODY_CJK, size=10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.25, first_line_indent=Pt(21), space_before=Pt(0), space_after=Pt(0))

    body_text = _ensure_style(document, 'Body Text', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(body_text, latin=BODY_LATIN, east_asia=BODY_CJK, size=10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.25, first_line_indent=Pt(21))

    first_paragraph = _ensure_style(document, 'First Paragraph', WD_STYLE_TYPE.PARAGRAPH, base='Body Text')
    _set_paragraph_style(first_paragraph, latin=BODY_LATIN, east_asia=BODY_CJK, size=10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.25, first_line_indent=Pt(0), space_before=Pt(0), space_after=Pt(3))

    compact = _ensure_style(document, 'Compact', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(compact, latin=BODY_LATIN, east_asia=BODY_CJK, size=9.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.1, first_line_indent=Pt(0))

    title = _ensure_style(document, 'Title')
    _set_paragraph_style(title, latin='Cambria', east_asia=TITLE_CJK, size=18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(6), space_after=Pt(12))

    subtitle = _ensure_style(document, 'Subtitle', WD_STYLE_TYPE.PARAGRAPH, base='Title')
    _set_paragraph_style(subtitle, latin='Calibri', east_asia=META_CJK, size=10.5, italic=False, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_after=Pt(6))

    author = _ensure_style(document, 'Author', WD_STYLE_TYPE.PARAGRAPH, base='Subtitle')
    _set_paragraph_style(author, latin='Calibri', east_asia=META_CJK, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_after=Pt(3))

    date = _ensure_style(document, 'Date', WD_STYLE_TYPE.PARAGRAPH, base='Author')
    _set_paragraph_style(date, latin='Calibri', east_asia=META_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_after=Pt(6))

    abstract = _ensure_style(document, 'Abstract', WD_STYLE_TYPE.PARAGRAPH, base='Body Text')
    _set_paragraph_style(abstract, latin=BODY_LATIN, east_asia=BODY_CJK, size=9.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.2, first_line_indent=Pt(0), left_indent=Pt(0), right_indent=Pt(0), space_before=Pt(3), space_after=Pt(3))

    english_abstract = _ensure_style(document, 'English Abstract', WD_STYLE_TYPE.PARAGRAPH, base='Abstract')
    _set_paragraph_style(english_abstract, latin=BODY_LATIN, east_asia=BODY_CJK, size=9.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.15, first_line_indent=Pt(0), left_indent=Pt(0), right_indent=Pt(0), space_before=Pt(2), space_after=Pt(3))

    keyword_line = _ensure_style(document, 'Keyword Line', WD_STYLE_TYPE.PARAGRAPH, base='Abstract')
    _set_paragraph_style(keyword_line, latin=BODY_LATIN, east_asia=BODY_CJK, size=9.5, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.1, first_line_indent=Pt(0), space_before=Pt(0), space_after=Pt(6))

    english_keyword_line = _ensure_style(document, 'English Keyword Line', WD_STYLE_TYPE.PARAGRAPH, base='English Abstract')
    _set_paragraph_style(english_keyword_line, latin=BODY_LATIN, east_asia=BODY_CJK, size=9.5, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.1, first_line_indent=Pt(0), space_before=Pt(0), space_after=Pt(6))

    heading1 = _ensure_style(document, 'Heading 1', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(heading1, latin='Cambria', east_asia=TITLE_CJK, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.1, first_line_indent=Pt(0), space_before=Pt(10), space_after=Pt(4))

    heading2 = _ensure_style(document, 'Heading 2', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(heading2, latin='Cambria', east_asia=TITLE_CJK, size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.1, first_line_indent=Pt(0), space_before=Pt(8), space_after=Pt(3))

    heading3 = _ensure_style(document, 'Heading 3', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(heading3, latin=BODY_LATIN, east_asia=BODY_CJK, size=10.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.1, first_line_indent=Pt(0), space_before=Pt(6), space_after=Pt(2))

    block_text = _ensure_style(document, 'Block Text', WD_STYLE_TYPE.PARAGRAPH, base='Body Text')
    _set_paragraph_style(block_text, latin='Georgia', east_asia=QUOTE_CJK, size=9.5, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.2, first_line_indent=Pt(0), left_indent=Cm(0.74), right_indent=Cm(0.74), space_before=Pt(4), space_after=Pt(4))

    caption = _ensure_style(document, 'Caption')
    _set_paragraph_style(caption, latin='Calibri', east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(3), space_after=Pt(6))

    image_caption = _ensure_style(document, 'Image Caption', WD_STYLE_TYPE.PARAGRAPH, base='Caption')
    _set_paragraph_style(image_caption, latin='Calibri', east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(3), space_after=Pt(6))

    table_caption = _ensure_style(document, 'Table Caption', WD_STYLE_TYPE.PARAGRAPH, base='Caption')
    _set_paragraph_style(table_caption, latin='Calibri', east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(6), space_after=Pt(3))

    figure = _ensure_style(document, 'Figure', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(figure, latin='Calibri', east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(6), space_after=Pt(3))

    captioned_figure = _ensure_style(document, 'Captioned Figure', WD_STYLE_TYPE.PARAGRAPH, base='Figure')
    _set_paragraph_style(captioned_figure, latin='Calibri', east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(6), space_after=Pt(6))

    bibliography = _ensure_style(document, 'Bibliography')
    _set_paragraph_style(bibliography, latin=BODY_LATIN, east_asia=BODY_CJK, size=9.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.15, first_line_indent=Pt(0), hanging_indent=Pt(21), space_before=Pt(0), space_after=Pt(2))

    author_line = _ensure_style(document, 'Author Line', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(author_line, latin='Calibri', east_asia=META_CJK, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(3), space_after=Pt(2))

    affiliation_line = _ensure_style(document, 'Affiliation Line', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(affiliation_line, latin=BODY_LATIN, east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(0), space_after=Pt(2))

    fund_note = _ensure_style(document, 'Fund Note', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(fund_note, latin=BODY_LATIN, east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.1, first_line_indent=Pt(0), space_before=Pt(0), space_after=Pt(2))

    footnote_text = _ensure_style(document, 'Footnote Text')
    _set_paragraph_style(footnote_text, latin='Calibri', east_asia=BODY_CJK, size=8, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line_spacing=1.0, first_line_indent=Pt(0))

    toc_heading = _ensure_style(document, 'TOC Heading', WD_STYLE_TYPE.PARAGRAPH, base='Heading 1')
    _set_paragraph_style(toc_heading, latin='Cambria', east_asia=TITLE_CJK, size=12, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.1, first_line_indent=Pt(0), space_before=Pt(10), space_after=Pt(4))

    source_code = _ensure_style(document, 'Source Code', WD_STYLE_TYPE.PARAGRAPH, base='Normal')
    _set_paragraph_style(source_code, latin=CODE_LATIN, east_asia=CODE_CJK, size=8.5, align=WD_ALIGN_PARAGRAPH.LEFT, line_spacing=1.05, first_line_indent=Pt(0), left_indent=Cm(0.5), right_indent=Cm(0.2), space_before=Pt(4), space_after=Pt(4))

    verbatim_char = _ensure_style(document, 'Verbatim Char')
    _set_font(verbatim_char, latin=CODE_LATIN, east_asia=CODE_CJK, size=8.5)

    hyperlink = _ensure_style(document, 'Hyperlink')
    _set_font(hyperlink, latin='Calibri', east_asia='等线', size=9.5, color=RGBColor(5, 99, 193))

    table_style = _ensure_style(document, 'Table', WD_STYLE_TYPE.TABLE)
    _set_font(table_style, latin='Calibri', east_asia=BODY_CJK, size=9)

    table_body = _ensure_style(document, 'Table Body', WD_STYLE_TYPE.PARAGRAPH, base='Compact')
    _set_paragraph_style(table_body, latin='Calibri', east_asia=BODY_CJK, size=9, align=WD_ALIGN_PARAGRAPH.CENTER, line_spacing=1.0, first_line_indent=Pt(0), space_before=Pt(0), space_after=Pt(0))

    document.save(str(OUTPUT_PATH))
    print(OUTPUT_PATH)
    return 0


def _force_single_column(section) -> None:
    sect_pr = section._sectPr
    cols = sect_pr.xpath('./w:cols')
    if cols:
        cols_el = cols[0]
    else:
        cols_el = OxmlElement('w:cols')
        sect_pr.append(cols_el)
    cols_el.set(qn('w:num'), '1')
    cols_el.set(qn('w:space'), '720')


def _configure_footer_with_page_number(section) -> None:
    footer = section.footer
    paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.font.name = 'Calibri'
    run.font.size = Pt(9)
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn('w:ascii'), 'Calibri')
    rfonts.set(qn('w:hAnsi'), 'Calibri')
    rfonts.set(qn('w:eastAsia'), '宋体')

    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGE '
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    fld_text = OxmlElement('w:t')
    fld_text.text = '1'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')

    run._element.append(fld_begin)
    run._element.append(instr)
    run._element.append(fld_sep)
    run._element.append(fld_text)
    run._element.append(fld_end)


def _find_style(document: Document, style_name: str):
    for style in document.styles:
        if style.name == style_name or style.style_id == style_name.replace(' ', ''):
            return style
    raise KeyError(style_name)


def _ensure_style(document: Document, style_name: str, style_type: WD_STYLE_TYPE | None = None, base: str | None = None):
    try:
        style = _find_style(document, style_name)
    except KeyError:
        if style_type is None:
            raise
        style = document.styles.add_style(style_name, style_type)
    if base is not None:
        try:
            style.base_style = _find_style(document, base)
        except KeyError:
            pass
    return style


def _set_paragraph_style(style, *, latin: str, east_asia: str, size: float, bold: bool | None = None, italic: bool | None = None, color: RGBColor | None = None, align=None, line_spacing: float | None = None, first_line_indent=None, hanging_indent=None, left_indent=None, right_indent=None, space_before=None, space_after=None) -> None:
    _set_font(style, latin=latin, east_asia=east_asia, size=size, bold=bold, italic=italic, color=color)
    paragraph_format = style.paragraph_format
    if align is not None:
        paragraph_format.alignment = align
    if line_spacing is not None:
        paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
        paragraph_format.line_spacing = line_spacing
    if first_line_indent is not None:
        paragraph_format.first_line_indent = first_line_indent
    if hanging_indent is not None:
        paragraph_format.first_line_indent = -hanging_indent
    if left_indent is not None:
        paragraph_format.left_indent = left_indent
    if right_indent is not None:
        paragraph_format.right_indent = right_indent
    if space_before is not None:
        paragraph_format.space_before = space_before
    if space_after is not None:
        paragraph_format.space_after = space_after


def _set_font(style, *, latin: str, east_asia: str, size: float, bold: bool | None = None, italic: bool | None = None, color: RGBColor | None = None) -> None:
    font = style.font
    font.name = latin
    font.size = Pt(size)
    if bold is not None:
        font.bold = bold
    if italic is not None:
        font.italic = italic
    if color is not None:
        font.color.rgb = color

    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn('w:ascii'), latin)
    rfonts.set(qn('w:hAnsi'), latin)
    rfonts.set(qn('w:eastAsia'), east_asia)


if __name__ == '__main__':
    raise SystemExit(main())
