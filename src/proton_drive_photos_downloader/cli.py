import argparse
import logging
import sys
from pathlib import Path

from .browser import LOGGER_NAME, ProtonPhotosBrowser, log_startup_context
from .config import DEFAULT_REMOTE_DEBUG_PORT, DownloaderConfig, build_runtime_paths
from .pipeline import ProtonPhotoDownloader


log = logging.getLogger(LOGGER_NAME)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download all Proton Drive photos month by month."
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_REMOTE_DEBUG_PORT,
        help=f"Chrome remote debug port (default: {DEFAULT_REMOTE_DEBUG_PORT})",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="Directory for downloads, progress CSV, and logs (default: current working directory)",
    )
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Launch a new Chrome instead of connecting to an existing session",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Debug logging to console; full detail also in downloader.log",
    )
    return parser


def setup_logging(config: DownloaderConfig, *, verbose: bool = False) -> None:
    config.paths.output_dir.mkdir(parents=True, exist_ok=True)
    level = logging.DEBUG if verbose else logging.INFO
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(level)
    stream_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(config.paths.log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    logger.addHandler(stream_handler)
    logger.addHandler(file_handler)
    logger.propagate = False
    log.debug("Log file: %s", config.paths.log_file.resolve())


def build_config(output_dir: Path, port: int) -> DownloaderConfig:
    return DownloaderConfig(
        paths=build_runtime_paths(output_dir),
        remote_debug_port=port,
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)

    config = build_config(args.output_dir, args.port)
    setup_logging(config, verbose=args.verbose)
    log_startup_context(config)

    config.paths.output_dir.mkdir(parents=True, exist_ok=True)
    config.paths.download_dir.mkdir(parents=True, exist_ok=True)

    browser = ProtonPhotosBrowser(config)
    downloader = ProtonPhotoDownloader(config=config, browser=browser)
    phase = "init"

    try:
        if args.fresh:
            phase = "launch_fresh"
            log.info("Mode | --fresh: new Chrome window (log in when prompted).")
            browser.launch_fresh()
        else:
            phase = "connect_chrome"
            log.info(
                "Mode | attach to existing Chrome on port %s "
                "(Chrome must use --remote-debugging-port=%s; Proton Drive already logged in).",
                args.port,
                args.port,
            )
            browser.connect(port=args.port)

        phase = "run_downloads"
        downloader.run()
        return 0
    except KeyboardInterrupt:
        log.warning(
            "Interrupted | KeyboardInterrupt (Ctrl+C) | phase=%s | "
            "If phase was connect_chrome, attach often takes 10-30s - avoid interrupting unless stuck.",
            phase,
        )
        return 1
    except Exception as error:
        log.error(
            "Fatal error | phase=%s | %s: %s",
            phase,
            type(error).__name__,
            error,
            exc_info=True,
        )
        raise
    finally:
        log.info("Shutdown | finished (Chrome left open by design).")
