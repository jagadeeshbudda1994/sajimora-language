"""
Sajimora Dynamic Binary Resolver
Provides dynamic, portable resolution for the Sajimora compiler CLI binary (sjm).
Order of precedence:
1. SAJIMORA_BIN environment variable.
2. Workspace target/release/sjm (or sjm.exe on Windows).
3. Workspace target/debug/sjm (or sjm.exe on Windows).
4. System PATH.
5. Fallback to existing build location.
"""

import os
import shutil

def resolve_sajimora_binary() -> str:
    # 1. Environment variable
    env_bin = os.environ.get("SAJIMORA_BIN")
    if env_bin and os.path.exists(env_bin):
        return os.path.abspath(env_bin)

    bin_name = "sjm.exe" if os.name == "nt" else "sjm"

    # 2. Workspace relative to this file (E:\sajimora)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    workspace_root = os.path.abspath(os.path.join(current_dir, ".."))

    candidates = [
        os.path.join(workspace_root, "target", "release", bin_name),
        os.path.join(workspace_root, "target", "debug", bin_name),
        # Legacy fallback if not yet compiled in new workspace
        os.path.join(r"E:\sajimora-lang", "target", "release", bin_name),
        os.path.join(r"E:\sajimora-lang", "target", "debug", bin_name),
    ]

    for c in candidates:
        if os.path.exists(c):
            return os.path.abspath(c)

    # 3. System PATH
    system_bin = shutil.which("sjm")
    if system_bin:
        return os.path.abspath(system_bin)

    return candidates[0]
