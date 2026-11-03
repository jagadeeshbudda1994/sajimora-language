import os
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

DELIV_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DRAWINGS_SRC_DIR = os.path.join(DELIV_DIR, 'drawings_source')
os.makedirs(DRAWINGS_SRC_DIR, exist_ok=True)

# Helper function to get a clean font
def get_font(size, bold=False):
    # Try Windows Arial or fallback to default
    font_names = ["arialbd.ttf" if bold else "arial.ttf", "segoeuib.ttf" if bold else "segoeui.ttf"]
    for fn in font_names:
        p = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', fn)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

def draw_box(draw, xy, text, title_font, body_font, ref_num=None, align='center', dashed=False):
    x0, y0, x1, y1 = xy
    if dashed:
        # draw dashed rectangle
        step = 8
        for x in range(int(x0), int(x1), step * 2):
            draw.line([(x, y0), (min(x + step, x1), y0)], fill='black', width=2)
            draw.line([(x, y1), (min(x + step, x1), y1)], fill='black', width=2)
        for y in range(int(y0), int(y1), step * 2):
            draw.line([(x0, y), (x0, min(y + step, y1))], fill='black', width=2)
            draw.line([(x1, y), (x1, min(y + step, y1))], fill='black', width=2)
    else:
        draw.rectangle(xy, outline='black', fill='white', width=2)

    # Reference numeral outside top right or top left
    if ref_num:
        ref_font = get_font(18, bold=True)
        draw.text((x1 + 6, y0 - 4), str(ref_num), fill='black', font=ref_font)

    # Draw text inside
    lines = text.split('\n')
    total_h = len(lines) * 22
    curr_y = y0 + ((y1 - y0) - total_h) / 2
    for i, line in enumerate(lines):
        f = title_font if i == 0 and len(lines) > 1 else body_font
        bbox = draw.textbbox((0, 0), line, font=f)
        tw = bbox[2] - bbox[0]
        if align == 'center':
            tx = x0 + ((x1 - x0) - tw) / 2
        else:
            tx = x0 + 12
        draw.text((tx, curr_y), line, fill='black', font=f)
        curr_y += 22

def draw_arrow(draw, start, end, label=None, label_font=None):
    draw.line([start, end], fill='black', width=2)
    x0, y0 = start
    x1, y1 = end
    # Arrow head
    size = 10
    if x0 == x1: # Vertical
        if y1 > y0:
            draw.polygon([(x1, y1), (x1 - 5, y1 - size), (x1 + 5, y1 - size)], fill='black')
        else:
            draw.polygon([(x1, y1), (x1 - 5, y1 + size), (x1 + 5, y1 + size)], fill='black')
    elif y0 == y1: # Horizontal
        if x1 > x0:
            draw.polygon([(x1, y1), (x1 - size, y1 - 5), (x1 - size, y1 + 5)], fill='black')
        else:
            draw.polygon([(x1, y1), (x1 + size, y1 - 5), (x1 + size, y1 + 5)], fill='black')
    
    if label and label_font:
        mx = (x0 + x1) / 2 + 8
        my = (y0 + y1) / 2 - 10
        draw.text((mx, my), label, fill='black', font=label_font)

