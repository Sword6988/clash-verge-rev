"""Make Clash Verge use a `data` folder next to the executable when one exists.

Only one function resolves the application home directory, so this single patch
covers profiles, logs, backups, runtime config and the single-instance lock.
Fails loudly instead of silently building a non-portable binary.
"""

from __future__ import annotations

import pathlib
import sys

TARGET = pathlib.Path("src-tauri/src/utils/dirs.rs")

OLD = """/// Uses the same platform data resolver as Tauri, including before its handle exists.
pub fn app_home_dir() -> Result<PathBuf> {
    ::dirs::data_dir()
        .map(|root| root.join(APP_ID))
        .ok_or_else(|| anyhow::anyhow!("Failed to get the app home directory"))
}"""

NEW = """/// Uses the same platform data resolver as Tauri, including before its handle exists.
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


def main() -> int:
    if not TARGET.is_file():
        print(f"error: {TARGET} not found, run this from the repository root")
        return 1

    source = TARGET.read_text(encoding="utf-8")

    if NEW in source:
        print("already patched, nothing to do")
        return 0

    if OLD not in source:
        print("error: anchor not found in src-tauri/src/utils/dirs.rs")
        print("upstream changed app_home_dir; resolve it manually before building")
        return 2

    TARGET.write_text(source.replace(OLD, NEW, 1), encoding="utf-8")
    print("patched src-tauri/src/utils/dirs.rs: app_home_dir prefers <exe_dir>/data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
