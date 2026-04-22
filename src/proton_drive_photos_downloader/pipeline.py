import logging
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

from .browser import ProtonPhotosBrowser
from .config import DownloaderConfig
from .progress import append_progress_row, load_completed_months


log = logging.getLogger("proton_photos_downloader")


MONTH_NUMBERS = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}

MONTH_ALIASES = {
    "Jan": "January",
    "Feb": "February",
    "Mar": "March",
    "Apr": "April",
    "Jun": "June",
    "Jul": "July",
    "Aug": "August",
    "Sep": "September",
    "Sept": "September",
    "Oct": "October",
    "Nov": "November",
    "Dec": "December",
}


def get_download_snapshot(download_dir: Path) -> dict[str, float]:
    return {path.name: path.stat().st_size for path in download_dir.glob("Download*.zip")}


def find_new_completed_zip(download_dir: Path, snapshot_before: dict[str, float]) -> Path | None:
    partial_stems = {path.stem for path in download_dir.glob("*.crdownload")}
    for path in sorted(
        download_dir.glob("Download*.zip"),
        key=lambda candidate: candidate.stat().st_mtime,
        reverse=True,
    ):
        if path.name not in snapshot_before and path.stem not in partial_stems:
            return path
    return None


def parse_month_label(label: str, current_year: int) -> tuple[str, int]:
    match = re.match(r"^(\w+)(?:\s+(\d{4}))?$", label.strip())
    if not match:
        raise ValueError(f"Cannot parse month label: {label!r}")

    raw_month = match.group(1).capitalize()
    month = MONTH_ALIASES.get(raw_month, raw_month)
    year = int(match.group(2)) if match.group(2) else current_year
    return month, year


def format_fast_scroll_label(month: str, year: int) -> str:
    month_number = MONTH_NUMBERS.get(month)
    if month_number is None:
        raise ValueError(f"Unknown month name: {month!r}")
    return datetime(year, month_number, 1).strftime("%b %Y")


def zip_filename(month: str, year: int) -> str:
    month_number = MONTH_NUMBERS.get(month)
    if month_number is None:
        raise ValueError(f"Unknown month name: {month!r}")
    return f"{year}-{month_number:02d}_{month}.zip"


