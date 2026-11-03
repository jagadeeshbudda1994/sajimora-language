import os

DRAWINGS_SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'drawings_source'))

def export_all_svgs():
    # FIG 2 SVG
    fig2_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 2200" width="1600" height="2200" style="background:#ffffff; font-family:Arial,sans-serif;">
  <text x="800" y="60" text-anchor="middle" font-size="24" font-weight="bold">FIG. 2: CONVENTIONAL MONOLITHIC PATH VS. PHASE 5 PERSISTENT PATH</text>
  
  <!-- Left: Conventional 200 -->
  <rect x="100" y="110" width="680" height="1980" fill="#fff8f8" stroke="#000000" stroke-width="2"/>
  <text x="120" y="145" font-size="20" font-weight="bold">CONVENTIONAL MONOLITHIC EXECUTION (200)</text>
  <text x="120" y="175" font-size="16" font-style="italic">(Observed Baseline Attempt on Zod Workload)</text>

  <rect x="140" y="220" width="600" height="90" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="440" y="255" text-anchor="middle" font-size="17" font-weight="bold">PARENT COMMIT INGESTION</text>
  <text x="440" y="285" text-anchor="middle" font-size="15">(Builds Full TypeScript Program 1 in Heap)</text>
  <text x="746" y="235" font-size="17" font-weight="bold">202</text>
  <line x1="440" y1="310" x2="440" y2="380" stroke="#000000" stroke-width="2"/>
  <polygon points="440,380 435,370 445,370" fill="#000000"/>

  <rect x="140" y="380" width="600" height="100" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="440" y="415" text-anchor="middle" font-size="17" font-weight="bold">CANDIDATE COMMIT INGESTION</text>
  <text x="440" y="445" text-anchor="middle" font-size="15">(Builds Full TypeScript Program 2 in Heap;</text>
  <text x="440" y="465" text-anchor="middle" font-size="15">Both Dual Programs Retained in Heap)</text>
  <text x="746" y="395" font-size="17" font-weight="bold">204</text>
  <line x1="440" y1="480" x2="440" y2="550" stroke="#000000" stroke-width="2"/>
  <polygon points="440,550 435,540 445,540" fill="#000000"/>

  <rect x="140" y="550" width="600" height="130" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="440" y="585" text-anchor="middle" font-size="17" font-weight="bold">MONOLITHIC COMPILER ACCUMULATION</text>
  <text x="440" y="615" text-anchor="middle" font-size="14">(Retains ts.Program, TypeChecker, AST nodes,</text>
  <text x="440" y="635" text-anchor="middle" font-size="14">symbol tables, source file text caches,</text>
  <text x="440" y="655" text-anchor="middle" font-size="14">application closure maps concurrently in RAM)</text>
  <text x="746" y="565" font-size="17" font-weight="bold">206</text>
  <line x1="440" y1="680" x2="440" y2="760" stroke="#000000" stroke-width="2"/>
  <polygon points="440,760 435,750 445,750" fill="#000000"/>

  <rect x="140" y="760" width="600" height="130" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="440" y="795" text-anchor="middle" font-size="17" font-weight="bold">CROSS-REVISION ANALYSIS ATTEMPT</text>
  <text x="440" y="825" text-anchor="middle" font-size="15">(Evaluates Compatibility While Heap Retains</text>
  <text x="440" y="845" text-anchor="middle" font-size="15">Both Full Compiler AST Graphs)</text>
  <text x="746" y="775" font-size="17" font-weight="bold">208</text>
  <line x1="440" y1="890" x2="440" y2="970" stroke="#000000" stroke-width="2"/>
  <polygon points="440,970 435,960 445,960" fill="#000000"/>

  <rect x="140" y="970" width="600" height="180" fill="#eeeeee" stroke="#000000" stroke-width="3"/>
  <text x="160" y="1005" font-size="20" font-weight="bold">FATAL V8 HEAP EXHAUSTION (CRASH)</text>
  <text x="160" y="1040" font-size="16">• V8 Managed Heap Limit Exceeded (&gt;4 GB)</text>
  <text x="160" y="1070" font-size="16">• Process Aborted After 234,458 ms</text>
  <text x="160" y="1100" font-size="16">• Downstream Query Suite Failed Completely</text>
  <text x="160" y="1130" font-size="15">• Continuous Peak RSS Sampling Incomplete</text>
  <text x="746" y="985" font-size="17" font-weight="bold">210</text>

  <!-- Right: Phase 5 220 -->
  <rect x="820" y="110" width="680" height="1980" fill="#f6faff" stroke="#000000" stroke-width="2"/>
  <text x="840" y="145" font-size="20" font-weight="bold">PHASE 5 DECOUPLED PERSISTENT PATH (220)</text>
  <text x="840" y="175" font-size="16" font-style="italic">(Verified Empirical Experiment on Zod Workload)</text>

  <rect x="860" y="220" width="600" height="90" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="255" text-anchor="middle" font-size="17" font-weight="bold">INGESTION CONTEXT 1</text>
  <text x="1160" y="285" text-anchor="middle" font-size="15">(Extracts Parent &amp; Candidate Semantic Facts)</text>
  <text x="1466" y="235" font-size="17" font-weight="bold">222</text>
  <line x1="1160" y1="310" x2="1160" y2="380" stroke="#000000" stroke-width="2"/>
  <polygon points="1160,380 1155,370 1165,370" fill="#000000"/>

  <rect x="860" y="380" width="600" height="100" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="415" text-anchor="middle" font-size="17" font-weight="bold">SELECTIVE PERSISTENT ARTIFACT COMMIT</text>
  <text x="1160" y="445" text-anchor="middle" font-size="15">(Writes Contracts, TypeIR, Usages to SQLite;</text>
  <text x="1160" y="465" text-anchor="middle" font-size="15">Validated by assertNoCompilerObjects Guard)</text>
  <text x="1466" y="395" font-size="17" font-weight="bold">224</text>
  <line x1="1160" y1="480" x2="1160" y2="550" stroke="#000000" stroke-width="2"/>
  <polygon points="1160,550 1155,540 1165,540" fill="#000000"/>

  <rect x="860" y="550" width="600" height="130" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="585" text-anchor="middle" font-size="17" font-weight="bold">COMPILER-STATE RELEASE &amp; PROCESS EXIT</text>
  <text x="1160" y="615" text-anchor="middle" font-size="14">(context.dispose(): Sets program/checker to null;</text>
  <text x="1160" y="635" text-anchor="middle" font-size="14">Ingestion Process Terminates; 100% Heap Reclaimed;</text>
  <text x="1160" y="655" text-anchor="middle" font-size="14">Disk Artifact zod-phase5-patent-evidence.db: 307 KB)</text>
  <text x="1466" y="565" font-size="17" font-weight="bold">226</text>
  <line x1="1160" y1="680" x2="1160" y2="760" stroke="#000000" stroke-width="2"/>
  <polygon points="1160,760 1155,750 1165,750" fill="#000000"/>

  <rect x="860" y="760" width="600" height="120" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="795" text-anchor="middle" font-size="17" font-weight="bold">CLEAN SUBSEQUENT PROCESS SPAWNED</text>
  <text x="1160" y="825" text-anchor="middle" font-size="15">(Fresh Node.js Process Reopens Existing SQLite File;</text>
  <text x="1160" y="845" text-anchor="middle" font-size="15">Initial Memory: RSS ~126.1 MB, Heap ~46.7 MB)</text>
  <text x="1466" y="775" font-size="17" font-weight="bold">228</text>
  <line x1="1160" y1="880" x2="1160" y2="950" stroke="#000000" stroke-width="2"/>
  <polygon points="1160,950 1155,940 1165,940" fill="#000000"/>

  <rect x="860" y="950" width="600" height="120" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="985" text-anchor="middle" font-size="17" font-weight="bold">WARM QUERY 1 EXECUTION</text>
  <text x="1160" y="1015" text-anchor="middle" font-size="14">(Duration: 15.39 ms | RSS: 126.99 MB | Heap: 47.42 MB;</text>
  <text x="1160" y="1035" text-anchor="middle" font-size="14">Zero Programs Built, Zero TypeCheckers Created)</text>
  <text x="1466" y="965" font-size="17" font-weight="bold">230</text>
  <line x1="1160" y1="1070" x2="1160" y2="1140" stroke="#000000" stroke-width="2"/>
  <polygon points="1160,1140 1155,1130 1165,1130" fill="#000000"/>

  <rect x="860" y="1140" width="600" height="120" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="1175" text-anchor="middle" font-size="17" font-weight="bold">WARM QUERY 2 EXECUTION</text>
  <text x="1160" y="1205" text-anchor="middle" font-size="14">(Duration: 6.60 ms | RSS: 127.59 MB | Heap: 47.96 MB;</text>
  <text x="1160" y="1225" text-anchor="middle" font-size="14">Zero Programs Built, Zero TypeCheckers Created)</text>
  <text x="1466" y="1155" font-size="17" font-weight="bold">232</text>
  <line x1="1160" y1="1260" x2="1160" y2="1330" stroke="#000000" stroke-width="2"/>
  <polygon points="1160,1330 1155,1320 1165,1320" fill="#000000"/>

  <rect x="860" y="1330" width="600" height="120" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="1365" text-anchor="middle" font-size="17" font-weight="bold">WARM QUERY 3 EXECUTION</text>
  <text x="1160" y="1395" text-anchor="middle" font-size="14">(Duration: 5.02 ms | RSS: 128.10 MB | Heap: 48.43 MB;</text>
  <text x="1160" y="1415" text-anchor="middle" font-size="14">Zero Programs Built, Zero TypeCheckers Created)</text>
  <text x="1466" y="1345" font-size="17" font-weight="bold">234</text>
  <line x1="1160" y1="1450" x2="1160" y2="1530" stroke="#000000" stroke-width="2"/>
  <polygon points="1160,1530 1155,1520 1165,1520" fill="#000000"/>

  <rect x="860" y="1530" width="600" height="180" fill="#ffffff" stroke="#000000" stroke-width="2"/>
  <text x="1160" y="1565" text-anchor="middle" font-size="17" font-weight="bold">VERIFIED ARCHITECTURAL OUTCOME</text>
  <text x="880" y="1595" font-size="15">• Zero Runtime Crashes Across All Queries</text>
  <text x="880" y="1620" font-size="15">• Successive Latencies: 15.39 ms -> 6.60 ms -> 5.02 ms</text>
  <text x="880" y="1645" font-size="15">• Stable Managed Heap Used: ~47.4 MB to 48.4 MB</text>
  <text x="880" y="1670" font-size="15">• Stable Process RSS: ~127.0 MB to 128.1 MB</text>
  <text x="880" y="1695" font-size="15">• Post-GC Heap: 38.98 MB | Post-GC RSS: 129.28 MB</text>
  <text x="1466" y="1545" font-size="17" font-weight="bold">236</text>
</svg>"""

    with open(os.path.join(DRAWINGS_SRC_DIR, 'fig2_execution_comparison.svg'), 'w', encoding='utf-8') as f:
        f.write(fig2_svg)
    print("Exported fig2_execution_comparison.svg")

if __name__ == '__main__':
    export_all_svgs()
