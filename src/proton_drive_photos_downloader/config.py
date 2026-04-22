from dataclasses import dataclass, field
from pathlib import Path


PHOTOS_URL = "https://drive.proton.me/u/0/photos"
DEFAULT_REMOTE_DEBUG_PORT = 9222


@dataclass(frozen=True)
class TimeoutConfig:
    packaging_timeout: int = 900
    poll_interval: int = 60
    download_start_timeout: int = 120
    start_poll_interval: int = 2


DEFAULT_TIMEOUTS = TimeoutConfig()


@dataclass(frozen=True)
class RuntimePaths:
    output_dir: Path
    download_dir: Path
    progress_csv: Path
    log_file: Path


def build_runtime_paths(output_dir: Path) -> RuntimePaths:
    resolved_output_dir = output_dir.expanduser().resolve()
    return RuntimePaths(
        output_dir=resolved_output_dir,
        download_dir=resolved_output_dir / "downloads",
        progress_csv=resolved_output_dir / "download_progress.csv",
        log_file=resolved_output_dir / "downloader.log",
    )


@dataclass(frozen=True)
class DownloaderConfig:
    paths: RuntimePaths
    photos_url: str = PHOTOS_URL
    remote_debug_port: int = DEFAULT_REMOTE_DEBUG_PORT
    timeouts: TimeoutConfig = field(default_factory=lambda: DEFAULT_TIMEOUTS)
