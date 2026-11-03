import os
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class ComprehensiveNumberedCanvas(canvas.Canvas):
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
        # Rule 14 margins: top/left >= 4cm (113 pt), bottom/right >= 3cm (85 pt)
        if self._pageNumber > 1:
            self.setFont('Helvetica-Bold', 8)
            self.setFillColor(colors.HexColor('#222222'))
            self.drawString(113, 800, 'INDIAN PATENT APPLICATION — COMPREHENSIVE PROVISIONAL SPECIFICATION')
            self.drawRightString(595 - 85, 800, f'PAGE {self._pageNumber} OF {page_count}')
            self.setStrokeColor(colors.HexColor('#999999'))
            self.setLineWidth(0.5)
            self.line(113, 792, 595 - 85, 792)

        self.setStrokeColor(colors.HexColor('#999999'))
        self.setLineWidth(0.5)
        self.line(113, 65, 595 - 85, 65)
        self.setFont('Helvetica', 8)
        self.setFillColor(colors.HexColor('#444444'))
        self.drawString(113, 50, 'APPLICANT: BUDDA JAGADEESH')
        self.drawRightString(595 - 85, 50, 'RESOURCE-BOUNDED SEMANTIC VERIFICATION SYSTEM')
        self.restoreState()

def build_pdf():
    pdf_out = os.path.join(DELIV_DIR, 'Sajimora_Comprehensive_Provisional_Specification_Revision.pdf')
    md_in = os.path.join(DELIV_DIR, 'Sajimora_Comprehensive_Provisional_Specification_Revision.md')

    with open(md_in, 'r', encoding='utf-8') as f:
        md_text = f.read()

    doc = SimpleDocTemplate(
        pdf_out,
        pagesize=A4,
        leftMargin=113,
        rightMargin=85,
        topMargin=60,
        bottomMargin=70
    )

    styles = getSampleStyleSheet()

    form_title_style = ParagraphStyle(
        'FTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        alignment=1,
        textColor=colors.HexColor('#111111'),
        spaceAfter=10
    )

    h1_style = ParagraphStyle(
        'H1Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=14,
        textColor=colors.HexColor('#0b3c61'),
        spaceBefore=11,
        spaceAfter=5,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'H2Custom',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#1b5e20'),
        spaceBefore=9,
        spaceAfter=3,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        textColor=colors.HexColor('#222222'),
        spaceAfter=5
    )

    bullet_style = ParagraphStyle(
        'BulletCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12.5,
        leftIndent=14,
        firstLineIndent=-10,
        textColor=colors.HexColor('#222222'),
        spaceAfter=4
    )

    table_header = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#ffffff')
    )

    table_cell = ParagraphStyle(
        'TC',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11,
        textColor=colors.HexColor('#222222')
    )

    story = []

    # Title & Form 2 Preamble
    story.append(Paragraph(
        "<b>FORM 2</b><br/>"
        "THE PATENTS ACT, 1970 (39 of 1970)<br/>"
        "&amp; THE PATENTS RULES, 2003<br/>"
        "<b>PROVISIONAL SPECIFICATION</b><br/>"
        "(See section 10 and rule 13)",
        form_title_style
    ))
    story.append(Spacer(1, 8))

    # Particulars Table
    p_data = [
        [Paragraph("<b>1. TITLE OF THE INVENTION</b>", table_cell),
         Paragraph("<b>Resource-Bounded Semantic Verification System Using Decoupled Persistent Indexing, Hardware-Cooperative Syntax Streaming, and Autonomous Call-Site Adaptation</b>", table_cell)],
        [Paragraph("<b>2. APPLICANT(S)</b>", table_cell),
         Paragraph("<b>(a) NAME:</b> BUDDA JAGADEESH<br/>"
                   "<b>(b) NATIONALITY:</b> Indian<br/>"
                   "<b>(c) ADDRESS:</b> D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India", table_cell)],
        [Paragraph("<b>3. PREAMBLE TO THE DESCRIPTION</b>", table_cell),
         Paragraph("<b>PROVISIONAL SPECIFICATION:</b><br/>"
                   "The following specification describes the invention.", table_cell)]
    ]
    p_table = Table(p_data, colWidths=[130, 267])
    p_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#333333')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#777777')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f5f5f5')),
    ]))
    story.append(p_table)
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#0b3c61'), spaceBefore=4, spaceAfter=10))

    # Parse sections from markdown
    lines = md_text.split('\n')
    i = 0
    in_preamble_block = True
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        if line.startswith('### 4. FIELD OF THE INVENTION'):
            in_preamble_block = False

        if in_preamble_block:
            i += 1
            continue

        if line.startswith('### 14. DATED AND SIGNED'):
            break

        if line.startswith('### '):
            title = line[4:].strip()
            story.append(Paragraph(title, h1_style))
            i += 1
            continue

        if line.startswith('#### '):
            subtitle = line[5:].strip()
            story.append(Paragraph(subtitle, h2_style))
            i += 1
            continue

        if line.startswith('* **') or line.startswith('- **') or line.startswith('• **'):
            story.append(Paragraph(line[2:].strip(), bullet_style))
            i += 1
            continue

        if line.startswith('* ') or line.startswith('- ') or line.startswith('• '):
            story.append(Paragraph("• " + line[2:].strip(), bullet_style))
            i += 1
            continue

        # Code block
        if line.startswith('```'):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            code_text = "<font face='Courier' size='7.5'>" + "<br/>".join(code_lines) + "</font>"
            c_table = Table([[Paragraph(code_text, table_cell)]], colWidths=[397])
            c_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8f9fa')),
                ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6)
            ]))
            story.append(c_table)
            story.append(Spacer(1, 4))
            i += 1
            continue

        # Regular paragraph
        story.append(Paragraph(line, body_style))
        i += 1

    # Execution Signature Block
    story.append(Spacer(1, 14))
    story.append(KeepTogether([
        HRFlowable(width="100%", thickness=1, color=colors.HexColor('#333333'), spaceBefore=8, spaceAfter=14),
        Paragraph("Dated this ________ day of __________________, 2026.", body_style),
        Spacer(1, 24),
        Paragraph("____________________________________________<br/>"
                  "<b>BUDDA JAGADEESH</b><br/>"
                  "<i>(Applicant &amp; Sole True and First Inventor)</i><br/>"
                  "D.No. 5-17, 6th Ward, Nanduru, Ponnur (VTC), Guntur District, Andhra Pradesh - 522315, India<br/>"
                  "Email: jagadeeshbudda@outlook.com | Mobile: +91 9032527546", body_style)
    ]))

    doc.build(story, canvasmaker=ComprehensiveNumberedCanvas)
    print(f"Successfully generated Revised Comprehensive Specification PDF: {pdf_out}")

if __name__ == '__main__':
    build_pdf()
