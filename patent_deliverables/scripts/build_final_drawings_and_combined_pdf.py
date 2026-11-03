import os
import pypdf
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from PIL import Image as PILImage

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class Rule15DrawingCanvas(canvas.Canvas):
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
            self.draw_rule15_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_rule15_decorations(self, page_count):
        self.saveState()
        # Rule 15 standards on A4: 595.27 x 841.89 points
        # Margins: Top >= 4cm (113 pt), Left >= 4cm (113 pt), Bottom >= 3cm (85 pt), Right >= 3cm (85 pt)
        
        # Top Header (y = 802)
        self.setFont('Helvetica-Bold', 9)
        self.setFillColor(colors.HexColor('#111111'))
        self.drawString(113, 802, 'APPLICANT: BUDDA JAGADEESH')
        sheet_text = f'TOTAL SHEETS: {page_count}   |   SHEET NO.: {self._pageNumber}'
        self.drawRightString(595 - 85, 802, sheet_text)
        
        # Top Rule 15 boundary line (y = 794)
        self.setStrokeColor(colors.HexColor('#777777'))
        self.setLineWidth(0.6)
        self.line(113, 794, 595 - 85, 794)

        # Bottom Rule 15 boundary line (y = 62)
        self.setStrokeColor(colors.HexColor('#777777'))
        self.setLineWidth(0.6)
        self.line(113, 62, 595 - 85, 62)

        # Bottom Row 1 (y = 48) - High clearance, zero horizontal overlap
        self.setFont('Helvetica', 8)
        self.setFillColor(colors.HexColor('#444444'))
        self.drawString(113, 48, 'INDIAN PATENT APPLICATION — PROVISIONAL SPECIFICATION')
        self.setFont('Helvetica-Bold', 8)
        self.setFillColor(colors.HexColor('#222222'))
        self.drawRightString(595 - 85, 48, f'SHEET NO. {self._pageNumber} OF {page_count}')

        # Bottom Row 2 (y = 35) - Distinct applicant execution line
        self.setFont('Helvetica', 7.5)
        self.setFillColor(colors.HexColor('#666666'))
        self.drawString(113, 35, 'RULE 15 DRAWINGS')
        self.setFont('Helvetica-Bold', 8)
        self.setFillColor(colors.HexColor('#111111'))
        self.drawRightString(595 - 85, 35, 'BUDDA JAGADEESH (APPLICANT / INVENTOR)')

        self.restoreState()

def build_drawings_pdf():
    output_pdf = os.path.join(DELIV_DIR, 'Sajimora_Comprehensive_Patent_Drawings_Final.pdf')
    
    figures = [
        ('fig_lifecycle.png', 'FIGURE 1: HIGH-LEVEL ARCHITECTURAL BLOCK DIAGRAM & PHASED LIFECYCLE'),
        ('fig_before_after.png', 'FIGURE 2: ARCHITECTURAL COMPARISON: MONOLITHIC HEAP EXHAUSTION VS. PERSISTENT QUERY PATH'),
        ('fig_retention.png', 'FIGURE 3: COMPILER-STATE OBJECT GRAPH LIFECYCLE, RETENTION PATHS, AND SEVERING MECHANISM'),
        ('fig_flow.png', 'FIGURE 4: CLOSED-LOOP MATHEMATICAL OBLIGATION CONSERVATION GATE PROCESS FLOWCHART'),
        ('fig5_multiquery.png', 'FIGURE 5: MULTI-QUERY PARALLEL WORKER THROUGHPUT & WALL-CLOCK LATENCY REDUCTION'),
        ('fig6_memory.png', 'FIGURE 6: COMPARATIVE PROCESS MEMORY PROFILES (FATAL HEAP EXHAUSTION VS. CONTROLLED PERSISTENCE)')
    ]

    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=A4,
        leftMargin=113,
        rightMargin=85,
        topMargin=55,
        bottomMargin=72
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'FigTitle',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        alignment=1,
        textColor=colors.HexColor('#0b3c61'),
        spaceAfter=8
    )

    story = []
    # Printable area: width = 595 - 113 - 85 = 397 pt. Height available = 841 - 55 - 72 = 714 pt.
    # Title takes ~22 pt, spacer 4 pt -> safe image height is up to 645 pt.
    max_w = 397
    max_h = 645

    for i, (fn, caption) in enumerate(figures):
        img_path = os.path.join(DELIV_DIR, fn)
        story.append(Paragraph(caption, title_style))
        story.append(Spacer(1, 4))

        pim = PILImage.open(img_path)
        w, h = pim.size
        aspect = h / w

        target_w = max_w
        target_h = target_w * aspect

        if target_h > max_h:
            target_h = max_h
            target_w = target_h / aspect

        story.append(RLImage(img_path, width=target_w, height=target_h))
        if i < len(figures) - 1:
            story.append(PageBreak())

    doc.build(story, canvasmaker=Rule15DrawingCanvas)
    print(f"Successfully generated Rule 15 Drawings PDF: {output_pdf}")
    return output_pdf

def build_combined_filing_pdf(spec_pdf, drawings_pdf, output_pdf):
    writer = pypdf.PdfWriter()

    spec_reader = pypdf.PdfReader(spec_pdf)
    for page in spec_reader.pages:
        writer.add_page(page)

    drawings_reader = pypdf.PdfReader(drawings_pdf)
    for page in drawings_reader.pages:
        writer.add_page(page)

    with open(output_pdf, 'wb') as f:
        writer.write(f)

    print(f"Successfully generated Consolidated Form 2 with Drawings PDF: {output_pdf} ({len(writer.pages)} total pages)")

if __name__ == '__main__':
    drawings_pdf = build_drawings_pdf()
    spec_pdf = os.path.join(DELIV_DIR, 'Sajimora_Comprehensive_Provisional_Specification_Revision.pdf')
    combined_pdf = os.path.join(DELIV_DIR, 'Sajimora_Comprehensive_Form2_With_Drawings_Final.pdf')
    build_combined_filing_pdf(spec_pdf, drawings_pdf, combined_pdf)
