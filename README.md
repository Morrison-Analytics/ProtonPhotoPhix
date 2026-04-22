# Proton Drive Photos Downloader

Bulk-download Proton Drive Photos by month using Selenium and Chrome.

This tool is designed for personal archive/export workflows where Proton's Photos UI makes large manual download jobs tedious. It keeps a progress CSV so interrupted runs can resume without re-downloading completed months.

## Features

- Traverses Proton Photos month-by-month using the fast-scroll date rail
- Pipelines selection so the next month can be prepared while the current ZIP finishes
- Resumes from `download_progress.csv`
- Writes downloads, logs, and progress files under a configurable output directory
- Supports either:
  - attaching to an already running Chrome session with remote debugging
  - launching a fresh Chrome window

## Requirements

- Python 3.10+
- Google Chrome installed
- A Proton Drive account with access to Photos

## Install

### With `uv`

```powershell
uv sync
```

### With `pip`

```powershell
pip install .
```

This installs the CLI command:

```powershell
proton-photos-downloader
```

## Usage

By default, the tool writes all state to the current working directory:

- `downloads/`
- `download_progress.csv`
- `downloader.log`

### Option 1: Launch a fresh Chrome window

```powershell
proton-photos-downloader --fresh --output-dir .
```

Then log in to Proton Drive in the opened Chrome window and press Enter in the terminal.

### Option 2: Attach to an existing Chrome session

Start Chrome with remote debugging enabled:

```powershell
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
```

Log in to Proton Drive Photos in that Chrome session, then run:

```powershell
proton-photos-downloader --output-dir .
```

## Common Options

```powershell
proton-photos-downloader --fresh --output-dir "C:\Exports\ProtonPhotos" --verbose
```

- `--fresh`: launch a new Chrome window instead of attaching to an existing one
- `--port`: remote debugging port for attach mode, default `9222`
- `--output-dir`: directory for downloads, progress CSV, and logs
- `--verbose`: print debug logging to the console

## Output Files

Inside the output directory, the tool creates:

- `downloads/`: completed ZIP exports
- `download_progress.csv`: resume/progress state
- `downloader.log`: detailed execution log

## Resume Behavior

Months already marked as `Downloaded` in `download_progress.csv` are skipped on future runs. If a run is interrupted before a month is finalized, that month may be retried on the next run.

## Limitations

- This tool depends on Proton Drive's current web UI and DOM structure.
- UI changes from Proton may require script updates.
- Chrome permission prompts can still appear in attach mode if that Chrome profile has not already allowed automatic multiple downloads.
- This project is intended for interactive desktop use, not headless server automation.

## Development

Run the focused test suite:

```powershell
uv run python -m unittest tests.test_pipeline_download_flow -v
```

## Safety Notes

- Review the code before running it against your personal account.
- Use a separate Chrome profile if you want to isolate automation permissions/download settings.
- Keep local backups of downloaded archives if the export job matters to you.
