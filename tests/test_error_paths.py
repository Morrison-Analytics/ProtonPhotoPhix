import csv
import tempfile
import unittest
from pathlib import Path

from proton_drive_photos_downloader.config import DownloaderConfig, TimeoutConfig, build_runtime_paths
from proton_drive_photos_downloader.pipeline import ProtonPhotoDownloader


def make_config(*, start_poll_interval: int = 0, poll_interval: int = 0) -> DownloaderConfig:
    return DownloaderConfig(
        paths=build_runtime_paths(Path(tempfile.mkdtemp())),
        timeouts=TimeoutConfig(
            packaging_timeout=1,
            poll_interval=poll_interval,
            download_start_timeout=1,
            start_poll_interval=start_poll_interval,
        ),
    )


class MissingMonthBrowser:
    def get_visible_months(self):
        return []

    def jump_to_month_via_fast_scroll(self, year: int, month_number: int, label: str) -> bool:
        return False

    def select_month_and_get_count(self) -> int:
        raise AssertionError("Selection should not happen when the month cannot be found.")


class ErrorStatusBrowser:
    def __init__(self, statuses: list[list[str]]):
        self.statuses = list(statuses)

    def get_transfer_status(self) -> list[str]:
        if self.statuses:
            return self.statuses.pop(0)
        return []


class PrepareMonthSelectionFailuresTests(unittest.TestCase):
    def test_prepare_month_selection_records_failure_when_month_not_found(self):
        config = make_config()
        downloader = ProtonPhotoDownloader(config=config, browser=MissingMonthBrowser())

        count = downloader.prepare_month_selection("April", 2026, "April 2026")

        self.assertEqual(count, 0)
        with config.paths.progress_csv.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["Status"], "Failed")
        self.assertEqual(rows[0]["Notes"], "Month not found via fast scroll")


class TransferFailureTests(unittest.TestCase):
    def test_wait_for_download_to_begin_raises_on_transfer_error(self):
        downloader = ProtonPhotoDownloader(
            config=make_config(),
            browser=ErrorStatusBrowser([["Transfer error"]]),
        )

        with self.assertRaisesRegex(RuntimeError, "Transfer error detected while starting download"):
            downloader.wait_for_download_to_begin(snapshot_before={})

    def test_wait_for_download_completion_raises_on_transfer_error(self):
        downloader = ProtonPhotoDownloader(
            config=make_config(),
            browser=ErrorStatusBrowser([["Transfer failed"]]),
        )

        with self.assertRaisesRegex(RuntimeError, "Transfer error detected"):
            downloader.wait_for_download_completion(snapshot_before={}, label="April 2026")
