"""Portable + size patches for Clash Verge.

1. src-tauri/src/utils/dirs.rs  - prefer <exe_dir>/data as the app home directory.
2. Cargo.toml                   - release profile: drop debug info, strip symbols.
3. src-tauri/src/lib.rs         - point WebView2 at the runtime shipped next to the exe.

Every patch fails loudly instead of silently producing a wrong binary.
"""

from __future__ import annotations

import pathlib
import sys

DIRS = pathlib.Path("src-tauri/src/utils/dirs.rs")
CARGO = pathlib.Path("Cargo.toml")
LIB = pathlib.Path("src-tauri/src/lib.rs")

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


LIB_OLD = """pub fn run() -> std::process::ExitCode {
"""

# First attempt, superseded: setting the variable from inside the process is too late,
# the WebView2 loader snapshots the environment during CRT init (before main runs).
LIB_V1 = """pub fn run() -> std::process::ExitCode {
    // Portable build: when a WebView2 fixed runtime ships next to the executable,
    // point the WebView2 loader at it before any window (and thus WebView2) exists.
    #[cfg(windows)]
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            let bundled = dir.join("webview2");
            if bundled.join("msedgewebview2.exe").is_file() {
                // SAFETY: set before the webview is created and before any other thread
                // is started, so no concurrent reader of the process environment exists.
                unsafe { std::env::set_var("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER", &bundled) };
            }
        }
    }

"""

LIB_NEW = """pub fn run() -> std::process::ExitCode {
    // Portable build: a WebView2 fixed runtime shipped next to the executable must be
    // announced through the environment *before* this process starts, because the
    // WebView2 loader snapshots the environment while the CRT initialises, which
    // happens earlier than this function. Re-execute ourselves once with the variable
    // set (exactly what a launcher script would do), then leave the child running.
    #[cfg(windows)]
    if std::env::var_os("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER").is_none() {
        if let Ok(exe) = std::env::current_exe() {
            if let Some(dir) = exe.parent() {
                let bundled = dir.join("webview2");
                if bundled.join("msedgewebview2.exe").is_file() {
                    let relaunch = std::process::Command::new(&exe)
                        .env("WEBVIEW2_BROWSER_EXECUTABLE_FOLDER", &bundled)
                        .args(std::env::args_os().skip(1))
                        .spawn();
                    if relaunch.is_ok() {
                        return std::process::ExitCode::SUCCESS;
                    }
                }
            }
        }
    }

"""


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


def patch_lib_webview2() -> int:
    if not LIB.is_file():
        print(f"error: {LIB} not found, run this from the repository root")
        return 1

    source = LIB.read_text(encoding="utf-8")
    if LIB_NEW in source:
        print("lib.rs: already patched")
        return 0
    if LIB_V1 in source:
        LIB.write_text(source.replace(LIB_V1, LIB_NEW, 1), encoding="utf-8")
        print("lib.rs: upgraded to relaunch-based WebView2 selection")
        return 0
    if source.count(LIB_OLD) != 1:
        print("error: anchor not unique in src-tauri/src/lib.rs")
        print("upstream changed run(); resolve it manually before building")
        return 2

    LIB.write_text(source.replace(LIB_OLD, LIB_NEW, 1), encoding="utf-8")
    print("lib.rs: WebView2 prefers <exe_dir>/webview2 when present")
    return 0


def main() -> int:
    for fn in (patch_dirs, patch_lib_webview2, patch_cargo):
        code = fn()
        if code != 0:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
