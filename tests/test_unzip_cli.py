import tempfile
import unittest
import zipfile
from pathlib import Path

from proton_drive_photos_downloader.unzip_cli import (
    UnzipPaths,
    build_unzip_paths,
    discover_zip_files,
    extract_zip,
)


class UnzipPathsTests(unittest.TestCase):
    def test_build_unzip_paths_uses_repo_style_defaults(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            paths = build_unzip_paths(Path(tmpdir))

        self.assertIsInstance(paths, UnzipPaths)
        self.assertEqual(paths.input_dir, paths.base_dir / "downloads")
        self.assertEqual(paths.output_dir, paths.base_dir / "unzipped")
        self.assertEqual(paths.log_file, paths.base_dir / "unzip_progress.log")


class ZipDiscoveryTests(unittest.TestCase):
    def test_discover_zip_files_returns_sorted_archives_only(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            input_dir = Path(tmpdir)
            (input_dir / "2026-02_February.zip").write_bytes(b"zip")
            (input_dir / "2026-01_January.zip").write_bytes(b"zip")
            (input_dir / "notes.txt").write_text("ignore", encoding="utf-8")

            archives = discover_zip_files(input_dir)

        self.assertEqual([path.name for path in archives], ["2026-01_January.zip", "2026-02_February.zip"])


class ExtractZipTests(unittest.TestCase):
    def test_extract_zip_unpacks_members_into_stem_directory(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base_dir = Path(tmpdir)
            archive = base_dir / "2026-04_April.zip"
            output_dir = base_dir / "unzipped"
            events: list[str] = []

            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("photo.jpg", b"jpg-bytes")

            result = extract_zip(archive, output_dir, logger=events.append)

            extracted_file = output_dir / "2026-04_April" / "photo.jpg"
            self.assertTrue(extracted_file.exists())
            self.assertEqual(result["status"], "ok")
            self.assertEqual(result["files"], 1)

    def test_extract_zip_skips_nonempty_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base_dir = Path(tmpdir)
            archive = base_dir / "2026-04_April.zip"
            output_dir = base_dir / "unzipped"
            destination = output_dir / "2026-04_April"
            destination.mkdir(parents=True)
            (destination / "existing.txt").write_text("already here", encoding="utf-8")

            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("photo.jpg", b"jpg-bytes")

            result = extract_zip(archive, output_dir, logger=lambda _message: None)

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["files"], 1)

    def test_extract_zip_reports_invalid_archives_as_errors(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base_dir = Path(tmpdir)
            archive = base_dir / "bad.zip"
            archive.write_text("not really a zip", encoding="utf-8")

            result = extract_zip(archive, base_dir / "unzipped", logger=lambda _message: None)

        self.assertEqual(result["status"], "error")
        self.assertIn("error", result)
