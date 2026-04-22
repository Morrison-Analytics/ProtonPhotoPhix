# Architecture

## Intent

This project is deliberately small, but it is no longer a single-script tangle. The code is organized so the public CLI, the browser automation layer, and the download orchestration logic can evolve independently.

## Package Layout

- `src/proton_drive_photos_downloader/config.py`
  Builds immutable runtime configuration and output paths.
- `src/proton_drive_photos_downloader/progress.py`
  Owns CSV persistence and resume-state helpers.
- `src/proton_drive_photos_downloader/page_scripts.py`
  Stores injected JavaScript snippets for Proton Photos DOM interaction.
- `src/proton_drive_photos_downloader/browser.py`
  Owns Chrome session management and direct page interaction.
- `src/proton_drive_photos_downloader/pipeline.py`
  Owns month traversal, pipelined download orchestration, ZIP detection, and finalization.
- `src/proton_drive_photos_downloader/cli.py`
  Parses arguments, configures logging, and wires the browser plus pipeline together.
- `src/proton_drive_photos_downloader/unzip_cli.py`
  Extracts downloaded monthly archives into per-month folders.

## Runtime Flow

1. `cli.py` resolves output paths, logging, and browser mode.
2. `browser.py` either attaches to an existing Chrome session or launches a fresh one.
3. `pipeline.py` loads completed months from `download_progress.csv`.
4. The pipeline reads Proton's fast-scroll month anchors, selects a month, triggers a download, and preselects the next month while the current ZIP is still downloading.
5. Completed ZIPs are renamed into stable `YYYY-MM_Month.zip` files and recorded in the progress CSV.

## Design Choices

- Immutable config objects replace mutable module-level path globals.
- The pipeline depends on a browser object with a small method surface, which makes unit testing far simpler.
- Pure helpers such as month parsing, ZIP naming, and download snapshot detection stay outside Selenium-heavy code so they can be tested cheaply.
- Root-level scripts remain as compatibility wrappers, but the package under `src/` is the actual source of truth.