# --- FIG 1: ARCHITECTURE LIFECYCLE ---
def generate_fig1():
    img = Image.new('RGB', (1600, 2200), 'white')
    draw = ImageDraw.Draw(img)
    tfont = get_font(20, bold=True)
    bfont = get_font(18, bold=False)
    sfont = get_font(16, bold=False)

    # Title header inside drawing
    draw.text((450, 40), "FIG. 1: ARCHITECTURE EXECUTION LIFECYCLE", fill='black', font=get_font(24, bold=True))

    # Boxes
    draw_box(draw, (450, 110, 1150, 180), "REPOSITORY REVISION INPUT\n(Source Files, Commit History & Diffs)", tfont, bfont, ref_num="100")
    draw_arrow(draw, (800, 180), (800, 230))

    # Context 1 Container
    draw.rectangle((200, 230, 1400, 1020), outline='black', fill='#FAFAFA', width=2)
    draw.text((220, 245), "FIRST COMPILER EXECUTION CONTEXT (INGESTION PROCESS)", fill='black', font=get_font(20, bold=True))
    draw.text((1330, 245), "102", fill='black', font=get_font(20, bold=True))

    draw_box(draw, (400, 290, 1200, 370), "COMPILER PROGRAM & TYPECHECKER INSTANTIATION\n(ts.Program, TypeChecker, Mutable AST Graph)", tfont, bfont, ref_num="104")
    draw_arrow(draw, (800, 370), (800, 420))

    draw_box(draw, (400, 420, 1200, 500), "SELECTIVE SEMANTIC FACT EXTRACTOR\n(Extracts TypeIR, Contracts, Usages, Closures)", tfont, bfont, ref_num="106")
    draw_arrow(draw, (800, 500), (800, 550))

    draw_box(draw, (350, 550, 1250, 640), "COMPILER OBJECT ISOLATION & LEAK GUARD\n(assertNoCompilerObjects: Rejects AST/TypeChecker/Method Handles)", tfont, bfont, ref_num="108")
    draw_arrow(draw, (800, 640), (800, 690))

    draw_box(draw, (400, 690, 1200, 780), "PERSISTENT RELATIONAL MATERIALIZATION\n(Atomic Transaction Commit to SQLite Database File)", tfont, bfont, ref_num="110")
    draw_arrow(draw, (800, 780), (800, 830))

    draw_box(draw, (400, 830, 1200, 910), "COMPILER-STATE DISPOSAL & REFERENCE SEVERING\n(context.dispose(): Sets Program & Checker to Null; Clears Maps)", tfont, bfont, ref_num="112")
    draw_arrow(draw, (800, 910), (800, 950))

    draw_box(draw, (400, 950, 1200, 1000), "INGESTION PROCESS TERMINATION (OS EXIT)", tfont, bfont, ref_num="114")
    
    # Boundary between processes
    draw_arrow(draw, (800, 1020), (800, 1100), label="Process Exit: Reclaims 100% Process Heap & V8 Memory", label_font=sfont)

    # Persistent Storage
    draw_box(draw, (400, 1100, 1200, 1220), "PERSISTENT INDEXED STORAGE (SQLITE FILE ON DISK)\n(schema_metadata, type_ir_artifacts, language_contract_artifacts,\nusage_contract_artifacts, obligation_artifacts, completeness_certificates)", tfont, sfont, ref_num="116")
    draw_arrow(draw, (800, 1220), (800, 1290), label="Reopened Read-Only / WAL Mode by Fresh Process", label_font=sfont)

    # Context 2 Container
    draw.rectangle((200, 1290, 1400, 2080), outline='black', fill='#FAFAFA', width=2)
    draw.text((220, 1305), "INDEPENDENT SUBSEQUENT ANALYSIS CONTEXT (QUERY PROCESS)", fill='black', font=get_font(20, bold=True))
    draw.text((1330, 1305), "118", fill='black', font=get_font(20, bold=True))

    draw_box(draw, (350, 1350, 1250, 1440), "WARM INDEXED QUERY ENGINE INITIALIZATION\n(Opens Existing Database; Enforces Zero Program / Zero Checker Invariants)", tfont, bfont, ref_num="120")
    draw_arrow(draw, (800, 1440), (800, 1490))

    draw_box(draw, (350, 1490, 1250, 1580), "AUTHORITATIVE COMPLETENESS CERTIFICATE GATE\n(Verifies Pre-Computed Closure Integrity Across All 7 Closures)", tfont, bfont, ref_num="122")
    draw_arrow(draw, (800, 1580), (800, 1630))

    draw_box(draw, (350, 1630, 1250, 1720), "INDEXED PERSISTENT ARTIFACT RETRIEVAL\n(SQL Point Queries for Candidate Contracts & Usage Sites)", tfont, bfont, ref_num="124")
    draw_arrow(draw, (800, 1720), (800, 1770))

    draw_box(draw, (350, 1770, 1250, 1860), "PURE SEMANTIC COMPATIBILITY EVALUATION\n(Evaluates Obligations Using Pre-Extracted DTOs Without Compiler)", tfont, bfont, ref_num="126")
    draw_arrow(draw, (800, 1860), (800, 1910))

    draw_box(draw, (400, 1910, 1200, 2000), "VERIFIED TERMINAL VERDICTS & FAILURE CODES\n(PRESERVED, VIOLATED, UNKNOWN With Witness Evidence)", tfont, bfont, ref_num="128")

    out_p = os.path.join(DRAWINGS_SRC_DIR, 'fig1_architecture_lifecycle.png')
    img.save(out_p, 'PNG')
    return out_p

