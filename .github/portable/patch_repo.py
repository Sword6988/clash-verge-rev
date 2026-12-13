"""Portable + size patches for Clash Verge.

1. src-tauri/src/utils/dirs.rs  - prefer <exe_dir>/data as the app home directory.
2. Cargo.toml                   - release profile: drop debug info, strip symbols.

Every patch fails loudly instead of silently producing a wrong binary.
"""

from __future__ import annotations

import pathlib
import sys

DIRS = pathlib.Path("src-tauri/src/utils/dirs.rs")
CARGO = pathlib.Path("Cargo.toml")

DIRS_OLD = """/// Uses the same platform data resolver as Tauri, including before its handle exists.
pub fn app_home_dir() -> Result<PathBuf> {
    ::dirs::data_dir()
        .map(|root| root.join(APP_ID))
        .ok_or_else(|| anyhow::anyhow!("Failed to get the app home directory"))
}"""

DIRS_NEW = """/// Uses the same platform data resolver as Tauri, including before its handle exists.
///
/// Portable mode: when a `data` directory sits next to the executable, every app
/// file (profiles, logs, backups, runtime config, instance lock) is kept inside
/// that directory instead of the system app-data folder, so the whole folder can
/// be moved to another machine with its configuration intact.
pub fn app_home_dir() -> Result<PathBuf> {
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            let portable = dir.join("data");
            if portable.is_dir() {
                return Ok(portable);
            }
        }
    }

    ::dirs::data_dir()
        .map(|root| root.join(APP_ID))
        .ok_or_else(|| anyhow::anyhow!("Failed to get the app home directory"))
}"""


def patch_dirs() -> int:
    if not DIRS.is_file():
        print(f"error: {DIRS} not found, run this from the repository root")
        return 1

    source = DIRS.read_text(encoding="utf-8")
    if DIRS_NEW in source:
        print("dirs.rs: already patched")
        return 0
    if DIRS_OLD not in source:
        print("error: anchor not found in src-tauri/src/utils/dirs.rs")
        print("upstream changed app_home_dir; resolve it manually before building")
        return 2

    DIRS.write_text(source.replace(DIRS_OLD, DIRS_NEW, 1), encoding="utf-8")
    print("dirs.rs: app_home_dir now prefers <exe_dir>/data")
    return 0


def patch_cargo() -> int:
    if not CARGO.is_file():
        print(f"error: {CARGO} not found")
        return 1

    text = CARGO.read_text(encoding="utf-8")
    head = "[profile.release]\n"
    start = text.find(head)
    if start < 0:
        print("error: [profile.release] not found in Cargo.toml")
        return 2
    body_start = start + len(head)
    next_section = text.find("\n[", body_start)
    if next_section < 0:
        next_section = len(text)
    block = text[body_start:next_section]

    if 'strip = "symbols"' in block and "debug = 0" in block:
        print("Cargo.toml: release profile already trimmed")
        return 0

    original = block
    block = block.replace('strip = "none"', 'strip = "symbols"', 1)
    block = block.replace("debug = 1", "debug = 0", 1)
    # split-debuginfo makes cargo ignore `strip`
    block = "\n".join(line for line in block.split("\n") if not line.startswith("split-debuginfo"))

    if block == original:
        print("error: release profile did not change, unexpected Cargo.toml layout")
        return 2

    CARGO.write_text(text[:body_start] + block + text[next_section:], encoding="utf-8")
    print("Cargo.toml: release profile set to debug=0, strip=symbols")
    return 0


def main() -> int:
    for fn in (patch_dirs, patch_cargo):
        code = fn()
        if code != 0:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
