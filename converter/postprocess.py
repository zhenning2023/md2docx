from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


FIGURE_CAPTION_RE = re.compile(r'^图\s*\d+')
TABLE_CAPTION_RE = re.compile(r'^表\s*\d+')
REFERENCE_ITEM_RE = re.compile(r'^\[\d+\]')
HEADING_STYLE_NAMES = {'Heading 1', 'Heading 2', 'Heading 3'}


class JournalPostProcessor:
    def process(self, docx_path: Path, metadata: dict[str, str] | None = None) -> None:
        document = Document(str(docx_path))
        mode: str | None = None
        first_nonempty_paragraph = True
        first_zh_abstract = True
        first_en_abstract = True
        title_paragraph = None
        paragraphs_to_delete: list = []

        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue

            if first_nonempty_paragraph:
                self._apply_style(document, paragraph, 'Title')
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                title_paragraph = paragraph
                first_nonempty_paragraph = False
                continue

            style_name = paragraph.style.name if paragraph.style is not None else ''
            if style_name in HEADING_STYLE_NAMES:
                new_mode = self._update_mode_from_heading(text)
                if new_mode in ('zh_abstract', 'en_abstract'):
                    paragraphs_to_delete.append(paragraph)
                mode = new_mode
                continue

            if FIGURE_CAPTION_RE.match(text):
                self._apply_style(document, paragraph, 'Image Caption')
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                mode = None
                continue

            if TABLE_CAPTION_RE.match(text):
                self._apply_style(document, paragraph, 'Table Caption')
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                mode = None
                continue

            if text.startswith('关键词'):
                self._apply_style(document, paragraph, 'Keyword Line')
                mode = None
                continue

            if text.startswith('Keywords'):
                self._apply_style(document, paragraph, 'English Keyword Line')
                mode = None
                continue

            if mode == 'zh_abstract':
                self._apply_style(document, paragraph, 'Abstract')
                if first_zh_abstract:
                    self._prepend_bold_label(paragraph, '摘 要：')
                    first_zh_abstract = False
                continue

            if mode == 'en_abstract':
                self._apply_style(document, paragraph, 'English Abstract')
                if first_en_abstract:
                    self._prepend_bold_label(paragraph, 'Abstract: ')
                    first_en_abstract = False
                continue

            if mode == 'references' and REFERENCE_ITEM_RE.match(text):
                self._apply_style(document, paragraph, 'Bibliography')
                continue

        if metadata and title_paragraph is not None:
            self._insert_metadata_paragraphs(title_paragraph, metadata)

        if metadata and metadata.get('header'):
            self._set_page_header(document, metadata['header'])

        for p in paragraphs_to_delete:
            p._element.getparent().remove(p._element)

        for table in document.tables:
            self._format_table(document, table)

        document.save(str(docx_path))

    @staticmethod
    def _prepend_bold_label(paragraph, label_text: str) -> None:
        p_elem = paragraph._p
        new_r = OxmlElement('w:r')
        rPr = OxmlElement('w:rPr')
        b = OxmlElement('w:b')
        rPr.append(b)
        bCs = OxmlElement('w:bCs')
        rPr.append(bCs)
        new_r.append(rPr)
        t = OxmlElement('w:t')
        t.text = label_text
        t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
        new_r.append(t)
        first_r = p_elem.find(qn('w:r'))
        if first_r is not None:
            p_elem.insert(list(p_elem).index(first_r), new_r)
        else:
            p_elem.append(new_r)

    @staticmethod
    def _build_paragraph_element(style_id: str, text: str):
        p = OxmlElement('w:p')
        pPr = OxmlElement('w:pPr')
        pStyle = OxmlElement('w:pStyle')
        pStyle.set(qn('w:val'), style_id)
        pPr.append(pStyle)
        p.append(pPr)
        if text:
            r = OxmlElement('w:r')
            t = OxmlElement('w:t')
            t.text = text
            t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            r.append(t)
            p.append(r)
        return p

    def _insert_metadata_paragraphs(self, title_paragraph, metadata: dict[str, str]) -> None:
        last_p = title_paragraph._p
        for key, style_id in [
            ('author', 'AuthorLine'),
            ('affiliation', 'AffiliationLine'),
            ('fund', 'FundNote'),
            ('corresponding', 'FundNote'),
        ]:
            value = metadata.get(key, '').strip()
            if value:
                new_p = self._build_paragraph_element(style_id, value)
                last_p.addnext(new_p)
                last_p = new_p

    @staticmethod
    def _set_page_header(document: Document, header_text: str) -> None:
        section = document.sections[0]
        header = section.header
        para = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
        for child in list(para._p):
            para._p.remove(child)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(header_text)
        run.font.size = Pt(9)
        rpr = run._element.get_or_add_rPr()
        rfonts = rpr.get_or_add_rFonts()
        rfonts.set(qn('w:ascii'), 'Calibri')
        rfonts.set(qn('w:hAnsi'), 'Calibri')
        rfonts.set(qn('w:eastAsia'), '宋体')

    @staticmethod
    def _update_mode_from_heading(text: str) -> str | None:
        normalized = text.strip()
        if normalized == '摘要':
            return 'zh_abstract'
        if normalized == 'Abstract':
            return 'en_abstract'
        if normalized == '参考文献':
            return 'references'
        return None

    @staticmethod
    def _apply_style(document: Document, paragraph, style_name: str) -> None:
        try:
            paragraph.style = next(style for style in document.styles if style.name == style_name)
        except StopIteration:
            return

    def _format_table(self, document: Document, table) -> None:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        self._set_table_borders(table)

        for row_index, row in enumerate(table.rows):
            is_header = row_index == 0
            for cell in row.cells:
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    self._apply_style(document, paragraph, 'Table Body')
                    for run in paragraph.runs:
                        run.bold = bool(is_header)
                        if run.font.size is None:
                            run.font.size = Pt(9)

    def _set_table_borders(self, table) -> None:
        for row_index, row in enumerate(table.rows):
            is_first = row_index == 0
            is_last = row_index == len(table.rows) - 1
            for cell in row.cells:
                tc_pr = cell._tc.get_or_add_tcPr()
                tc_borders = tc_pr.first_child_found_in('w:tcBorders')
                if tc_borders is None:
                    tc_borders = OxmlElement('w:tcBorders')
                    tc_pr.append(tc_borders)

                for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
                    element = tc_borders.find(qn(f'w:{edge}'))
                    if element is None:
                        element = OxmlElement(f'w:{edge}')
                        tc_borders.append(element)

                    if edge == 'top' and is_first:
                        self._apply_border(element, val='single', sz='12')
                    elif edge == 'bottom' and (is_first or is_last):
                        self._apply_border(element, val='single', sz='8' if is_first else '12')
                    else:
                        self._apply_border(element, val='nil', sz='0')

    @staticmethod
    def _apply_border(element, *, val: str, sz: str) -> None:
        element.set(qn('w:val'), val)
        element.set(qn('w:sz'), sz)
        element.set(qn('w:space'), '0')
        element.set(qn('w:color'), '000000')