# --- FIG 2: CONVENTIONAL VS PHASE 5 ---
def generate_fig2():
    img = Image.new('RGB', (1600, 2200), 'white')
    draw = ImageDraw.Draw(img)
    tfont = get_font(20, bold=True)
    bfont = get_font(18, bold=False)
    sfont = get_font(16, bold=False)

    draw.text((360, 40), "FIG. 2: CONVENTIONAL MONOLITHIC PATH VS. PHASE 5 PERSISTENT PATH", fill='black', font=get_font(24, bold=True))

    # Left Column: Conventional Path
    draw.rectangle((100, 110, 780, 2080), outline='black', fill='#FFF8F8', width=2)
    draw.text((120, 130), "CONVENTIONAL MONOLITHIC EXECUTION PATH (200)", fill='black', font=get_font(20, bold=True))
    draw.text((120, 160), "(Observed Baseline Attempt on Zod Workload)", fill='black', font=sfont)

    draw_box(draw, (140, 220, 740, 310), "PARENT COMMIT INGESTION\n(Builds Full TypeScript Program 1 in Heap)", tfont, bfont, ref_num="202")
    draw_arrow(draw, (440, 310), (440, 380))

    draw_box(draw, (140, 380, 740, 480), "CANDIDATE COMMIT INGESTION\n(Builds Full TypeScript Program 2 in Same Heap;\nBoth Dual Programs Retained Concurrently)", tfont, bfont, ref_num="204")
    draw_arrow(draw, (440, 480), (440, 550))

    draw_box(draw, (140, 550, 740, 680), "MONOLITHIC COMPILER STATE ACCUMULATION\n(Retains ts.Program, TypeChecker, AST nodes,\nsymbol tables, source file text caches,\napplication closure maps concurrently in RAM)", tfont, sfont, ref_num="206")
    draw_arrow(draw, (440, 680), (440, 760))

    draw_box(draw, (140, 760, 740, 890), "CROSS-REVISION ANALYSIS ATTEMPT\n(Evaluates Compatibility While Heap Retains\nBoth Full Compiler AST Graphs)", tfont, bfont, ref_num="208")
    draw_arrow(draw, (440, 890), (440, 970))

    # Failure box
    draw.rectangle((140, 970, 740, 1150), outline='black', fill='#EEEEEE', width=3)
    draw.text((160, 990), "FATAL V8 HEAP EXHAUSTION (CRASH)", fill='black', font=get_font(22, bold=True))
    draw.text((160, 1030), "- V8 Managed Heap Limit Exceeded (>4 GB)", fill='black', font=bfont)
    draw.text((160, 1060), "- Process Aborted After 234,458 ms", fill='black', font=bfont)
    draw.text((160, 1090), "- Downstream Query Suite Failed Completely", fill='black', font=bfont)
    draw.text((160, 1120), "- Continuous Peak RSS Sampling Not Completed", fill='black', font=sfont)
    draw.text((746, 970), "210", fill='black', font=get_font(18, bold=True))

    draw.line([(440, 1150), (440, 1300)], fill='black', width=2)
    draw.text((160, 1220), "❌ Cannot Support Subsequent Queries\n❌ Memory Never Reclaimed", fill='black', font=bfont)

    # Right Column: Phase 5 Path
    draw.rectangle((820, 110, 1500, 2080), outline='black', fill='#F6FAFF', width=2)
    draw.text((840, 130), "PHASE 5 DECOUPLED PERSISTENT PATH (220)", fill='black', font=get_font(20, bold=True))
    draw.text((840, 160), "(Verified Empirical Experiment on Zod Workload)", fill='black', font=sfont)

    draw_box(draw, (860, 220, 1460, 310), "INGESTION CONTEXT 1\n(Extracts Parent & Candidate Semantic Facts)", tfont, bfont, ref_num="222")
    draw_arrow(draw, (1160, 310), (1160, 380))

    draw_box(draw, (860, 380, 1460, 480), "SELECTIVE PERSISTENT ARTIFACT COMMIT\n(Writes Contracts, TypeIR, Usages to SQLite;\nValidated by assertNoCompilerObjects Guard)", tfont, bfont, ref_num="224")
    draw_arrow(draw, (1160, 480), (1160, 550))

    draw_box(draw, (860, 550, 1460, 680), "COMPILER-STATE RELEASE & PROCESS EXIT\n(context.dispose(): Sets program/checker to null;\nIngestion Process Terminates; 100% Heap Reclaimed;\nDisk Artifact zod-phase5-patent-evidence.db: 307 KB)", tfont, sfont, ref_num="226")
    draw_arrow(draw, (1160, 680), (1160, 760))

    draw_box(draw, (860, 760, 1460, 880), "CLEAN SUBSEQUENT PROCESS SPAWNED\n(Fresh Node.js Process Reopens Existing SQLite File;\nInitial Memory: RSS ~126.1 MB, Heap ~46.7 MB)", tfont, bfont, ref_num="228")
    draw_arrow(draw, (1160, 880), (1160, 950))

    draw_box(draw, (860, 950, 1460, 1070), "WARM QUERY 1 EXECUTION\n(Duration: 15.39 ms | RSS: 126.99 MB | Heap: 47.42 MB;\nZero Programs Built, Zero TypeCheckers Created)", tfont, sfont, ref_num="230")
    draw_arrow(draw, (1160, 1070), (1160, 1140))

    draw_box(draw, (860, 1140, 1460, 1260), "WARM QUERY 2 EXECUTION\n(Duration: 6.60 ms | RSS: 127.59 MB | Heap: 47.96 MB;\nZero Programs Built, Zero TypeCheckers Created)", tfont, sfont, ref_num="232")
    draw_arrow(draw, (1160, 1260), (1160, 1330))

    draw_box(draw, (860, 1330, 1460, 1450), "WARM QUERY 3 EXECUTION\n(Duration: 5.02 ms | RSS: 128.10 MB | Heap: 48.43 MB;\nZero Programs Built, Zero TypeCheckers Created)", tfont, sfont, ref_num="234")
    draw_arrow(draw, (1160, 1450), (1160, 1530))

    draw_box(draw, (860, 1530, 1460, 1700), "VERIFIED ARCHITECTURAL OUTCOME\n- Zero Runtime Crashes Across All Queries\n- Successive Latencies: 15.39 ms -> 6.60 ms -> 5.02 ms\n- Stable Managed Heap Used: ~47.4 MB to 48.4 MB\n- Stable Process RSS: ~127.0 MB to 128.1 MB\n- Post-GC Heap: 38.98 MB | Post-GC RSS: 129.28 MB", tfont, sfont, ref_num="236")

    out_p = os.path.join(DRAWINGS_SRC_DIR, 'fig2_execution_comparison.png')
    img.save(out_p, 'PNG')
    return out_p

