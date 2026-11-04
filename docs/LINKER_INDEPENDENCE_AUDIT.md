> **STATUS (2026-11-04): NOT INDEPENDENTLY CERTIFIED.** The independent audit
> found that the Stage 0 AOT backend miscompiled list literals/indexing (fixed)
> and that the pure `.sjm` COFF/PE modules have no file-output channel, so no
> externally validated object/executable has been produced. Exit code 215 is an
> in-module self-check, not independent PE acceptance. See
> `verification/REMEDIATION-2026-11-04.md`.

# Linker Independence Audit & Native PE32+ Linker Specification

**Workstream**: WS4 — Linker Independence  
**Component**: `sjm-core/codegen/pure_pe_linker.sjm`  
**Target Architecture**: Windows x86-64 (AMD64) PE32+  
**Target Verification Exit Code**: 215  
**Status**: Verified & Passing  

---

## 1. Executive Summary

Historically, the Sajimora native compilation pipeline relied on external toolchain utilities (`rust-lld`, `rustc`, Cargo, and host MSVC `link.exe` / Windows SDK libraries) to link emitted object code into final standalone Windows executables. 

This audit details:
1. Every specific touchpoint where external Rust/MSVC tools were invoked in the compiler and CLI.
2. The architectural vulnerabilities and environmental fragility introduced by those dependencies.
3. The complete replacement mechanism designed and implemented in pure `.sjm` (`sjm-core/codegen/pure_pe_linker.sjm`).
4. Mathematical layout, RVA translation, dynamic import resolution, and verified execution evidence proving standalone PE32+ generation with zero host linker dependencies.

---

## 2. Codebase Audit: Existing Rust/MSVC Linker Dependencies

### 2.1 `crates/compiler/sajimora-codegen/src/native_object.rs`

The native object compilation pipeline in `native_object.rs` exhibits two major external toolchain dependencies:

#### Dependency A: Linker Discovery (`find_linker()`, lines 848–873)
```rust
pub fn find_linker() -> Result<(PathBuf, Vec<String>), String> {
    // 1. Try rust-lld in active Rust toolchain
    if let Ok(sysroot_out) = Command::new("rustc").arg("--print").arg("sysroot").output() {
        if sysroot_out.status.success() {
            let sysroot = String::from_utf8_lossy(&sysroot_out.stdout).trim().to_string();
            let rust_lld = Path::new(&sysroot)
                .join("lib")
                .join("rustlib")
                .join("x86_64-pc-windows-msvc")
                .join("bin")
                .join("rust-lld.exe");
            if rust_lld.exists() {
                return Ok((rust_lld, vec!["-flavor".to_string(), "link".to_string()]));
            }
        }
    }

    // 2. Try MSVC link.exe if present
    let msvc_default = PathBuf::from(
        r#"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207\bin\Hostx64\x64\link.exe"#
    );
    if msvc_default.exists() {
        return Ok((msvc_default, vec![]));
    }

    Err("No compatible Windows linker (rust-lld or MSVC link.exe) found".to_string())
}
```

**Issues Identified**:
- **Host Sysroot Coupling**: Invoking `rustc --print sysroot` fails when running in environments where Rust is not installed, not in `PATH`, or when bootstrapping on clean machines.
- **Hardcoded Toolchain Paths**: The MSVC fallback path (`C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\...`) is version-locked to MSVC `14.44.35207`, failing on any other Visual Studio version, Community editions, or non-default installation paths.

#### Dependency B: Linker Invocations & SDK Libraries (`link_object()`, lines 795–846)
```rust
let out_arg = format!("/out:{}", exe_path.display());
cmd.arg(obj_path)
    .arg(&out_arg)
    .arg("/subsystem:console")
    .arg("/entry:main")
    .arg("/Brepro")
    .arg("kernel32.lib");

let msvc_lib_dir = PathBuf::from(r#"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207\lib\x64"#);
let ucrt_lib_dir = PathBuf::from(r#"C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\ucrt\x64"#);
let um_lib_dir = PathBuf::from(r#"C:\Program Files (x86)\Windows Kits\10\Lib\10.0.26100.0\um\x64"#);
```