class ProtonPhotoDownloader:
    def __init__(self, config: DownloaderConfig, browser: ProtonPhotosBrowser | None = None):
        self.config = config
        self.browser = browser or ProtonPhotosBrowser(config)
        self.config.paths.output_dir.mkdir(parents=True, exist_ok=True)
        self.config.paths.download_dir.mkdir(parents=True, exist_ok=True)

    def get_final_zip_path(self, month: str, year: int) -> Path:
        return self.config.paths.download_dir / zip_filename(month, year)

    def get_ordered_fast_scroll_entries(self) -> list[tuple[str, int, str]]:
        entries: list[tuple[str, int, str]] = []
        seen: set[tuple[int, int]] = set()
        for item in self.browser.get_fast_scroll_months():
            month, year = parse_month_label(item["label"], int(item["year"]))
            key = (year, MONTH_NUMBERS[month])
            if key in seen:
                continue
            seen.add(key)
            entries.append((month, year, f"{month} {year}"))
        return entries

    def prepare_month_selection(self, month: str, year: int, label: str) -> int:
        log.info("Preparing selection: %s %s", month, year)
        for attempt in range(2):
            visible_months = self.browser.get_visible_months()
            if any(item.get("month") == label for item in visible_months):
                break

            jumped = self.browser.jump_to_month_via_fast_scroll(
                year,
                MONTH_NUMBERS[month],
                label,
            )
            if jumped:
                break

            if attempt == 0:
                log.warning(
                    "  Fast scroll | could not surface %s on first attempt; retrying once.",
                    label,
                )
                time.sleep(1)
        else:
            log.error("Could not find '%s' in the page via fast scroll. Skipping.", label)
            append_progress_row(
                self.config.paths.progress_csv,
                month=month,
                year=year,
                status="Failed",
                filename="",
                notes="Month not found via fast scroll",
            )
            return 0

        count = self.browser.select_month_and_get_count()
        if count == 0:
            log.warning("0 items selected for %s. Skipping.", label)
            append_progress_row(
                self.config.paths.progress_csv,
                month=month,
                year=year,
                status="Failed",
                filename="",
                notes="0 items selected",
            )
            return 0

        log.info("  %s items selected for %s.", count, label)
        return count

    def start_selected_month_download(self, label: str) -> dict[str, float]:
        snapshot_before = get_download_snapshot(self.config.paths.download_dir)
        partial_count = len(list(self.config.paths.download_dir.glob("*.crdownload")))
        log.debug(
            "Download dir | before trigger | Download*.zip count=%s | .crdownload=%s | dir=%s",
            len(snapshot_before),
            partial_count,
            self.config.paths.download_dir.resolve(),
        )
        if not self.browser.click_download_button():
            raise RuntimeError(f"Could not click Download button for {label}.")

        log.info("  Download triggered for %s. Waiting for Proton to acknowledge it...", label)
        return snapshot_before

    def wait_for_download_to_begin(self, snapshot_before: dict[str, float]) -> None:
        deadline = time.time() + self.config.timeouts.download_start_timeout
        loop_iter = 0
        while time.time() < deadline:
            loop_iter += 1
            status = self.browser.get_transfer_status()
            partial = list(self.config.paths.download_dir.glob("*.crdownload"))
            completed_zip = find_new_completed_zip(self.config.paths.download_dir, snapshot_before)

            if any("error" in item.lower() or "fail" in item.lower() for item in status):
                raise RuntimeError(f"Transfer error detected while starting download: {status}")

            if status:
                log.info("  Proton status [start %s]: %s", loop_iter, status)
            if partial:
                log.debug(
                    "  Download dir | start in progress: %s",
                    ", ".join(path.name for path in partial),
                )

            if status or partial or completed_zip:
                log.info("  Download start confirmed.")
                return

            time.sleep(self.config.timeouts.start_poll_interval)

        raise RuntimeError(
            f"Timed out waiting {self.config.timeouts.download_start_timeout}s for download to begin."
        )

    def wait_for_download_completion(
        self,
        snapshot_before: dict[str, float],
        label: str,
    ) -> tuple[Path, float]:
        deadline = time.time() + self.config.timeouts.packaging_timeout
        loop_iter = 0
        while time.time() < deadline:
            time.sleep(self.config.timeouts.poll_interval)
            loop_iter += 1
            status = self.browser.get_transfer_status()
            log.info("  Proton status [%s]: %s", loop_iter, status)
            partial = list(self.config.paths.download_dir.glob("*.crdownload"))
            if partial:
                log.debug(
                    "  Download dir | in progress: %s",
                    ", ".join(path.name for path in partial),
                )

            if any("error" in item.lower() or "fail" in item.lower() for item in status):
                raise RuntimeError(f"Transfer error detected: {status}")

            completed_zip = find_new_completed_zip(self.config.paths.download_dir, snapshot_before)
            if completed_zip:
                size_mb = round(completed_zip.stat().st_size / 1024**2, 1)
                log.info("  Download complete: %s (%.1f MB)", completed_zip.name, size_mb)
                return completed_zip, size_mb

        raise RuntimeError(
            f"Timed out waiting for {label} download after {self.config.timeouts.packaging_timeout}s."
        )

    def finalize_completed_download(
        self,
        month: str,
        year: int,
        label: str,
        count: int,
        zip_path: Path,
        size_mb: float,
    ) -> bool:
        destination = self.get_final_zip_path(month, year)
        if destination.exists():
            destination.unlink()
        shutil.move(str(zip_path), str(destination))
        log.info("  Moved to: %s", destination.name)
        append_progress_row(
            self.config.paths.progress_csv,
            month=month,
            year=year,
            status="Downloaded",
            filename=destination.name,
            notes=f"{count} items - {size_mb} MB",
        )
        log.info("=== %s %s DONE (%.1f MB) ===\n", month, year, size_mb)
        return True

    def claim_next_fast_scroll_entry(
        self,
        completed: set[str],
        attempted: set[str],
    ) -> tuple[str, int, str] | None:
        for month, year, label in self.get_ordered_fast_scroll_entries():
            if label in completed or label in attempted:
                continue
            attempted.add(label)
            return month, year, label
        return None

    def download_pending_months(self, completed: set[str]) -> list[bool]:
        results: list[bool] = []
        prepared: tuple[str, int, str, int] | None = None
        attempted: set[str] = set()
        no_more_months_confirmed = False

        def get_next_entry() -> tuple[str, int, str] | None:
            nonlocal no_more_months_confirmed
            entry = self.claim_next_fast_scroll_entry(completed, attempted)
            if entry is not None:
                no_more_months_confirmed = False
                return entry
            if no_more_months_confirmed:
                return None
            no_more_months_confirmed = True
            log.info("Fast scroll | no more pending months on first pass; double-checking once.")
            time.sleep(1)
            return self.claim_next_fast_scroll_entry(completed, attempted)

        while True:
            while prepared is None:
                next_entry = get_next_entry()
                if next_entry is None:
                    break
                month, year, label = next_entry
                try:
                    count = self.prepare_month_selection(month, year, label)
                    if count == 0:
                        self.browser.clear_selection()
                        results.append(False)
                        continue
                    prepared = (month, year, label, count)
                except KeyboardInterrupt:
                    raise
                except Exception as error:
                    log.error("Unexpected error while preparing %s: %s", label, error, exc_info=True)
                    self.browser.clear_selection()
                    results.append(False)

            if prepared is None:
                break

            month, year, label, count = prepared
            prepared = None

            try:
                snapshot_before = self.start_selected_month_download(label)
                self.wait_for_download_to_begin(snapshot_before)
                self.browser.clear_selection()
            except KeyboardInterrupt:
                raise
            except Exception as error:
                log.error("Could not start download for %s: %s", label, error, exc_info=True)
                self.browser.cancel_all_transfers()
                self.browser.clear_selection()
                append_progress_row(
                    self.config.paths.progress_csv,
                    month=month,
                    year=year,
                    status="Failed",
                    filename="",
                    notes=str(error),
                )
                results.append(False)
                continue

            while prepared is None:
                next_entry = get_next_entry()
                if next_entry is None:
                    break
                next_month, next_year, next_label = next_entry
                log.info(
                    "Pipeline | preselecting next month while %s downloads: %s",
                    label,
                    next_label,
                )
                try:
                    next_count = self.prepare_month_selection(next_month, next_year, next_label)
                    if next_count == 0:
                        self.browser.clear_selection()
                        results.append(False)
                        continue
                    prepared = (next_month, next_year, next_label, next_count)
                except KeyboardInterrupt:
                    raise
                except Exception as error:
                    log.error(
                        "Unexpected error while preparing %s: %s",
                        next_label,
                        error,
                        exc_info=True,
                    )
                    self.browser.clear_selection()
                    results.append(False)

            try:
                zip_path, size_mb = self.wait_for_download_completion(snapshot_before, label)
                success = self.finalize_completed_download(month, year, label, count, zip_path, size_mb)
                if success:
                    completed.add(label)
                results.append(success)
            except KeyboardInterrupt:
                raise
            except Exception as error:
                log.error("Unexpected error while waiting for %s: %s", label, error, exc_info=True)
                self.browser.cancel_all_transfers()
                append_progress_row(
                    self.config.paths.progress_csv,
                    month=month,
                    year=year,
                    status="Failed",
                    filename="",
                    notes=str(error),
                )
                results.append(False)

        return results

    def run(self) -> None:
        completed = load_completed_months(self.config.paths.progress_csv)
        log.info("Already completed: %s", sorted(completed))

        self.browser.navigate_to_photos()
        entries = self.get_ordered_fast_scroll_entries()
        if not entries:
            log.error("No months found! Is the page loaded and logged in?")
            return

        log.info("Fast scroll traversal ready: %s month anchors currently visible.", len(entries))
        preview = entries[:12]
        log.info("\nFast scroll order preview (%s shown):", len(preview))
        for month, year, label in preview:
            status = "done" if label in completed else "pending"
            log.info("  %-20s  %s", label, status)

        try:
            results = self.download_pending_months(completed)
            failed = sum(1 for ok in results if not ok)
            succeeded = sum(1 for ok in results if ok)
            log.info("Traversal summary | downloaded=%s | failed=%s", succeeded, failed)
            if failed:
                log.warning("Traversal finished with %s failed month(s).", failed)
            else:
                log.info("Traversal finished without recorded failures.")
        except KeyboardInterrupt:
            log.info("\nInterrupted by user. Progress saved to CSV.")
            self.browser.cancel_all_transfers()
