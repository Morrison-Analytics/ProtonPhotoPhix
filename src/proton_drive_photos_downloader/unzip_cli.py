import argparse
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable


SKIP_FILES = {".gitkeep"}
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class UnzipPaths:
    base_dir: Path
    input_dir: Path
    output_dir: Path
    log_file: Path


def build_unzip_paths(
    base_dir: Path,
    *,
    input_dir: Path | None = None,
    output_dir: Path | None = None,
    log_file: Path | None = None,
) -> UnzipPaths:
    resolved_base = base_dir.expanduser().resolve()
    return UnzipPaths(
        base_dir=resolved_base,
        input_dir=(input_dir or resolved_base / "downloads").expanduser().resolve(),
        output_dir=(output_dir or resolved_base / "unzipped").expanduser().resolve(),
        log_file=(log_file or resolved_base / "unzip_progress.log").expanduser().resolve(),
    )


def human_size(n_bytes: int) -> str:
    size = float(n_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def discover_zip_files(input_dir: Path) -> list[Path]:
    if not input_dir.exists():
        return []
    return sorted(
        path for path in input_dir.iterdir() if path.suffix.lower() == ".zip" and path.name not in SKIP_FILES
    )


def extract_zip(zip_path: Path, dest_root: Path, *, logger: Callable[[str], None]) -> dict[str, object]:
    destination = dest_root / zip_path.stem

    if destination.exists():
        existing_files = sum(1 for path in destination.rglob("*") if path.is_file())
        if existing_files > 0:
            logger(f"  SKIP (already extracted, {existing_files} files present): {zip_path.stem}")
            return {"status": "skipped", "files": existing_files}

    destination.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            members = archive.infolist()
            total = len(members)
            logger(
                f"  Extracting {total} items from {zip_path.name} ({human_size(zip_path.stat().st_size)}) ..."
            )
            for index, member in enumerate(members, start=1):
                archive.extract(member, destination)
                if index % 100 == 0 or index == total:
                    percent = 100 * index // max(total, 1)
                    logger(f"    {index}/{total} ({percent}%)")

        file_count = sum(1 for path in destination.rglob("*") if path.is_file())
        logger(f"  DONE: {zip_path.stem} -> {file_count} files")
        return {"status": "ok", "files": file_count}
    except Exception as error:
        logger(f"  ERROR extracting {zip_path.name}: {error}")
        return {"status": "error", "error": str(error)}


def build_logger(log_file: Path, *, quiet: bool = False) -> Callable[[str], None]:
    log_file.parent.mkdir(parents=True, exist_ok=True)

    def log(message: str) -> None:
        line = f"[{datetime.now().strftime(TIMESTAMP_FORMAT)}] {message}"
        if not quiet:
            print(line, flush=True)
        with log_file.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    return log


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Extract Proton photo ZIP archives into per-month folders.")
    parser.add_argument(
        "--base-dir",
        type=Path,
        default=Path.cwd(),
        help="Base directory used for default downloads/, unzipped/, and unzip_progress.log paths.",
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        help="Directory containing ZIP archives (default: <base-dir>/downloads)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Directory where each archive will be extracted into its own folder (default: <base-dir>/unzipped)",
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        help="Path to the unzip progress log (default: <base-dir>/unzip_progress.log)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Write progress to the log file without printing to stdout.",
    )
    return parser


def run(paths: UnzipPaths, *, quiet: bool = False) -> int:
    logger = build_logger(paths.log_file, quiet=quiet)
    paths.output_dir.mkdir(parents=True, exist_ok=True)
    archives = discover_zip_files(paths.input_dir)

    logger(f"Found {len(archives)} zip files in {paths.input_dir}")
    logger(f"Extracting to: {paths.output_dir}")
    logger("-" * 60)

    results = {"ok": 0, "skipped": 0, "error": 0}
    for index, zip_path in enumerate(archives, start=1):
        logger(f"[{index}/{len(archives)}] {zip_path.name}")
        outcome = extract_zip(zip_path, paths.output_dir, logger=logger)
        results[outcome["status"]] = results.get(outcome["status"], 0) + 1

    logger("-" * 60)
    logger(
        "Complete. Extracted: {ok}  Skipped (already done): {skipped}  Errors: {error}".format(
            **results
        )
    )
    return 0 if results["error"] == 0 else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    paths = build_unzip_paths(
        args.base_dir,
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        log_file=args.log_file,
    )
    return run(paths, quiet=args.quiet)