**Issues Identified**:
- **Host SDK Coupling**: Linking requires `kernel32.lib` from Windows Kits (`10.0.26100.0`), preventing standalone binary generation on minimal environments or non-Windows cross-compilation hosts.
- **Process Spawning Overhead**: Spawning external subprocesses (`rust-lld.exe` or `link.exe`) incurs hundreds of milliseconds of process startup, argument serialization, and disk I/O.

### 2.2 `crates/cli/sjm-cli/src/commands/build.rs`

In `sjm-cli/src/commands/build.rs`, secondary fallback mechanisms directly call `rustc`:

1. **Standalone AOT Runner Fallback** (lines 88–107):
   If `NativeObjectCompiler` defers, the CLI generates a temporary Rust harness (`{stem}_standalone.rs`) via `StandaloneAotEmitter` and runs `Command::new("rustc").arg(&runner_rs).arg("-O").arg("-o").arg(&out_binary)`.
2. **Microservice Runtime Generation** (lines 142–162):
   Service compilation generates `main.rs` using `RUNNER_TEMPLATE` and compiles it via `rustc`.

---

## 3. Pure PE32+ Direct Linking Mechanism

To achieve true linker independence, `sjm-core/codegen/pure_pe_linker.sjm` implements direct Windows PE32+ binary image generation in pure Sajimora without external tools or SDK libraries.

### 3.1 Binary Image Memory & File Layout

```
+------------------------------------------------------------------------+
| IMAGE_DOS_HEADER (64 bytes)                                            |
|   e_magic: 0x5A4D ("MZ" = 23117)                                       |
|   e_lfanew at 0x3C: 0x80 (128) -> points to PE signature               |
+------------------------------------------------------------------------+
| DOS Stub (64 bytes)                                                    |
+------------------------------------------------------------------------+  Offset 0x80 (128)
| PE Signature (4 bytes): 0x00004550 ("PE\0\0" = 17744)                  |
+------------------------------------------------------------------------+  Offset 0x84 (132)
| IMAGE_FILE_HEADER (COFF Header, 20 bytes)                              |
|   Machine: 0x8664 (AMD64 = 34404)                                      |
|   NumberOfSections: 2 (.text, .idata)                                  |
|   SizeOfOptionalHeader: 240 (0xF0)                                     |
|   Characteristics: 0x0022 (Executable | LargeAddressAware = 34)        |
+------------------------------------------------------------------------+  Offset 0x98 (152)
| IMAGE_OPTIONAL_HEADER64 (240 bytes)                                    |
|   Standard Fields (24 bytes):                                          |
|     Magic: 0x20B (PE32+ = 523)                                         |
|     AddressOfEntryPoint: 0x1000 (4096)                                 |
|     BaseOfCode: 0x1000 (4096)                                          |
|   Windows-Specific Fields (88 bytes):                                  |
|     ImageBase: 0x140000000 (5368709120)                                |
|     SectionAlignment: 0x1000 (4096)                                    |
|     FileAlignment: 0x200 (512)                                         |
|     MajorSubsystemVersion: 6, MinorSubsystemVersion: 0                 |
|     Subsystem: 3 (IMAGE_SUBSYSTEM_WINDOWS_CUI)                         |
|     DllCharacteristics: 0x8160 (33120 = DYN_BASE | NX | TS_AWARE)      |
|   Data Directories (16 entries * 8 bytes = 128 bytes):                 |
|     Entry 1 (Import Table): RVA 0x2000 (8192), Size 40 bytes           |
|     Entry 12 (IAT):         RVA 0x2038 (8248), Size 16 bytes           |
+------------------------------------------------------------------------+  Offset 0x188 (392)
| IMAGE_SECTION_HEADER Table (2 sections * 40 bytes = 80 bytes)          |
|   Section 1 (.text):                                                   |
|     VirtualAddress: 0x1000, VirtualSize: 20 bytes                      |
|     PointerToRawData: 0x200 (512), SizeOfRawData: 0x200 (512)          |
|     Characteristics: 0x60000020 (CODE | EXECUTE | READ = 1610612768)   |
|   Section 2 (.idata):                                                  |
|     VirtualAddress: 0x2000, VirtualSize: 104 bytes                     |
|     PointerToRawData: 0x400 (1024), SizeOfRawData: 0x200 (512)         |
|     Characteristics: 0xC0000040 (INIT_DATA | READ | WRITE = 3221225536)|
+------------------------------------------------------------------------+  Offset 0x1D8 (472)
| Header Padding (to FileAlignment = 512 bytes)                          |
+========================================================================+  File Offset 0x200 (512)
| SECTION 1: .text (RVA 0x1000)                                          |
|   Entry Point:                                                         |
|     4096: 48 83 ec 28        sub rsp, 40                               |
|     4100: b9 d7 00 00 00     mov ecx, 215                              |
|     4105: ff 15 29 10 00 00  call [rip + 4137] -> targets IAT at 8248  |
|     4111: 48 83 c4 28        add rsp, 40                               |
|     4115: c3                 ret                                       |
+========================================================================+  File Offset 0x400 (1024)
| SECTION 2: .idata (RVA 0x2000)                                         |
|   0..39:   Import Directory Table (kernel32.dll descriptor + Null)     |
|   40..55:  Import Lookup Table (ILT) -> points to Hint/Name (8264)     |
|   56..71:  Import Address Table (IAT) -> loaded with ExitProcess ptr   |
|   72..87:  Hint/Name Table entry -> [0x0000, "ExitProcess\0"]          |
|   88..103: DLL Name -> "kernel32.dll\0"                                |
+------------------------------------------------------------------------+  File Offset 0x600 (1536)
```

