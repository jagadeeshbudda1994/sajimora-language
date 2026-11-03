import os
import re
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.pdfgen import canvas

class FinalAuditNumberedCanvas(canvas.Canvas):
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
            self.drawString(54, 760, "SAJIMORA IP AUDIT & SECTION 3(k) DISCLOSURE MEMORANDUM")
            self.setFont("Helvetica", 8)
            self.drawRightString(612 - 54, 760, "TECHNICAL & LEGAL PATENT AUDIT - INDIA")
            self.setStrokeColor(colors.HexColor("#bbbbbb"))
            self.setLineWidth(0.5)
            self.line(54, 752, 612 - 54, 752)
            
        # Footer
        self.setStrokeColor(colors.HexColor("#bbbbbb"))
        self.setLineWidth(0.5)
        self.line(54, 38, 612 - 54, 38)
        self.setFont("Helvetica", 8)
        self.drawString(54, 26, "CONFIDENTIAL - TECHNICAL PATENT AUDIT - PREPARED FOR APPLICANT & AGENT REVIEW")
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
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#0b3c61'),
        spaceAfter=6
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
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor('#222222'),
        spaceAfter=4
    )
    bullet_style = ParagraphStyle(
        'Bullet',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=11.5,
        textColor=colors.HexColor('#222222'),
        leftIndent=14,
        spaceAfter=3
    )
    table_cell = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7,
        leading=9.5,
        textColor=colors.HexColor('#222222')
    )
    table_header = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=colors.white
    )

    story = []
    in_table = False
    table_rows = []

    for line in lines:
        raw = line.strip()

        # Handle Tables
        if raw.startswith('|') and raw.endswith('|'):
            cells = [c.strip() for c in raw[1:-1].split('|')]
            if all(set(c).issubset({'-', ':', ' '}) for c in cells):
                continue
            table_rows.append(cells)
            in_table = True
            continue
        else:
            if in_table and table_rows:
                data = []
                for r_idx, r in enumerate(table_rows):
                    row_data = []
                    for c_idx, c in enumerate(r):
                        style = table_header if r_idx == 0 else table_cell
                        row_data.append(Paragraph(clean_inline_md(c), style))
                    data.append(row_data)

                first_header = table_rows[0][0].lower() if table_rows else ''
                if 'area' in first_header and len(data[0]) == 3:
                    col_widths = [105, 115, 284]
                elif 'dimension' in first_header and len(data[0]) == 4:
                    col_widths = [85, 130, 145, 144]
                elif 'prior art' in first_header and len(data[0]) == 4:
                    col_widths = [105, 110, 105, 184]
                elif 'statutory document' in first_header and len(data[0]) == 4:
                    col_widths = [105, 85, 110, 204]
                else:
                    col_w = 504 / len(data[0]) if data else 100
                    col_widths = [col_w] * len(data[0])

                t = Table(data, colWidths=col_widths, repeatRows=1)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0b3c61')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f8fa')]),
                    ('TOPPADDING', (0, 0), (-1, -1), 3),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                    ('LEFTPADDING', (0, 0), (-1, -1), 4),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                ]))
                story.append(t)
                story.append(Spacer(1, 6))
                table_rows = []
                in_table = False

        if not raw:
            story.append(Spacer(1, 4))
            continue

        if raw.startswith('# '):
            story.append(Paragraph(clean_inline_md(raw[2:]), title_style))
            story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#0b3c61'), spaceBefore=2, spaceAfter=6))
        elif raw.startswith('## '):
            story.append(Paragraph(clean_inline_md(raw[3:]), h1_style))
        elif raw.startswith('### '):
            story.append(Paragraph(clean_inline_md(raw[4:]), h2_style))
        elif raw.startswith('---'):
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#bbbbbb'), spaceBefore=5, spaceAfter=5))
        elif raw.startswith('- [x] ') or raw.startswith('- [ ] '):
            mark = "☑" if raw.startswith('- [x] ') else "☐"
            story.append(Paragraph(f"<b>{mark}</b> {clean_inline_md(raw[6:])}", bullet_style))
        elif raw.startswith('- ') or raw.startswith('* '):
            story.append(Paragraph(f"• {clean_inline_md(raw[2:])}", bullet_style))
        elif re.match(r'^\d+\.\s', raw):
            m = re.match(r'^(\d+\.)\s+(.+)$', raw)
            story.append(Paragraph(f"<b>{m.group(1)}</b> {clean_inline_md(m.group(2))}", bullet_style))
        elif raw.startswith('> '):
            story.append(Paragraph(f"<i>{clean_inline_md(raw[2:])}</i>", bullet_style))
        else:
            story.append(Paragraph(clean_inline_md(raw), body_style))

    doc.build(story, canvasmaker=FinalAuditNumberedCanvas)
    print(f"Generated PDF: {pdf_path}")

if __name__ == '__main__':
    md = "patent_deliverables/Sajimora_Patent_Audit_Memorandum_Final.md"
    pdf = "patent_deliverables/Sajimora_Patent_Audit_Memorandum_Final.pdf"
    build_pdf(md, pdf)
