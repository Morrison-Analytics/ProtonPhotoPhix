import csv
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from proton_drive_photos_downloader.progress import append_progress_row, load_completed_months


class ProgressCsvTests(unittest.TestCase):
    def test_load_completed_months_returns_only_downloaded_rows(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "download_progress.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["Month", "Year", "Status", "FileName", "DownloadedAt", "Notes"])
                writer.writerow(["January", "2026", "Downloaded", "2026-01_January.zip", "2026-04-21 12:00:00", ""])
                writer.writerow(["February", "2026", "Failed", "", "2026-04-21 12:01:00", "Timed out"])

            completed = load_completed_months(csv_path)

        self.assertEqual(completed, {"January 2026"})

    def test_append_progress_row_creates_header_and_records_timestamp(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "download_progress.csv"
            timestamp = datetime(2026, 4, 21, 15, 45, 30)

            append_progress_row(
                csv_path,
                month="April",
                year=2026,
                status="Downloaded",
                filename="2026-04_April.zip",
                notes="42 items - 123.4 MB",
                downloaded_at=timestamp,
            )

            with csv_path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.reader(handle))

        self.assertEqual(
            rows,
            [
                ["Month", "Year", "Status", "FileName", "DownloadedAt", "Notes"],
                ["April", "2026", "Downloaded", "2026-04_April.zip", "2026-04-21 15:45:30", "42 items - 123.4 MB"],
            ],
        )

    def test_load_completed_months_returns_empty_set_for_missing_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing = Path(tmpdir) / "missing.csv"

            completed = load_completed_months(missing)

        self.assertEqual(completed, set())