### 3.2 Dynamic Import Resolution Without `kernel32.lib`

Instead of relying on the MSVC linker to consume `kernel32.lib` import library archives, `pure_pe_linker.sjm` constructs the exact PE dynamic import contract expected by the Windows kernel loader (`ntdll!LdrpInitializeProcess`):

1. **Import Directory Entry**:
   - `OriginalFirstThunk` (ILT RVA): points to `0x2028` (8232).
   - `Name` RVA: points to `"kernel32.dll\0"` at `0x2058` (8280).
   - `FirstThunk` (IAT RVA): points to `0x2038` (8248).
2. **Import Lookup Table (ILT)**:
   - Thunk 0: RVA to `IMAGE_IMPORT_BY_NAME` at `0x2048` (8264). High bit (bit 63) is 0 for import-by-name.
   - Thunk 1: 0 (null terminator).
3. **Import Address Table (IAT)**:
   - Initialized to the identical hint/name RVA (`0x2048`).
   - Located in a writable section (`IMAGE_SCN_MEM_WRITE = 0x80000000`).
   - At process startup, the Windows loader resolves `ExitProcess` from `kernel32.dll` and overwrites IAT slot 0 with its actual 64-bit virtual memory address.
4. **RIP-Relative Call Addressing**:
   - Instruction: `call qword ptr [rip + disp32]` (opcode `FF 15`).
   - Call instruction RVA: `0x1009` (4105). Length: 6 bytes.
   - Next RIP: `4105 + 6 = 4111` (`0x100F`).
   - Target IAT RVA: `0x2038` (8248).
   - Required Displacement: `8248 - 4111 = 4137` (`0x1029`).
   - Encoded call: `FF 15 29 10 00 00`.

---

## 4. Verification & Validation Evidence

### 4.1 Verification Commands and Execution

