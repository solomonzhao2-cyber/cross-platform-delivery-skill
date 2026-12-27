#!/usr/bin/env python3
"""Verify cross-platform release ZIP archives before shipping to Windows/macOS users."""

from __future__ import annotations

import pathlib
import sys
import zipfile

ILLEGAL_WIN_CHARS = set('<>:"|?*')
UTF8_FLAG = 0x0800
UTF8_BOM = b"\xef\xbb\xbf"
MAX_REL_PATH_LEN = 180


def verify_zip(zip_path: pathlib.Path) -> list[str]:
    errors: list[str] = []

    if not zip_path.is_file():
        return [f"Archive not found: {zip_path}"]

    try:
        zf = zipfile.ZipFile(zip_path, "r")
    except zipfile.BadZipFile as exc:
        return [f"Invalid ZIP file: {exc}"]

    with zf:
        bad_member = zf.testzip()
        if bad_member is not None:
            errors.append(f"CRC check failed on member: {bad_member}")

        infos = zf.infolist()
        if not infos:
            errors.append("ZIP archive is empty")
            return errors

        for info in infos:
            name = info.filename
            parts = name.split("/")
            basename = parts[-1] if parts[-1] else (parts[-2] if len(parts) >= 2 else "")

            # 1. Path traversal / absolute path / backslash separator
            if name.startswith(("/", "\\")) or "\\" in name or ".." in parts:
                errors.append(f"Unsafe path (absolute, traversal, or backslash): {name}")

            # 2. macOS junk files
            if "__MACOSX" in parts or basename == ".DS_Store" or basename.startswith("._"):
                errors.append(f"macOS junk entry found: {name}")

            # 3. UTF-8 flag (0x0800) for non-ASCII names
            if not name.isascii() and not (info.flag_bits & UTF8_FLAG):
                errors.append(f"Missing UTF-8 flag (0x0800) on non-ASCII entry: {name}")

            # 4. Windows illegal characters
            if any(ch in ILLEGAL_WIN_CHARS for ch in name):
                errors.append(f"Illegal Windows filename character in: {name}")

            # 5. Symlinks
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                errors.append(f"Symlink entry not allowed: {name}")

            # 6. Path length margin for Windows MAX_PATH (260)
            if len(name) >= MAX_REL_PATH_LEN:
                errors.append(f"Path too long ({len(name)} >= {MAX_REL_PATH_LEN}): {name}")

            if info.is_dir():
                continue

            # 7. .bat / .cmd format: ASCII-safe, CRLF, NO BOM
            if basename.lower().endswith((".bat", ".cmd")):
                raw = zf.read(name)
                if raw.startswith(UTF8_BOM):
                    errors.append(f"Batch file must NOT have UTF-8 BOM: {name}")
                elif not raw.isascii():
                    errors.append(f"Batch file must be pure ASCII (no non-ASCII/Chinese chars): {name}")
                if b"\n" in raw.replace(b"\r\n", b""):
                    errors.append(f"Batch file must use CRLF line endings: {name}")

            # 8. User guide (00_*.txt): CRLF + UTF-8 BOM for Windows Notepad
            elif basename.startswith("00_") and basename.lower().endswith(".txt"):
                raw = zf.read(name)
                if not raw.startswith(UTF8_BOM):
                    errors.append(f"Guide .txt file must have UTF-8 BOM: {name}")
                if b"\n" in raw.replace(b"\r\n", b""):
                    errors.append(f"Guide .txt file must use CRLF line endings: {name}")

        # 9. Single pure-ASCII top-level folder wrapper (excluding already-flagged macOS junk / backslash entries)
        non_junk = [
            info.filename
            for info in infos
            if "\\" not in info.filename
            and info.filename.split("/")[0] != "__MACOSX"
            and info.filename != ".DS_Store"
        ]
        if non_junk:
            bare_root = [n for n in non_junk if "/" not in n]
            if bare_root:
                errors.append(
                    f"Root-level bare file(s) not wrapped in a top-level folder: {', '.join(bare_root[:3])}"
                )
            else:
                roots = sorted({n.split("/")[0] for n in non_junk})
                if len(roots) != 1 or roots[0] in {"", "."} or not roots[0].isascii():
                    errors.append(
                        f"Archive must wrap all files in a single pure-ASCII top-level folder, found: {roots}"
                    )

        # 10. Bundled Windows Python integrity: require vcruntime140.dll and reject Linux/macOS native libs
        file_names_lower = [info.filename.lower() for info in infos if not info.is_dir()]
        if any(n.endswith("/python.exe") or n == "python.exe" for n in file_names_lower):
            if not any(n.endswith("/vcruntime140.dll") or n == "vcruntime140.dll" for n in file_names_lower):
                errors.append("Missing vcruntime140.dll in Windows Python bundle")
            foreign_libs = [n for n in file_names_lower if n.endswith((".so", ".dylib"))]
            if foreign_libs:
                errors.append(
                    f"Non-Windows native library (.so/.dylib) found in Windows bundle: {', '.join(foreign_libs[:3])}"
                )

    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[1] in {"-h", "--help"}:
        print("Usage: python3 scripts/verify_release_zip.py <path/to/release.zip>")
        return 0 if (len(argv) == 2 and argv[1] in {"-h", "--help"}) else 2

    zip_path = pathlib.Path(argv[1])
    errors = verify_zip(zip_path)
    if errors:
        print(f"[FAIL] {zip_path} ({len(errors)} issue(s) found):")
        for idx, err in enumerate(errors, 1):
            print(f"  {idx}. {err}")
        return 1

    with zipfile.ZipFile(zip_path, "r") as zf:
        count = len(zf.infolist())
    print(f"[PASS] {zip_path} ({count} entries verified, all checks passed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
