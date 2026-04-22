import logging
import sys
import time
import traceback
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait

from .config import DownloaderConfig
from .page_scripts import (
    JS_CANCEL_ALL_TRANSFERS,
    JS_CLEAR_SELECTION,
    JS_CLICK_DOWNLOAD,
    JS_CLICK_FAST_SCROLL_MONTH,
    JS_CLICK_MONTH_CHECKBOX,
    JS_DISABLE_BEFOREUNLOAD,
    JS_GET_FAST_SCROLL_MONTHS,
    JS_GET_SELECTION_COUNT,
    JS_GET_TRANSFER_STATUS,
    JS_GET_VISIBLE_MONTHS,
)


LOGGER_NAME = "proton_photos_downloader"
log = logging.getLogger(LOGGER_NAME)


def selenium_version() -> str:
    try:
        return version("selenium")
    except PackageNotFoundError:
        return "unknown"


def log_chrome_attach_failure(port: int, err: BaseException, elapsed_s: float) -> None:
    log.error(
        "Failed to attach to Chrome on 127.0.0.1:%s after %.1fs - %s: %s",
        port,
        elapsed_s,
        type(err).__name__,
        err,
    )
    log.error(
        "Hints | (1) Chrome must be running with --remote-debugging-port=%s "
        "(2) No other process should block that port "
        "(3) Try closing stuck Chromedriver/Chrome and retry "
        "(4) Run with --verbose for full traceback in the log file",
        port,
    )