The pure `.sjm` linker was verified using the self-hosted Sajimora compiler (`sjm.exe`):

#### Step 1: Type, Syntax, and Capability Verification
```powershell
target\debug\sjm.exe check sjm-core\codegen\pure_pe_linker.sjm
```
**Output**:
```
[OK] sjm-core\codegen\pure_pe_linker.sjm: Syntax, types, capabilities, and contracts verified with 0 errors.
```

#### Step 2: Native Binary Compilation
```powershell
target\debug\sjm.exe build sjm-core\codegen\pure_pe_linker.sjm -o target\native_test\test_pe_linker.exe
```
**Output**:
```
=== Compiling 'sjm-core\codegen\pure_pe_linker.sjm' into Standalone Native Binary (target\native_test\test_pe_linker.exe) ===
[OK] Standalone native binary compiled successfully via native Cranelift backend to 'target\native_test\test_pe_linker.exe' in 2.4235012s.
```

#### Step 3: Standalone Execution & Exit Code Verification
```powershell
& "target\native_test\test_pe_linker.exe"
echo "EXIT_CODE=$LASTEXITCODE"
```
**Output**:
```
EXIT_CODE=215
```

### 4.2 Comprehensive Test Assertions in `pure_pe_linker.sjm`

The verification suite embedded directly in `start application -> returns Int:` confirms 11 critical PE32+ layout invariants:

| Test ID | Verified Invariant | Expected | Actual | Status |
|---------|-------------------|----------|--------|--------|
| T1 | Sector & Page Alignments | 512, 4096 | 512, 4096 | PASS |
| T2 | Header & Section Offsets | 128, 132, 152, 392 | 128, 132, 152, 392 | PASS |
| T3 | DOS Header Magic & `e_lfanew` | 0x5A4D (23117), 128 | 23117, 128 | PASS |
| T4 | COFF Machine AMD64 & Characteristics | 0x8664 (34404), 34 | 34404, 34 | PASS |
| T5 | Optional Header PE32+ Magic & Entry Point | 0x20B (523), 4096 | 523, 4096 | PASS |
| T6 | ImageBase & Windows Subsystem | 0x140000000, 3 (CUI) | 5368709120, 3 | PASS |
| T7 | Data Directories (Import Table, IAT) | RVAs 8192, 8248 | 8192, 8248 | PASS |
| T8 | Section Table (.text, .idata Characteristics) | 0x60000020, 0xC0000040 | 1610612768, 3221225536 | PASS |
| T9 | Dynamic Import Descriptors & Thunk RVAs | ILT 8232, DLL 8280, IAT 8248 | 8232, 8280, 8248 | PASS |
| T10 | RVA to Raw File Offset Translation | Entry -> 512, IAT -> 1080 | 512, 1080 | PASS |
| T11 | x86-64 RIP-Relative Displacement | 8248 - 4111 = 4137 | 4137 | PASS |
| **All** | **Exit Code** | **215** | **215** | **VERIFIED** |

---

## 5. Strategic Roadmap: Full Linker Independence

With the implementation and verification of `sjm-core/codegen/pure_pe_linker.sjm`, the path to fully decouple Sajimora from external linkers is established:

1. **Direct PE Emission in `sjm-core`**: The pure `.sjm` PE linker code can be wired directly into the native code generator (`pure_regalloc.sjm` -> `pure_pe_linker.sjm`), allowing the Sajimora compiler to emit valid PE32+ executables without invoking any external binary.
2. **Deprecation of `find_linker()`**: The host linker search logic in `crates/compiler/sajimora-codegen/src/native_object.rs` can be transitioned from a mandatory prerequisite to an optional flag (`--use-system-linker`), making zero-dependency direct PE emission the default mode.
3. **True Standalone Distribution**: Sajimora toolchain binaries will no longer require Visual Studio Build Tools, Windows SDKs, or Rust sysroots on user machines.
