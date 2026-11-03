import os

DRAWINGS_SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'drawings_source'))

def export_svgs():
    # FIG 1 SVG
    fig1_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 2200" width="1600" height="2200" style="background:#ffffff; font-family:Arial,sans-serif;">
  <text x="800" y="60" text-anchor="middle" font-size="24" font-weight="bold">FIG. 1: ARCHITECTURE EXECUTION LIFECYCLE</text>
  
  <!-- 100 -->
  <rect x="450" y="110" width="700" height="70" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="140" text-anchor="middle" font-size="18" font-weight="bold">REPOSITORY REVISION INPUT</text>
  <text x="800" y="165" text-anchor="middle" font-size="16">(Source Files, Commit History &amp; Diffs)</text>
  <text x="1160" y="125" font-size="18" font-weight="bold">100</text>
  
  <line x1="800" y1="180" x2="800" y2="230" stroke="#000000" stroke-width="2"/>
  <polygon points="800,230 795,220 805,220" fill="#000000"/>

  <!-- 102 Container -->
  <rect x="200" y="230" width="1200" height="790" fill="#fafafa" stroke="#000000" stroke-width="2"/>
  <text x="220" y="260" font-size="20" font-weight="bold">FIRST COMPILER EXECUTION CONTEXT (INGESTION PROCESS)</text>
  <text x="1350" y="260" font-size="20" font-weight="bold">102</text>

  <!-- 104 -->
  <rect x="350" y="290" width="900" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="325" text-anchor="middle" font-size="18" font-weight="bold">COMPILER PROGRAM &amp; TYPECHECKER INSTANTIATION</text>
  <text x="800" y="350" text-anchor="middle" font-size="16">(ts.Program, TypeChecker, Mutable AST Graph)</text>
  <text x="1260" y="305" font-size="18" font-weight="bold">104</text>
  <line x1="800" y1="370" x2="800" y2="420" stroke="#000000" stroke-width="2"/>
  <polygon points="800,420 795,410 805,410" fill="#000000"/>

  <!-- 106 -->
  <rect x="350" y="420" width="900" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="455" text-anchor="middle" font-size="18" font-weight="bold">SELECTIVE SEMANTIC FACT EXTRACTOR</text>
  <text x="800" y="480" text-anchor="middle" font-size="16">(Extracts TypeIR, Contracts, Usages, Closures)</text>
  <text x="1260" y="435" font-size="18" font-weight="bold">106</text>
  <line x1="800" y1="500" x2="800" y2="550" stroke="#000000" stroke-width="2"/>
  <polygon points="800,550 795,540 805,540" fill="#000000"/>

  <!-- 108 -->
  <rect x="300" y="550" width="1000" height="90" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="585" text-anchor="middle" font-size="18" font-weight="bold">COMPILER OBJECT ISOLATION &amp; LEAK GUARD</text>
  <text x="800" y="615" text-anchor="middle" font-size="16">(assertNoCompilerObjects: Rejects AST/TypeChecker/Method Handles)</text>
  <text x="1310" y="565" font-size="18" font-weight="bold">108</text>
  <line x1="800" y1="640" x2="800" y2="690" stroke="#000000" stroke-width="2"/>
  <polygon points="800,690 795,680 805,680" fill="#000000"/>

  <!-- 110 -->
  <rect x="350" y="690" width="900" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="725" text-anchor="middle" font-size="18" font-weight="bold">PERSISTENT RELATIONAL MATERIALIZATION</text>
  <text x="800" y="750" text-anchor="middle" font-size="16">(Atomic Transaction Commit to SQLite Database File)</text>
  <text x="1260" y="705" font-size="18" font-weight="bold">110</text>
  <line x1="800" y1="770" x2="800" y2="820" stroke="#000000" stroke-width="2"/>
  <polygon points="800,820 795,810 805,810" fill="#000000"/>

  <!-- 112 -->
  <rect x="350" y="820" width="900" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="855" text-anchor="middle" font-size="18" font-weight="bold">COMPILER-STATE DISPOSAL &amp; REFERENCE SEVERING</text>
  <text x="800" y="880" text-anchor="middle" font-size="16">(context.dispose(): Sets Program &amp; Checker to Null; Clears Maps)</text>
  <text x="1260" y="835" font-size="18" font-weight="bold">112</text>
  <line x1="800" y1="900" x2="800" y2="940" stroke="#000000" stroke-width="2"/>
  <polygon points="800,940 795,930 805,930" fill="#000000"/>

  <!-- 114 -->
  <rect x="400" y="940" width="800" height="60" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="975" text-anchor="middle" font-size="18" font-weight="bold">INGESTION PROCESS TERMINATION (OS EXIT)</text>
  <text x="1210" y="955" font-size="18" font-weight="bold">114</text>

  <!-- Process boundary arrow -->
  <line x1="800" y1="1020" x2="800" y2="1100" stroke="#000000" stroke-width="2" stroke-dasharray="8,6"/>
  <polygon points="800,1100 795,1090 805,1090" fill="#000000"/>
  <text x="815" y="1060" font-size="16" font-style="italic">Process Exit: Reclaims 100% Process Heap &amp; V8 Memory</text>

  <!-- 116 -->
  <rect x="350" y="1100" width="900" height="110" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="1135" text-anchor="middle" font-size="18" font-weight="bold">PERSISTENT INDEXED STORAGE (SQLITE FILE ON DISK)</text>
  <text x="800" y="1165" text-anchor="middle" font-size="15">(schema_metadata, type_ir_artifacts, language_contract_artifacts,</text>
  <text x="800" y="1190" text-anchor="middle" font-size="15">usage_contract_artifacts, obligation_artifacts, completeness_certificates)</text>
  <text x="1260" y="1115" font-size="18" font-weight="bold">116</text>

  <line x1="800" y1="1210" x2="800" y2="1290" stroke="#000000" stroke-width="2"/>
  <polygon points="800,1290 795,1280 805,1280" fill="#000000"/>
  <text x="815" y="1255" font-size="16" font-style="italic">Reopened Read-Only / WAL Mode by Fresh Process</text>

  <!-- 118 Container -->
  <rect x="200" y="1290" width="1200" height="780" fill="#fafafa" stroke="#000000" stroke-width="2"/>
  <text x="220" y="1320" font-size="20" font-weight="bold">INDEPENDENT SUBSEQUENT ANALYSIS CONTEXT (QUERY PROCESS)</text>
  <text x="1350" y="1320" font-size="20" font-weight="bold">118</text>

  <!-- 120 -->
  <rect x="300" y="1350" width="1000" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="1385" text-anchor="middle" font-size="18" font-weight="bold">WARM INDEXED QUERY ENGINE INITIALIZATION</text>
  <text x="800" y="1410" text-anchor="middle" font-size="16">(Opens Existing Database; Enforces Zero Program / Zero Checker Invariants)</text>
  <text x="1310" y="1365" font-size="18" font-weight="bold">120</text>
  <line x1="800" y1="1430" x2="800" y2="1480" stroke="#000000" stroke-width="2"/>
  <polygon points="800,1480 795,1470 805,1470" fill="#000000"/>

  <!-- 122 -->
  <rect x="300" y="1480" width="1000" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="1515" text-anchor="middle" font-size="18" font-weight="bold">AUTHORITATIVE COMPLETENESS CERTIFICATE GATE</text>
  <text x="800" y="1540" text-anchor="middle" font-size="16">(Verifies Pre-Computed Closure Integrity Across All 7 Closures)</text>
  <text x="1310" y="1495" font-size="18" font-weight="bold">122</text>
  <line x1="800" y1="1560" x2="800" y2="1610" stroke="#000000" stroke-width="2"/>
  <polygon points="800,1610 795,1600 805,1600" fill="#000000"/>

  <!-- 124 -->
  <rect x="300" y="1610" width="1000" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="1645" text-anchor="middle" font-size="18" font-weight="bold">INDEXED PERSISTENT ARTIFACT RETRIEVAL</text>
  <text x="800" y="1670" text-anchor="middle" font-size="16">(SQL Point Queries for Candidate Contracts &amp; Usage Sites)</text>
  <text x="1310" y="1625" font-size="18" font-weight="bold">124</text>
  <line x1="800" y1="1690" x2="800" y2="1740" stroke="#000000" stroke-width="2"/>
  <polygon points="800,1740 795,1730 805,1730" fill="#000000"/>

  <!-- 126 -->
  <rect x="300" y="1740" width="1000" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="1775" text-anchor="middle" font-size="18" font-weight="bold">PURE SEMANTIC COMPATIBILITY EVALUATION</text>
  <text x="800" y="1800" text-anchor="middle" font-size="16">(Evaluates Obligations Using Pre-Extracted DTOs Without Compiler)</text>
  <text x="1310" y="1755" font-size="18" font-weight="bold">126</text>
  <line x1="800" y1="1820" x2="800" y2="1880" stroke="#000000" stroke-width="2"/>
  <polygon points="800,1880 795,1870 805,1870" fill="#000000"/>

  <!-- 128 -->
  <rect x="350" y="1880" width="900" height="80" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="800" y="1915" text-anchor="middle" font-size="18" font-weight="bold">VERIFIED TERMINAL VERDICTS &amp; FAILURE CODES</text>
  <text x="800" y="1940" text-anchor="middle" font-size="16">(PRESERVED, VIOLATED, UNKNOWN With Witness Evidence)</text>
  <text x="1260" y="1895" font-size="18" font-weight="bold">128</text>
</svg>"""

    with open(os.path.join(DRAWINGS_SRC_DIR, 'fig1_architecture_lifecycle.svg'), 'w', encoding='utf-8') as f:
        f.write(fig1_svg)
    print("Exported fig1_architecture_lifecycle.svg")

if __name__ == '__main__':
    export_svgs()