class ProtonPhotosBrowser:
    def __init__(self, config: DownloaderConfig):
        self.config = config
        self.driver: webdriver.Chrome | None = None
        self.config.paths.output_dir.mkdir(parents=True, exist_ok=True)
        self.config.paths.download_dir.mkdir(parents=True, exist_ok=True)

    def build_chrome_prefs(self) -> dict[str, object]:
        return {
            "download.default_directory": str(self.config.paths.download_dir),
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "profile.default_content_setting_values.automatic_downloads": 1,
        }

    def connect(self, port: int | None = None) -> None:
        target_port = port or self.config.remote_debug_port
        options = Options()
        options.add_experimental_option("debuggerAddress", f"127.0.0.1:{target_port}")
        options.add_experimental_option("prefs", self.build_chrome_prefs())
        log.info(
            "Chrome attach | connecting to 127.0.0.1:%s (existing Chrome, remote debug)",
            target_port,
        )
        log.debug(
            "Chrome prefs | download.default_directory=%s",
            self.config.paths.download_dir.resolve(),
        )
        log.debug(
            "Chrome attach | when attaching to an existing Chrome, download prefs may be ignored; "
            "if zips never land in DOWNLOAD_DIR or Chrome still asks 'Allow multiple downloads', "
            "approve it once in that Chrome profile or use --fresh."
        )
        started = time.monotonic()
        try:
            self.driver = webdriver.Chrome(options=options)
        except WebDriverException as error:
            log_chrome_attach_failure(target_port, error, time.monotonic() - started)
            log.debug("Chrome attach traceback:\n%s", traceback.format_exc())
            raise

        elapsed = time.monotonic() - started
        log.info("Chrome attach | ok in %.1fs", elapsed)
        try:
            log.info(
                "Chrome attach | session_id=%s | current_url=%s",
                getattr(self.driver, "session_id", "?"),
                self.driver.current_url,
            )
        except WebDriverException as error:
            log.warning("Chrome attach | connected but could not read URL: %s", error)

    def launch_fresh(self) -> None:
        options = Options()
        options.add_argument("--start-maximized")
        options.add_experimental_option("prefs", self.build_chrome_prefs())
        log.info("Chrome launch | starting new Chrome (not remote attach)")
        log.debug(
            "Chrome prefs | download.default_directory=%s",
            self.config.paths.download_dir.resolve(),
        )
        log.debug("Chrome prefs | automatic_downloads=1 for fresh session profile")
        started = time.monotonic()
        try:
            self.driver = webdriver.Chrome(options=options)
        except WebDriverException as error:
            log.error(
                "Chrome launch | failed after %.1fs - %s: %s",
                time.monotonic() - started,
                type(error).__name__,
                error,
            )
            log.debug("Chrome launch traceback:\n%s", traceback.format_exc())
            raise

        log.info("Chrome launch | ok in %.1fs", time.monotonic() - started)
        self.driver.get(self.config.photos_url)
        input("\n>>> Log in to Proton Drive in the Chrome window, then press ENTER here to continue...\n")

    def js(self, script: str, *args):
        if self.driver is None:
            raise RuntimeError("Browser driver is not connected.")
        return self.driver.execute_script(script, *args)

    def navigate_to_photos(self) -> None:
        if self.driver is None:
            raise RuntimeError("Browser driver is not connected.")

        self.js(JS_DISABLE_BEFOREUNLOAD)
        self.driver.get(self.config.photos_url)
        try:
            WebDriverWait(self.driver, 30).until(
                lambda driver: driver.execute_script(
                    "return !!document.querySelector('.photos-grid-container-left')"
                )
            )
        except TimeoutException:
            try:
                current_url = self.driver.current_url
            except WebDriverException:
                current_url = "(could not read URL)"
            log.error(
                "Photos page | timeout after 30s waiting for .photos-grid-container-left | url=%s",
                current_url,
            )
            raise RuntimeError("Timed out waiting for photos container to load.")

        time.sleep(2)
        try:
            log.info("Photos page | loaded | url=%s", self.driver.current_url)
        except WebDriverException as error:
            log.info("Photos page | loaded (could not read URL: %s)", error)

    def get_visible_months(self) -> list[dict]:
        return self.js(JS_GET_VISIBLE_MONTHS) or []

    def get_fast_scroll_months(self) -> list[dict]:
        return self.js(JS_GET_FAST_SCROLL_MONTHS) or []

    def jump_to_month_via_fast_scroll(self, year: int, month_number: int, label: str) -> bool:
        log.info("  Fast scroll | jumping to %s", label)
        clicked = bool(
            self.js(
                JS_CLICK_FAST_SCROLL_MONTH,
                year,
                month_number,
            )
        )
        if not clicked:
            log.debug("  Fast scroll | no dot found for %s", label)
            return False

        try:
            WebDriverWait(self.driver, 5).until(
                lambda _driver: any(month.get("month") == label for month in self.get_visible_months())
            )
            log.info("  Fast scroll | landed on %s", label)
            return True
        except TimeoutException:
            log.debug("  Fast scroll | click did not surface %s within 5s", label)
            return False

    def select_month_and_get_count(self) -> int:
        selected = self.js(JS_CLICK_MONTH_CHECKBOX)
        if not selected:
            raise RuntimeError("Group checkbox not found - is the correct month visible?")

        time.sleep(1)
        count = int(self.js(JS_GET_SELECTION_COUNT) or 0)
        log.info("  Selected %s items.", count)
        return count

    def clear_selection(self) -> None:
        self.js(JS_CLEAR_SELECTION)
        time.sleep(0.5)

    def cancel_all_transfers(self) -> None:
        self.js(JS_CANCEL_ALL_TRANSFERS)
        time.sleep(1)
        for partial in self.config.paths.download_dir.glob("*.crdownload"):
            try:
                partial.unlink()
            except OSError:
                continue

    def click_download_button(self) -> bool:
        clicked = self.js(JS_CLICK_DOWNLOAD)
        if not clicked:
            log.warning("Download button not found.")
        return bool(clicked)

    def get_transfer_status(self) -> list[str]:
        return self.js(JS_GET_TRANSFER_STATUS) or []


def log_startup_context(config: DownloaderConfig) -> None:
    log.info(
        "Startup | python=%s | selenium=%s | cwd=%s",
        sys.version.split()[0],
        selenium_version(),
        Path.cwd(),
    )
    log.info("Paths | OUTPUT_DIR=%s", config.paths.output_dir.resolve())
    log.info(
        "Paths | DOWNLOAD_DIR=%s (Chrome download target)",
        config.paths.download_dir.resolve(),
    )
    log.info("Paths | CSV_PATH=%s", config.paths.progress_csv.resolve())