# --- FIG 3: COMPILER-STATE OBJECT LIFECYCLE ---
def generate_fig3():
    img = Image.new('RGB', (1600, 2200), 'white')
    draw = ImageDraw.Draw(img)
    tfont = get_font(20, bold=True)
    bfont = get_font(18, bold=False)
    sfont = get_font(16, bold=False)

    draw.text((380, 40), "FIG. 3: COMPILER-STATE OBJECT LIFECYCLE & DISPOSAL", fill='black', font=get_font(24, bold=True))

    # Upper Half: Live Object Graph in Ingestion
    draw.rectangle((150, 110, 1450, 1080), outline='black', fill='#FAFAFA', width=2)
    draw.text((170, 130), "STAGE I: LIVE COMPILER OBJECT GRAPH IN INGESTION PROCESS (300)", fill='black', font=get_font(20, bold=True))

    draw_box(draw, (200, 180, 600, 260), "AnalysisContext Instance\n(Root Application Context)", tfont, bfont, ref_num="302")
    draw_arrow(draw, (400, 260), (400, 320))

    draw_box(draw, (200, 320, 600, 410), "Active ts.Program Reference\n(compiler program root)", tfont, bfont, ref_num="304")
    draw_arrow(draw, (400, 410), (400, 470))

    draw_box(draw, (200, 470, 600, 560), "Active ts.TypeChecker Reference\n(symbol resolution engine)", tfont, bfont, ref_num="306")

    # Retaining Maps
    draw_box(draw, (750, 200, 1380, 320), "Context Retaining Maps:\n- programBySourceFile: Map<ts.SourceFile, ts.Program>\n- checkerByProgram: Map<ts.Program, ts.TypeChecker>", tfont, bfont, ref_num="308")
    draw_line_coords = [(600, 220), (750, 220)]
    draw.line(draw_line_coords, fill='black', width=2)

    # Massive compiler objects
    draw_box(draw, (750, 360, 1380, 560), "Compiler-Internal Mutable Graph (Held via V8 GC Roots):\n- SourceFile Node Array & Raw Source Text Buffers\n- AST Nodes (Statements, Declarations, Identifiers, Expressions)\n- Symbol Tables & FlowNode Control-Flow Graph Nodes\n- Resolved Type Objects, Type Caches & Generic Instances", tfont, sfont, ref_num="310")
    draw.line([(600, 515), (750, 515)], fill='black', width=2)

    # Disconnect & Extraction Mechanism
    draw_box(draw, (250, 620, 1350, 730), "SELECTIVE EXTRACTION & DTO ISOLATION\nExtracts Primitive Types, Parameter Arrays, Return Schemas into Pure DTO Envelopes\nassertNoCompilerObjects Guard: Rejects any object containing getSourceFile, getTypeChecker, flowNode", tfont, bfont, ref_num="312")
    draw_arrow(draw, (800, 560), (800, 620))
    draw_arrow(draw, (800, 730), (800, 790))

    draw_box(draw, (400, 790, 1200, 880), "SQLITE PERSISTENCE COMMIT\nWrites schema_metadata, type_ir_artifacts, language_contract_artifacts,\nusage_contract_artifacts, obligation_artifacts to disk file", tfont, bfont, ref_num="314")
    draw_arrow(draw, (800, 880), (800, 930))

    draw_box(draw, (300, 930, 1300, 1040), "EXPLICIT CONTEXT DISPOSAL (context.dispose()):\nSets program = null; checker = null; clears programBySourceFile & checkerByProgram Maps;\nSevering all retaining paths from application roots to compiler AST graph", tfont, bfont, ref_num="316")

    # Stage II: Process Termination
    draw_arrow(draw, (800, 1080), (800, 1160), label="Process Termination: OS Reclaims 100% Heap Pages", label_font=sfont)

    draw.rectangle((150, 1160, 1450, 2080), outline='black', fill='#FAFAFA', width=2)
    draw.text((170, 1180), "STAGE II: ISOLATED PERSISTENT RETRIEVAL IN SUBSEQUENT PROCESS (320)", fill='black', font=get_font(20, bold=True))

    draw_box(draw, (300, 1230, 1300, 1330), "NEW SUBSEQUENT OS PROCESS (Zero Prior Compiler State in Heap)\nReopens SQLite File in Read-Only / WAL Mode; Peak Resident Set Size Bounded", tfont, bfont, ref_num="322")
    draw_arrow(draw, (800, 1330), (800, 1390))

    draw_box(draw, (350, 1390, 1250, 1510), "PERSISTENT SEMANTIC PROVIDER (Zero Compiler Runtime)\nServes Pre-Extracted ProviderCandidateContract & ProviderHistoricalObligation\nDirectly from SQLite Tables Without Compiler Re-Instantiation", tfont, bfont, ref_num="324")
    draw_arrow(draw, (800, 1510), (800, 1570))

    draw_box(draw, (350, 1570, 1250, 1690), "PURE TYPE EVALUATOR (TypeScriptCompatibility Engine)\nEvaluates Compatibility Between Pre-Extracted TypeIR Records\nUsing Pure Algebraic Rules (No AST Traversal, No TypeChecker Calls)", tfont, bfont, ref_num="326")
    draw_arrow(draw, (800, 1690), (800, 1750))

    draw_box(draw, (400, 1750, 1200, 1870), "STABLE RESOURCE FOOTPRINT ACROSS SUCCESSIVE QUERIES\nHeap Used: ~47.4 MB to 48.4 MB (against 68.7 MB heap total)\nProcess RSS: ~127.0 MB to 128.1 MB (No Cumulative Compiler Growth)", tfont, bfont, ref_num="328")

    out_p = os.path.join(DRAWINGS_SRC_DIR, 'fig3_compiler_state_lifecycle.png')
    img.save(out_p, 'PNG')
    return out_p

