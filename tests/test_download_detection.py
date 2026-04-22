import tempfile
import unittest
from pathlib import Path

from proton_drive_photos_downloader.pipeline import (
    find_new_completed_zip,
    format_fast_scroll_label,
    get_download_snapshot,
    parse_month_label,
    zip_filename,
)


class DownloadDetectionTests(unittest.TestCase):
    def test_get_download_snapshot_tracks_only_download_zip_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            download_dir = Path(tmpdir)
            (download_dir / "Download 1.zip").write_bytes(b"abc")
            (download_dir / "Download 2.zip").write_bytes(b"abcdef")
            (download_dir / "notes.txt").write_text("ignore me", encoding="utf-8")

            snapshot = get_download_snapshot(download_dir)

        self.assertEqual(snapshot, {"Download 1.zip": 3, "Download 2.zip": 6})

    def test_find_new_completed_zip_ignores_incomplete_crdownload_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            download_dir = Path(tmpdir)
            completed = download_dir / "Download 1.zip"
            completed.write_bytes(b"abc")
            (download_dir / "Download 1.crdownload").write_bytes(b"partial")

            found = find_new_completed_zip(download_dir, snapshot_before={})

        self.assertIsNone(found)

    def test_find_new_completed_zip_returns_newest_completed_zip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            download_dir = Path(tmpdir)
            older = download_dir / "Download 1.zip"
            newer = download_dir / "Download 2.zip"
            older.write_bytes(b"abc")
            newer.write_bytes(b"abcdef")

            found = find_new_completed_zip(download_dir, snapshot_before={"Download 1.zip": 3})

        self.assertEqual(found, newer)


class NamingAndLabelTests(unittest.TestCase):
    def test_parse_month_label_accepts_current_year_and_abbreviations(self):
        self.assertEqual(parse_month_label("March", 2026), ("March", 2026))
        self.assertEqual(parse_month_label("Apr 2025", 2026), ("April", 2025))

    def test_format_fast_scroll_label_uses_proton_short_month_format(self):
        self.assertEqual(format_fast_scroll_label("April", 2026), "Apr 2026")

    def test_zip_filename_uses_stable_month_prefix(self):
        self.assertEqual(zip_filename("April", 2026), "2026-04_April.zip")
