r"""
Unzip all .zip files in ProtonDrivePhotos\downloads\ to ProtonDrivePhotos\unzipped\
Each zip is extracted into its own subfolder: unzipped\<zip_stem>\

Run from anywhere:
    python unzip_all.py

Progress is printed to console and written to unzip_progress.log
"""

import zipfile
import shutil
from pathlib import Path
from datetime import datetime
import sys
import traceback

BASE = Path(r"C:\Users\mitch\Downloads\ProtonDrivePhotos")
DOWNLOADS_DIR = BASE / "downloads"
UNZIPPED_DIR = BASE / "unzipped"
LOG_FILE = BASE / "unzip_progress.log"

SKIP_FILES = {".gitkeep"}


def log(msg: str, also_print: bool = True):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    if also_print:
        print(line, flush=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def human_size(n_bytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n_bytes < 1024:
            return f"{n_bytes:.1f} {unit}"
        n_bytes /= 1024
    return f"{n_bytes:.1f} TB"


def extract_zip(zip_path: Path, dest_root: Path) -> dict:
    stem = zip_path.stem  # e.g. "2026-01_January"
    dest = dest_root / stem

    if dest.exists():
        # Count existing files to decide if it's already fully extracted
        existing = sum(1 for _ in dest.rglob("*") if _.is_file())
        if existing > 0:
            log(f"  SKIP (already extracted, {existing} files present): {stem}")
            return {"status": "skipped", "files": existing}

    dest.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            members = zf.infolist()
            total = len(members)
            log(f"  Extracting {total} items from {zip_path.name} ({human_size(zip_path.stat().st_size)}) ...")
            for i, member in enumerate(members, 1):
                zf.extract(member, dest)
                if i % 100 == 0 or i == total:
                    pct = 100 * i // total
                    log(f"    {i}/{total} ({pct}%)", also_print=(i == total or i % 500 == 0))
        file_count = sum(1 for _ in dest.rglob("*") if _.is_file())
        log(f"  DONE: {stem} -> {file_count} files")
        return {"status": "ok", "files": file_count}
    except Exception as e:
        log(f"  ERROR extracting {zip_path.name}: {e}")
        traceback.print_exc()
        return {"status": "error", "error": str(e)}


def main():
    UNZIPPED_DIR.mkdir(parents=True, exist_ok=True)

    zips = sorted(
        p for p in DOWNLOADS_DIR.iterdir()
        if p.suffix.lower() == ".zip" and p.name not in SKIP_FILES
    )

    total_zips = len(zips)
    log(f"Found {total_zips} zip files in {DOWNLOADS_DIR}")
    log(f"Extracting to: {UNZIPPED_DIR}")
    log("-" * 60)

    results = {"ok": 0, "skipped": 0, "error": 0}

    for idx, zip_path in enumerate(zips, 1):
        log(f"[{idx}/{total_zips}] {zip_path.name}")
        r = extract_zip(zip_path, UNZIPPED_DIR)
        results[r["status"]] = results.get(r["status"], 0) + 1

    log("-" * 60)
    log(f"Complete. Extracted: {results['ok']}  Skipped (already done): {results['skipped']}  Errors: {results['error']}")


if __name__ == "__main__":
    main()
