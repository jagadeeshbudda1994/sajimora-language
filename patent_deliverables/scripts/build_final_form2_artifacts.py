import os
import re
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.pdfgen import canvas
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

class FinalForm2NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#333333"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 760, "FORM 2 - PROVISIONAL SPECIFICATION (RULE 13) - PATENT APPLICATION")
            self.setFont("Helvetica", 8)
            self.drawRightString(612 - 54, 760, "THE PATENTS ACT, 1970 - INDIA")
            self.setStrokeColor(colors.HexColor("#bbbbbb"))
            self.setLineWidth(0.5)
            self.line(54, 752, 612 - 54, 752)
            
        # Footer
        self.setStrokeColor(colors.HexColor("#bbbbbb"))
        self.setLineWidth(0.5)
        self.line(54, 38, 612 - 54, 38)
        self.setFont("Helvetica", 8)
        self.drawString(54, 26, "FORM 2 | INDIAN PATENT APPLICATION - PROVISIONAL SPECIFICATION (CONFIDENTIAL)")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(612 - 54, 26, page_str)
        self.restoreState()

def clean_inline_md(text):
    t = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    t = re.sub(r'\*\*\*(.+?)\*\*\*', r'<b><i>\1</i></b>', t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'\*(.+?)\*', r'<i>\1</i>', t)
    t = re.sub(r'`(.+?)`', r'<font face="Courier" color="#880000">\1</font>', t)
    return t

def build_pdf(md_path, pdf_path):
    if not os.path.exists(md_path):
        print(f"File not found: {md_path}")
        return

    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=48,
        bottomMargin=48
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=15,
        leading=19,
        alignment=1, # Center
        textColor=colors.HexColor('#0b3c61'),
        spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        alignment=1, # Center
        textColor=colors.HexColor('#333333'),
        spaceAfter=4
    )
    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=colors.HexColor('#0b3c61'),
        spaceBefore=11,
        spaceAfter=4,
        keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#1f497d'),
        spaceBefore=8,
        spaceAfter=3,
        keepWithNext=True
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#222222'),
        spaceAfter=4
    )
    bullet_style = ParagraphStyle(
        'Bullet',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#222222'),
        leftIndent=14,
        spaceAfter=3
    )

    story = []

    for line in lines:
        raw = line.strip()

        if not raw:
            story.append(Spacer(1, 4))
            continue

        if raw == '# FORM 2':
            story.append(Paragraph("<b>FORM 2</b>", title_style))
        elif raw.startswith('### THE PATENTS ACT'):
            story.append(Paragraph("<b>THE PATENTS ACT, 1970 (39 OF 1970) &amp; THE PATENTS RULES, 2003</b>", subtitle_style))
        elif raw == '## PROVISIONAL SPECIFICATION':
            story.append(Spacer(1, 4))
            story.append(Paragraph("<b>PROVISIONAL SPECIFICATION</b>", title_style))
        elif raw.startswith('*(See section 10 and rule 13)*'):
            story.append(Paragraph("<i>(See section 10 and rule 13)</i>", subtitle_style))
            story.append(Spacer(1, 4))
        elif raw.startswith('### '):
            story.append(Paragraph(clean_inline_md(raw[4:]), h1_style))
        elif raw.startswith('#### '):
            story.append(Paragraph(clean_inline_md(raw[5:]), h2_style))
        elif raw.startswith('---'):
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#bbbbbb'), spaceBefore=5, spaceAfter=5))
        elif raw.startswith('- ') or raw.startswith('* '):
            story.append(Paragraph(f"• {clean_inline_md(raw[2:])}", bullet_style))
        elif re.match(r'^\d+\.\s', raw):
            m = re.match(r'^(\d+\.)\s+(.+)$', raw)
            story.append(Paragraph(f"<b>{m.group(1)}</b> {clean_inline_md(m.group(2))}", bullet_style))
        elif raw.startswith('> '):
            story.append(Paragraph(f"<i>{clean_inline_md(raw[2:])}</i>", bullet_style))
        else:
            story.append(Paragraph(clean_inline_md(raw), body_style))

    doc.build(story, canvasmaker=FinalForm2NumberedCanvas)
    print(f"Generated PDF: {pdf_path}")

def build_docx(md_path, docx_path):
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = docx.Document()

    # Page setup - 1 inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)

    for line in lines:
        raw = line.strip()

        if not raw:
            continue

        if raw == '# FORM 2':
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run('FORM 2')
            run.bold = True
            run.font.size = Pt(16)
            run.font.color.rgb = RGBColor(11, 60, 97)
        elif raw.startswith('### THE PATENTS ACT'):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run('THE PATENTS ACT, 1970 (39 OF 1970) & THE PATENTS RULES, 2003')
            run.bold = True
            run.font.size = Pt(11)
        elif raw == '## PROVISIONAL SPECIFICATION':
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run('PROVISIONAL SPECIFICATION')
            run.bold = True
            run.font.size = Pt(14)
            run.font.color.rgb = RGBColor(11, 60, 97)
        elif raw.startswith('*(See section 10 and rule 13)*'):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run('(See section 10 and rule 13)')
            run.italic = True
            run.font.size = Pt(10)
        elif raw.startswith('### '):
            p = doc.add_paragraph()
            run = p.add_run(raw[4:])
            run.bold = True
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(11, 60, 97)
        elif raw.startswith('#### '):
            p = doc.add_paragraph()
            run = p.add_run(raw[5:])
            run.bold = True
            run.font.size = Pt(10.5)
            run.font.color.rgb = RGBColor(31, 73, 125)
        elif raw.startswith('---'):
            continue
        elif raw.startswith('- ') or raw.startswith('* '):
            doc.add_paragraph(raw[2:], style='List Bullet')
        elif re.match(r'^\d+\.\s', raw):
            doc.add_paragraph(raw, style='List Number')
        else:
            p = doc.add_paragraph(raw)
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(4)

    doc.save(docx_path)
    print(f"Generated DOCX: {docx_path}")

if __name__ == '__main__':
    md = "patent_deliverables/Sajimora_Form_2_Provisional_Specification_Final_Draft.md"
    pdf = "patent_deliverables/Sajimora_Form_2_Provisional_Specification_Final_Draft.pdf"
    doc_out = "patent_deliverables/Sajimora_Form_2_Editable_Source.docx"
    build_pdf(md, pdf)
    build_docx(md, doc_out)
