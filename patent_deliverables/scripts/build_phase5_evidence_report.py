import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class EvidenceCanvas(canvas.Canvas):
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
            self.draw_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_decorations(self, page_count):
        self.saveState()
        self.setFont('Helvetica-Bold', 8)
        self.setFillColor(colors.HexColor('#004d40'))
        self.drawString(113, 805, 'INTERNAL TECHNICAL EVIDENCE & CONSISTENCY AUDIT REPORT')
        self.drawRightString(595 - 85, 805, f'PAGE {self._pageNumber} OF {page_count}')
        
        self.setStrokeColor(colors.HexColor('#999999'))
        self.setLineWidth(0.5)
        self.line(113, 797, 595 - 85, 797)
        self.line(113, 65, 595 - 85, 65)

        self.setFont('Helvetica', 8)
        self.setFillColor(colors.HexColor('#444444'))
        self.drawString(113, 50, 'PROJECT: SAJIMORA ARCHITECTURE 5 (PHASE 5 AUDIT)')
        self.drawRightString(595 - 85, 50, 'APPLICANT: BUDDA JAGADEESH')
        self.restoreState()

def build_evidence_report():
    pdf_out = os.path.join(DELIV_DIR, 'Sajimora_Phase5_Evidence_and_Consistency_Report.pdf')

    doc = SimpleDocTemplate(
        pdf_out,
        pagesize=A4,
        leftMargin=113,
        rightMargin=85,
        topMargin=60,
        bottomMargin=70
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'EvTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        alignment=1,
        textColor=colors.HexColor('#004d40'),
        spaceAfter=10
    )

    h1_style = ParagraphStyle(
        'H1Custom',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#0b3c61'),
        spaceBefore=10,
        spaceAfter=4,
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

    story.append(Paragraph(
        "<b>SAJIMORA ARCHITECTURE 5: TECHNICAL EVIDENCE &amp; CONSISTENCY AUDIT REPORT</b><br/>"
        "<font size='9'><b>Verification of Source Implementation, Benchmark Logs &amp; Filing Artifacts</b></font><br/>"
        "<font size='8' color='#004d40'><b>INTERNAL TECHNICAL AUDIT DOCUMENT — PREPARED FOR APPLICANT VERIFICATION</b></font>",
        title_style
    ))
    story.append(Spacer(1, 4))

    story.append(Paragraph(
        "<b>EXECUTIVE AUDIT SUMMARY:</b><br/>"
        "This report provides an itemized technical evidence audit for the Indian Provisional Patent Application entitled "
        "<b>'Resource-Bounded Semantic Analysis Through Persistent Compiler-State Externalization'</b> (Sajimora Architecture 5 / Phase 5). "
        "Every factual assertion, benchmark measurement, architectural boundary, and negative restraint in the Form 2 specification was cross-referenced "
        "against the underlying Phase 5 codebase and machine-readable evidence logs (<code>patent_deliverables/evidence/phase5-patent-evidence.json</code>).",
        body_style
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#004d40'), spaceBefore=4, spaceAfter=8))

    # Core Audit Matrix
    story.append(Paragraph("1. CORE TECHNICAL EVIDENCE AUDIT MATRIX", h1_style))

    audit_data = [
        [Paragraph("<b>Topic</b>", table_header),
         Paragraph("<b>Source / Verification Basis</b>", table_header),
         Paragraph("<b>Audit Finding &amp; Evidentiary Classification</b>", table_header)],
        
        [Paragraph("<b>Central Invention Scope</b>", table_cell),
         Paragraph("Patent Form 2 Text &amp; Prompt Section 3", table_cell),
         Paragraph("<b>VERIFIED &amp; STRICTLY LIMITED TO PHASE 5.</b> All unrelated inventions (Rust pre-filtering, SMT solving, AST self-healing, bisimulation, DOM reachability, OTel replay, Kubernetes admission, cross-repo PRs) have been excised. 100% focused on persistent compiler-state externalization.", table_cell)],

        [Paragraph("<b>Compiler Ingestion</b>", table_cell),
         Paragraph("<code>SemanticIngestionWorker.ts</code><br/><code>TypeScriptProgramBuilder.ts</code>", table_cell),
         Paragraph("<b>VERIFIED IN SOURCE CODE.</b> Ingestion context builds <code>ts.Program</code> and <code>TypeChecker</code>, extracts <code>LanguageContractIR</code>, <code>TypeIR</code>, usage occurrences, and 7 completeness certificates.", table_cell)],

        [Paragraph("<b>Compiler-Object Isolation Guard</b>", table_cell),
         Paragraph("<code>SemanticIndexDatabase.ts</code> (lines 165-196)", table_cell),
         Paragraph("<b>VERIFIED IN SOURCE CODE.</b> Static method <code>assertNoCompilerObjects</code> recursively checks all properties and rejects live compiler handles (<code>getSourceFile</code>, <code>getTypeChecker</code>, <code>flowNode</code>, etc.) with <code>COMPILER_OBJECT_LEAK_DETECTED</code>.", table_cell)],

        [Paragraph("<b>Persistent Relational Storage</b>", table_cell),
         Paragraph("<code>SemanticIndexDatabase.ts</code><br/><code>SemanticIndexSchema.ts</code>", table_cell),
         Paragraph("<b>VERIFIED IN SOURCE CODE.</b> Built on Node.js built-in <code>node:sqlite</code> (<code>DatabaseSync</code>). Configured with <code>PRAGMA journal_mode = WAL;</code>, <code>PRAGMA synchronous = NORMAL;</code>, <code>PRAGMA temp_store = MEMORY;</code>, <code>PRAGMA foreign_keys = ON;</code>.", table_cell)],

        [Paragraph("<b>Compiler-State Release</b>", table_cell),
         Paragraph("<code>AnalysisContext.ts</code> (lines 175-188)<br/><code>SemanticIngestionWorker.ts</code> (lines 818-825)", table_cell),
         Paragraph("<b>VERIFIED BEHAVIOR.</b> <code>context.dispose()</code> sets <code>program = null</code>, <code>checker = null</code>, <code>programs = []</code>, clears maps, and triggers <code>global.gc()</code>. Local worker <code>program</code> reference set to <code>undefined</code>.", table_cell)],

        [Paragraph("<b>Process Isolation &amp; Termination</b>", table_cell),
         Paragraph("<code>phase5_patent_evidence.ts</code><br/>CLI invocation architecture", table_cell),
         Paragraph("<b>VERIFIED BEHAVIOR.</b> Ingestion executes in a standalone Node.js process (<code>mode === 'ingest'</code>). Process terminates upon DB commit, returning all 3.17 GB allocated virtual memory pages to the OS kernel.", table_cell)],

        [Paragraph("<b>Independent Subsequent Context</b>", table_cell),
         Paragraph("<code>phase5_patent_evidence.ts</code><br/><code>WarmIndexedQueryEngine.ts</code>", table_cell),
         Paragraph("<b>VERIFIED BEHAVIOR.</b> Subsequent warm queries run in a clean, separate Node.js process (<code>mode === 'warm'</code>), reopening <code>zod-phase5-patent-evidence.db</code> in read-only / WAL mode. Baseline memory: RSS ~126.1 MB, Heap ~46.7 MB.", table_cell)],

        [Paragraph("<b>Program &amp; Checker Reconstruction</b>", table_cell),
         Paragraph("<code>phase5-patent-evidence.json</code> (lines 66-71, 98-103, 130-135)", table_cell),
         Paragraph("<b>EXPLICITLY MEASURED VIA INSTRUMENTATION.</b> Prototype method traps confirmed zero builds across all 3 warm queries: <code>dualProgramBuilds = 0</code>, <code>singleProgramBuilds = 0</code>, <code>analysisContextGetProgram = 0</code>.", table_cell)],

        [Paragraph("<b>AST Traversal &amp; Full-Repo Scan</b>", table_cell),
         Paragraph("<code>phase5-patent-evidence.json</code> (lines 58-59)", table_cell),
         Paragraph("<b>NOT MEASURED AS EXPLICIT COUNTER; INFERRED FROM SOURCE CODE.</b> Counters in JSON are explicitly labeled <code>'NOT MEASURED'</code>. Source code inspection of <code>WarmIndexedQueryEngine.ts</code> confirms zero AST traversals and zero repo scans.", table_cell)],

        [Paragraph("<b>Observed Query Latencies</b>", table_cell),
         Paragraph("<code>phase5-patent-evidence.json</code> (lines 64, 96, 128)", table_cell),
         Paragraph("<b>EXPLICITLY OBSERVED IN BENCHMARK.</b> Query 1: <b>15.3851 ms</b> | Query 2: <b>6.5964 ms</b> | Query 3: <b>5.0240 ms</b>. Latency reduction demonstrates hot page-cache reusability.", table_cell)],

        [Paragraph("<b>Observed Process RSS</b>", table_cell),
         Paragraph("<code>phase5-patent-evidence.json</code> (lines 44, 49, 90, 122, 154)", table_cell),
         Paragraph("<b>EXPLICITLY MEASURED (process.memoryUsage().rss).</b> Pre-query: 126,128,128 B (~126.1 MB) | Post-Q1: 126,992,384 B (~127.0 MB) | Post-Q2: 127,590,400 B (~127.6 MB) | Post-Q3: 128,098,304 B (~128.1 MB) | Post-GC: 129,277,952 B (~129.3 MB).", table_cell)],

        [Paragraph("<b>Observed Managed Heap</b>", table_cell),
         Paragraph("<code>phase5-patent-evidence.json</code> (lines 45, 50, 91, 123, 155)", table_cell),
         Paragraph("<b>EXPLICITLY MEASURED (process.memoryUsage().heapUsed).</b> Pre-query: 46,739,488 B (~46.7 MB) | Post-Q1: 47,422,592 B (~47.4 MB) | Post-Q2: 47,964,728 B (~48.0 MB) | Post-Q3: 48,428,360 B (~48.4 MB against 68.7 MB total heap) | Post-GC: 38,977,960 B (~39.0 MB).", table_cell)],

        [Paragraph("<b>Conventional Baseline Comparison</b>", table_cell),
         Paragraph("<code>phase4_memory_profile.ts</code> &amp; v2 draft logs", table_cell),
         Paragraph("<b>FAILED FROM V8 HEAP EXHAUSTION.</b> Baseline run crashed after 234,458 ms. Continuous peak RSS sampling was not completed. <b>CRITICAL RESTRAINT:</b> Specification does NOT claim a percentage reduction in peak RSS, as no successful baseline exists.", table_cell)]
    ]

    t_audit = Table(audit_data, colWidths=[90, 100, 207])
    t_audit.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#004d40')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#777777')),
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#004d40')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#ffffff'), colors.HexColor('#f8f9fa')])
    ]))
    story.append(t_audit)
    story.append(Spacer(1, 8))

    # Section 2: Negative Restraints Verification
    story.append(Paragraph("2. VERIFICATION OF NEGATIVE RESTRAINTS &amp; COMPLIANCE CORRECTIONS", h1_style))
    story.append(Paragraph(
        "• <b>No Fabricated Percentage Reduction:</b> Verified that the provisional specification makes no claim of an exact 'X% peak RSS reduction' against the conventional baseline, honestly explaining that the baseline crashed from V8 heap exhaustion.<br/>"
        "• <b>No Claim of Constant Memory:</b> Memory is described as 'bounded and non-accumulating under the tested workload', not mathematically constant.<br/>"
        "• <b>No Conflation of References vs OS Memory:</b> Reference clearing in <code>AnalysisContext.dispose()</code> is explicitly distinguished from operating-system memory reclamation achieved via process termination.<br/>"
        "• <b>No Claims Section in Form 2:</b> Form 2 contains zero claims or disguised 'illustrative inventive concepts'. Proposed claims are confined strictly to internal planning.<br/>"
        "• <b>No Unrelated Inventions:</b> The entire text is strictly limited to Phase 5 compiler-state externalization.",
        body_style
    ))

    # Section 3: Remaining Applicant Actions
    story.append(Paragraph("3. REMAINING APPLICANT DECISIONS &amp; ACTIONS REQUIRED", h1_style))
    story.append(Paragraph(
        "1. <b>Verify Personal Particulars:</b> Confirm spelling of name (Budda Jagadeesh), father's name (Lakshmaiah Budda), residential address (Ponnur, Guntur, AP - 522315), email, and mobile on Form 1.<br/>"
        "2. <b>Foreign Filing Disclosure:</b> Confirm whether any foreign patent application has been filed in the last 12 months. (If none, Form 3 will state 'Nil').<br/>"
        "3. <b>Signing and E-filing:</b> Sign Form 1 and Form 2, and submit online at <code>ipindia.gov.in</code> with statutory fee (&#8377;1,600).",
        body_style
    ))

    doc.build(story, canvasmaker=EvidenceCanvas)
    print(f"Successfully generated Evidence Report PDF: {pdf_out}")

if __name__ == '__main__':
    build_evidence_report()