# --- FIG 4: MULTI-QUERY OPERATIONAL LIFECYCLE ---
def generate_fig4():
    img = Image.new('RGB', (1600, 2200), 'white')
    draw = ImageDraw.Draw(img)
    tfont = get_font(20, bold=True)
    bfont = get_font(18, bold=False)
    sfont = get_font(16, bold=False)

    draw.text((360, 40), "FIG. 4: MULTI-QUERY OPERATIONAL TIMELINE & LATENCY PROFILE", fill='black', font=get_font(24, bold=True))

    # Ingestion Block
    draw.rectangle((150, 110, 1450, 480), outline='black', fill='#FFFDF8', width=2)
    draw.text((170, 130), "INGESTION PHASE (ONE-TIME COMPILER EXTERNALIZATION):", fill='black', font=get_font(20, bold=True))
    draw.text((1350, 130), "400", fill='black', font=get_font(20, bold=True))

    draw.text((200, 180), "• Repositories: Zod Parent (68a609a...) and Candidate (2ec972e...)", fill='black', font=bfont)
    draw.text((200, 215), "• Dual Compiler Build & Semantic Extraction Duration: 140,953.55 ms (~140.95 s)", fill='black', font=bfont)
    draw.text((200, 250), "• Database Written & Committed: zod-phase5-patent-evidence.db (307,200 bytes on disk)", fill='black', font=bfont)
    draw.text((200, 285), "• Extracted Records: 2 candidate contracts, 7 historical obligations, 2 proof obligations,", fill='black', font=bfont)
    draw.text((220, 315), "1 identity mapping, 7 authoritative completeness certificates", fill='black', font=bfont)
    draw.text((200, 350), "• Compiler Disposed & Ingestion Process Terminated: 100% Process Heap Reclaimed by OS", fill='black', font=bfont)
    draw.text((200, 390), "Initial Ingestion Process Memory: Before RSS = 150.57 MB | After Extraction RSS = 3,171.99 MB", fill='black', font=sfont)
    draw.text((200, 420), "Process Terminated: All 3.17 GB Virtual Memory Released to Operating System", fill='black', font=get_font(17, bold=True))

    draw_arrow(draw, (800, 480), (800, 550), label="Process Replaced by Separate Subsequent Query Engine", label_font=sfont)

    # Subsequent Warm Query Phase Block
    draw.rectangle((150, 550, 1450, 2080), outline='black', fill='#F6FAFF', width=2)
    draw.text((170, 570), "SUBSEQUENT WARM QUERY PHASE (INDEPENDENT SEPARATE PROCESS):", fill='black', font=get_font(20, bold=True))
    draw.text((1350, 570), "420", fill='black', font=get_font(20, bold=True))

    draw.text((200, 610), "Initial Process Memory (Before Queries): RSS = 126,128,128 bytes (~126.13 MB) | Heap Used = 46,739,488 bytes (~46.74 MB)", fill='black', font=sfont)

    # Query 1 Box
    draw_box(draw, (200, 660, 1400, 940), 
             "WARM QUERY 1 EXECUTION:\n" +
             "• Wall-Clock Latency: 15.3851 ms\n" +
             "• Post-Query Process RSS: 126,992,384 bytes (~127.0 MB)\n" +
             "• Post-Query Heap Used: 47,422,592 bytes (~47.4 MB against 68.7 MB total heap)\n" +
             "• Zero-Operation Invariants Instrumented: dualProgramBuilds=0, singleProgramBuilds=0,\n" +
             "  analysisContextGetProgram=0, consumerDiscovery=0, gitValidate=0, snapshotMaterialize=0\n" +
             "• Verdicts: ToZodNormalizeEnum -> VIOLATED | ToZodNormalize -> PRESERVED",
             tfont, bfont, ref_num="430", align='left')
    draw_arrow(draw, (800, 940), (800, 1000))

    # Query 2 Box
    draw_box(draw, (200, 1000, 1400, 1280),
             "WARM QUERY 2 EXECUTION:\n" +
             "• Wall-Clock Latency: 6.5964 ms (57.1% latency reduction via warm SQLite page cache)\n" +
             "• Post-Query Process RSS: 127,590,400 bytes (~127.6 MB)\n" +
             "• Post-Query Heap Used: 47,964,728 bytes (~48.0 MB against 68.7 MB total heap)\n" +
             "• Zero-Operation Invariants Instrumented: dualProgramBuilds=0, singleProgramBuilds=0,\n" +
             "  analysisContextGetProgram=0, consumerDiscovery=0, gitValidate=0, snapshotMaterialize=0\n" +
             "• Verdicts: Identical deterministic outputs (ToZodNormalizeEnum: VIOLATED, ToZodNormalize: PRESERVED)",
             tfont, bfont, ref_num="440", align='left')
    draw_arrow(draw, (800, 1280), (800, 1340))

    # Query 3 Box
    draw_box(draw, (200, 1340, 1400, 1620),
             "WARM QUERY 3 EXECUTION:\n" +
             "• Wall-Clock Latency: 5.0240 ms (67.3% latency reduction compared to Query 1)\n" +
             "• Post-Query Process RSS: 128,098,304 bytes (~128.1 MB)\n" +
             "• Post-Query Heap Used: 48,428,360 bytes (~48.4 MB against 68.7 MB total heap)\n" +
             "• Zero-Operation Invariants Instrumented: dualProgramBuilds=0, singleProgramBuilds=0,\n" +
             "  analysisContextGetProgram=0, consumerDiscovery=0, gitValidate=0, snapshotMaterialize=0\n" +
             "• Verdicts: Identical deterministic outputs (ToZodNormalizeEnum: VIOLATED, ToZodNormalize: PRESERVED)",
             tfont, bfont, ref_num="450", align='left')
    draw_arrow(draw, (800, 1620), (800, 1680))

    # Post GC & Summary Box
    draw_box(draw, (200, 1680, 1400, 2020),
             "EXPERIMENTAL POST-QUERY STABILITY & MEASURED FINDINGS:\n" +
             "• Post-Warm Total RSS: 128,098,304 bytes (~128.10 MB) | Total Heap Used: 48,428,648 bytes (~48.43 MB)\n" +
             "• Explicit Post-Garbage Collection (global.gc()):\n" +
             "  - Managed Heap Used reclaimed to 38,977,960 bytes (~38.98 MB)\n" +
             "  - Process RSS observed at 129,277,952 bytes (~129.28 MB)\n" +
             "• Proven Technical Distinctions from Monolithic Baseline:\n" +
             "  1. Zero Program / Zero TypeChecker Reconstructions: Bypasses compiler bootstrap latency entirely\n" +
             "  2. Non-Exhaustive Memory Boundedness: Avoids fatal V8 heap exhaustion observed in baseline\n" +
             "  3. Persistent State Reusability: Sub-20ms warm queries executed from a 307 KB persistent database",
             tfont, sfont, ref_num="460", align='left')

    out_p = os.path.join(DRAWINGS_SRC_DIR, 'fig4_multi_query_lifecycle.png')
    img.save(out_p, 'PNG')
    return out_p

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
            self.draw_rule15_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_rule15_decorations(self, page_count):
        self.saveState()
        # Top Rule 15 header
        # Margins: A4 is 595.27 x 841.89 points
        # Top margin: 40 mm (~113 pt) or standard 54 pt; Rule 15: top/left at least 4cm (113pt)
        # In digital e-filing, standard patent margins:
        self.setFont('Helvetica-Bold', 9)
        self.setFillColor(colors.HexColor('#111111'))
        self.drawString(113, 800, 'APPLICANT: BUDDA JAGADEESH')
        sheet_text = f'TOTAL SHEETS: {page_count}   |   SHEET NO.: {self._pageNumber}'
        self.drawRightString(595 - 85, 800, sheet_text)
        
        # Top boundary line
        self.setStrokeColor(colors.HexColor('#777777'))
        self.setLineWidth(0.6)
        self.line(113, 792, 595 - 85, 792)

        # Bottom signature line
        self.line(113, 65, 595 - 85, 65)
        self.setFont('Helvetica', 8)
        self.drawString(113, 50, 'INDIAN PATENT APPLICATION - PROVISIONAL SPECIFICATION (RULE 15 DRAWINGS)')
        self.setFont('Helvetica-Bold', 8)
        self.drawRightString(595 - 85, 50, 'BUDDA JAGADEESH (APPLICANT / INVENTOR)')
        self.restoreState()

