"""Rebuild slopcheck.zip for claude.ai uploads.  python3 -I tests/build_zip.py

The date inside is fixed, so the same SKILL.md always gives the same file.
"""
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    entry = zipfile.ZipInfo("slopcheck/SKILL.md", (2026, 1, 1, 0, 0, 0))
    entry.external_attr = 0o644 << 16
    with zipfile.ZipFile(ROOT / "slopcheck.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(entry, (ROOT / "SKILL.md").read_bytes())
