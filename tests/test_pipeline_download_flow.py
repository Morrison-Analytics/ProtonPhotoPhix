import tempfile
import unittest
from pathlib import Path

from proton_drive_photos_downloader.browser import ProtonPhotosBrowser
from proton_drive_photos_downloader.config import DownloaderConfig, build_runtime_paths
from proton_drive_photos_downloader.pipeline import (
    ProtonPhotoDownloader,
    format_fast_scroll_label,
    parse_month_label,
)


def make_config() -> DownloaderConfig:
    return DownloaderConfig(paths=build_runtime_paths(Path(tempfile.mkdtemp())))


class StubPipelineBrowser:
    def __init__(self, events: list[str]):
        self.events = events

    def clear_selection(self) -> None:
        self.events.append("clear")

    def cancel_all_transfers(self) -> None:
        self.events.append("cancel")


class StubPipelineDownloader(ProtonPhotoDownloader):
    def __init__(self):
        self.events: list[str] = []
        self.completed_results = {
            "January 2026": ("jan.zip", 123.4),
            "February 2026": ("feb.zip", 234.5),
        }
        self.fast_scroll_entries = [
            ("January", 2026, "January 2026"),
            ("February", 2026, "February 2026"),
        ]
        super().__init__(config=make_config(), browser=StubPipelineBrowser(self.events))

    def get_ordered_fast_scroll_entries(self):
        self.events.append("entries")
        return list(self.fast_scroll_entries)

    def prepare_month_selection(self, month: str, year: int, label: str) -> int:
        self.events.append(f"prepare:{label}")
        return 10

    def start_selected_month_download(self, label: str):
        self.events.append(f"start:{label}")
        return {"label": label}

    def wait_for_download_to_begin(self, snapshot_before) -> None:
        self.events.append(f"began:{snapshot_before['label']}")

    def wait_for_download_completion(self, snapshot_before, label: str):
        self.events.append(f"complete:{label}")
        zip_name, size_mb = self.completed_results[label]
        return Path(zip_name), size_mb

    def finalize_completed_download(
        self,
        month: str,
        year: int,
        label: str,
        count: int,
        zip_path,
        size_mb: float,
    ) -> bool:
        self.events.append(f"finalize:{label}:{count}:{zip_path}:{size_mb}")
        return True


class PipelineDownloadFlowTests(unittest.TestCase):
    def test_pipeline_prepares_next_month_before_waiting_for_current_completion(self):
        downloader = StubPipelineDownloader()

        results = downloader.download_pending_months(set())

        self.assertEqual(results, [True, True])
        self.assertEqual(
            downloader.events,
            [
                "entries",
                "prepare:January 2026",
                "start:January 2026",
                "began:January 2026",
                "clear",
                "entries",
                "prepare:February 2026",
                "complete:January 2026",
                "finalize:January 2026:10:jan.zip:123.4",
                "start:February 2026",
                "began:February 2026",
                "clear",
                "entries",
                "entries",
                "complete:February 2026",
                "finalize:February 2026:10:feb.zip:234.5",
                "entries",
            ],
        )


class StubFastScrollBrowser:
    def __init__(self):
        self.events: list[str] = []
        self.visible_months: list[dict[str, str]] = []
        self.fast_attempts = 0

    def get_visible_months(self):
        self.events.append("visible")
        if self.fast_attempts >= 2:
            return [{"month": "April 2026"}]
        return self.visible_months

    def jump_to_month_via_fast_scroll(self, year: int, month_number: int, label: str) -> bool:
        self.events.append(f"fast:{label}:{year}:{month_number}")
        self.fast_attempts += 1
        return self.fast_attempts >= 2

    def select_month_and_get_count(self) -> int:
        self.events.append("select")
        return 7


class FastScrollNavigationTests(unittest.TestCase):
    def test_prepare_month_selection_retries_fast_scroll_then_selects(self):
        browser = StubFastScrollBrowser()
        downloader = ProtonPhotoDownloader(config=make_config(), browser=browser)

        count = downloader.prepare_month_selection("April", 2026, "April 2026")

        self.assertEqual(count, 7)
        self.assertEqual(
            browser.events,
            [
                "visible",
                "fast:April 2026:2026:4",
                "visible",
                "fast:April 2026:2026:4",
                "select",
            ],
        )

    def test_parse_month_label_accepts_fast_scroll_abbreviations(self):
        self.assertEqual(parse_month_label("Apr 2026", 2026), ("April", 2026))
        self.assertEqual(format_fast_scroll_label("April", 2026), "Apr 2026")


class BrowserPrefsTests(unittest.TestCase):
    def test_build_chrome_prefs_enables_automatic_downloads(self):
        browser = ProtonPhotosBrowser(make_config())

        prefs = browser.build_chrome_prefs()

        self.assertEqual(prefs["profile.default_content_setting_values.automatic_downloads"], 1)
        self.assertFalse(prefs["download.prompt_for_download"])
        self.assertIn("download.default_directory", prefs)

    def test_get_final_zip_path_uses_downloads_directory(self):
        downloader = ProtonPhotoDownloader(config=make_config())

        path = downloader.get_final_zip_path("April", 2026)

        self.assertEqual(path.name, "2026-04_April.zip")
        self.assertEqual(path.parent.name, "downloads")


class FastScrollTraversalTests(unittest.TestCase):
    def test_claim_next_fast_scroll_entry_skips_completed_and_attempted(self):
        downloader = ProtonPhotoDownloader(config=make_config())
        downloader.get_ordered_fast_scroll_entries = lambda: [
            ("April", 2026, "April 2026"),
            ("March", 2026, "March 2026"),
            ("February", 2026, "February 2026"),
        ]

        attempted = {"March 2026"}
        entry = downloader.claim_next_fast_scroll_entry({"April 2026"}, attempted)

        self.assertEqual(entry, ("February", 2026, "February 2026"))
        self.assertIn("February 2026", attempted)


if __name__ == "__main__":
    unittest.main()