def build_drawings_pdf():
    f1 = generate_fig1()
    f2 = generate_fig2()
    f3 = generate_fig3()
    f4 = generate_fig4()

    output_pdf = os.path.join(DELIV_DIR, 'Sajimora_Phase5_Patent_Drawings.pdf')
    
    # A4 page size
    doc = SimpleDocTemplate(
        output_pdf,
        pagesize=A4,
        leftMargin=113, rightMargin=85, topMargin=60, bottomMargin=65
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'FigTitle',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        alignment=1,
        textColor=colors.HexColor('#000000'),
        spaceAfter=8
    )

    figures = [
        (f1, 'FIGURE 1: ARCHITECTURAL EXECUTION LIFECYCLE FROM INGESTION TO DOWNSTREAM QUERY'),
        (f2, 'FIGURE 2: EXECUTION COMPARISON: MONOLITHIC HEAP EXHAUSTION VS. PHASE 5 PERSISTENT PATH'),
        (f3, 'FIGURE 3: COMPILER-STATE OBJECT GRAPH LIFECYCLE, RETENTION PATHS, AND SEVERING MECHANISM'),
        (f4, 'FIGURE 4: MULTI-QUERY OPERATIONAL TIMELINE, BENCHMARK LATENCIES, AND RESOURCE PROFILE')
    ]

    story = []
    for i, (img_path, caption) in enumerate(figures):
        story.append(Paragraph(caption, title_style))
        story.append(Spacer(1, 4))
        
        # Max dimensions for A4 printable area
        # A4 width = 595.27, left=113, right=85 -> printable width = 397 pt
        # A4 height = 841.89, top=60, bottom=65 -> printable height = 716 pt, title takes ~25 pt -> max_h ~680 pt
        target_w = 395
        target_h = target_w * (2200 / 1600)
        if target_h > 675:
            target_h = 675
            target_w = target_h * (1600 / 2200)

        story.append(RLImage(img_path, width=target_w, height=target_h))
        if i < len(figures) - 1:
            story.append(PageBreak())

    doc.build(story, canvasmaker=DrawingSheetCanvas)
    print(f"Successfully generated drawings PDF: {output_pdf}")

if __name__ == '__main__':
    build_drawings_pdf()
