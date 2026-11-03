import os
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas
from PIL import Image as PILImage

class DrawingSheetCanvas(canvas.Canvas):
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
            self.draw_sheet_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_sheet_decorations(self, page_count):
        self.saveState()
        # Top Rule 15 header
        self.setFont('Helvetica-Bold', 9)
        self.setFillColor(colors.HexColor('#222222'))
        self.drawString(54, 755, 'APPLICANT: BUDDA JAGADEESH')
        sheet_text = f'TOTAL SHEETS: {page_count}  |  SHEET NO.: {self._pageNumber}'
        self.drawRightString(612 - 54, 755, sheet_text)
        
        self.setStrokeColor(colors.HexColor('#999999'))
        self.setLineWidth(0.5)
        self.line(54, 747, 612 - 54, 747)

        # Bottom signature line
        self.line(54, 50, 612 - 54, 50)
        self.setFont('Helvetica', 8)
        self.drawString(54, 38, 'INDIAN PATENT APPLICATION - PROVISIONAL SPECIFICATION (RULE 15 DRAWINGS)')
        self.setFont('Helvetica-Bold', 8)
        self.drawRightString(612 - 54, 38, 'BUDDA JAGADEESH (APPLICANT / INVENTOR)')
        self.restoreState()

def build_drawings_pdf(output_pdf_path, deliverables_dir):
    figures = [
        ('fig_lifecycle.png', 'FIG. 1: HIGH-LEVEL ARCHITECTURAL BLOCK DIAGRAM & LIFECYCLE'),
        ('fig_before_after.png', 'FIG. 2: ARCHITECTURAL COMPARISON (CONVENTIONAL MONOLITHIC VS SAJIMORA DECOUPLED PERSISTENT)'),
        ('fig_retention.png', 'FIG. 3: OBJECT GRAPH DE-REFERENCING & COMPILER-STATE RELEASE MECHANISM'),
        ('fig_flow.png', 'FIG. 4: CLOSED-LOOP MATHEMATICAL OBLIGATION CONSERVATION GATE PROCESS FLOWCHART'),
        ('fig5_multiquery.png', 'FIG. 5: MULTI-QUERY PARALLEL WORKER THROUGHPUT & WALL-CLOCK LATENCY REDUCTION'),
        ('fig6_memory.png', 'FIG. 6: COMPARATIVE PROCESS MEMORY PROFILES (FATAL HEAP EXHAUSTION VS CONTROLLED PERSISTENCE)')
    ]

    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=letter,
        leftMargin=54, rightMargin=54, topMargin=55, bottomMargin=55
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'FigTitle',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        alignment=1,
        textColor=colors.HexColor('#0b3c61'),
        spaceAfter=12
    )

    story = []
    for i, (fn, caption) in enumerate(figures):
        img_path = os.path.join(deliverables_dir, fn)
        story.append(Paragraph(caption, title_style))
        story.append(Spacer(1, 10))
        
        pim = PILImage.open(img_path)
        w, h = pim.size
        aspect = h / w
        target_w = 490
        target_h = target_w * aspect
        if target_h > 540:
            target_h = 540
            target_w = target_h / aspect
            
        story.append(RLImage(img_path, width=target_w, height=target_h))
        if i < len(figures) - 1:
            story.append(PageBreak())

    doc.build(story, canvasmaker=DrawingSheetCanvas)
    print(f'Successfully generated: {output_pdf_path}')

if __name__ == '__main__':
    deliv = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    out = os.path.join(deliv, 'Sajimora_Patent_Drawings.pdf')
    build_drawings_pdf(out, deliv)
