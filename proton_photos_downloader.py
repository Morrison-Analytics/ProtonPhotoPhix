#!/usr/bin/env python3
"""Compatibility wrapper for direct script execution from the repository root."""

from pathlib import Path
import sys


SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from proton_drive_photos_downloader import (  # noqa: E402
    DEFAULT_REMOTE_DEBUG_PORT,
    DEFAULT_TIMEOUTS,
    DownloaderConfig,
    ProtonPhotoDownloader,
    ProtonPhotosBrowser,
    RuntimePaths,
    TimeoutConfig,
    append_progress_row,
    build_runtime_paths,
    find_new_completed_zip,
    format_fast_scroll_label,
    get_download_snapshot,
    load_completed_months,
    main,
    parse_month_label,
    zip_filename,
)


__all__ = [
    "DEFAULT_REMOTE_DEBUG_PORT",
    "DEFAULT_TIMEOUTS",
    "DownloaderConfig",
    "ProtonPhotoDownloader",
    "ProtonPhotosBrowser",
    "RuntimePaths",
    "TimeoutConfig",
    "append_progress_row",
    "build_runtime_paths",
    "find_new_completed_zip",
    "format_fast_scroll_label",
    "get_download_snapshot",
    "load_completed_months",
    "main",
    "parse_month_label",
    "zip_filename",
]


if __name__ == "__main__":
    raise SystemExit(main())
