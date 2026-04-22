# Proton Drive Photos Downloader

Bulk-download Proton Drive Photos month by month from the desktop web app, with resume support, progress logging, and a matching unzip helper.

This project exists for Proton Drive users who can see their photos in the web UI but do not have a practical way to export a large media library efficiently. It automates the repetitive parts of that workflow while staying intentionally simple: you log in with your own Chrome session, the tool walks the Proton Photos timeline, and each month is exported as a ZIP archive into a local folder.

## Why This Exists

Proton Drive Photos is great for browsing, but large manual exports can be slow, repetitive, and easy to lose track of. This tool is aimed at early but effective desktop recovery and archive workflows:

- traverses Proton Photos month by month using the fast-scroll rail
- pipelines selection so the next month can be prepared while the current ZIP is downloading
- resumes from `download_progress.csv`
- writes downloads, logs, and progress files under one output directory
- supports both a fresh Chrome window and attaching to an already-running Chrome session
- includes a portable unzip helper for extracting each monthly archive into its own folder

## Supported Environments

- Windows
- macOS
- Linux

Requirements:

- Python 3.10 or newer
- Google Chrome or Chromium-based Chrome binary
- A Proton Drive account with access to Photos
- Interactive desktop access to log in and approve browser prompts when needed

## Safety And Scope

- This tool uses Selenium against Proton Drive's live web UI. If Proton changes the UI or DOM structure, the automation may need updates.
- The tool is intended for personal archive/export workflows, not unattended headless scraping.
- You log in to Proton Drive yourself in your own browser session. The tool does not ask for your Proton password.
- Attach mode depends on Chrome's existing profile behavior. For the most predictable results, use `--fresh`.

## Installation

### Option 1: `uv`

```bash
uv sync
```

Run the installed CLI from the repository checkout:

```bash
uv run proton-photos-downloader --help
uv run proton-photos-unzip --help
```

### Option 2: `pip`

```bash
python -m pip install .
```

This installs two commands:

- `proton-photos-downloader`
- `proton-photos-unzip`

## Quick Start

By default the tool writes state into the chosen output directory:

- `downloads/`
- `download_progress.csv`
- `downloader.log`

### Option A: Launch A Fresh Chrome Window

This is the most reliable mode for first-time use.

```bash
proton-photos-downloader --fresh --output-dir ./proton-photos-export
```

The tool opens Chrome, waits for you to log in to Proton Drive Photos, then continues after you press Enter in the terminal.

### Option B: Attach To An Existing Chrome Session

Start Chrome with remote debugging enabled, sign in to Proton Drive Photos, then run the downloader.

Windows:

```powershell
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
```

macOS:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222
```

Linux:

```bash
google-chrome --remote-debugging-port=9222
```

If your system uses Chromium instead, substitute the correct binary name or full path.

Then run:

```bash
proton-photos-downloader --output-dir ./proton-photos-export
```

## Common Commands

Fresh browser session with verbose logs:

```bash
proton-photos-downloader --fresh --output-dir ./exports/proton-photos --verbose
```

Attach mode on a custom debugging port:

```bash
proton-photos-downloader --port 9333 --output-dir ./exports/proton-photos
```

Extract downloaded monthly ZIP files into folders:

```bash
proton-photos-unzip --base-dir ./exports/proton-photos
```

Equivalent repository-root helper script:

```bash
python unzip_all.py --base-dir ./exports/proton-photos
```

## Resume Behavior

Months already marked as `Downloaded` in `download_progress.csv` are skipped on later runs. If a run is interrupted partway through a month, that month may be retried the next time you start the tool.

## Output Layout

Inside the selected output directory:

- `downloads/`: completed monthly ZIP exports
- `download_progress.csv`: machine-readable resume state
- `downloader.log`: detailed runtime log
- `unzip_progress.log`: extraction log when using the unzip helper
- `unzipped/`: extracted archive folders when using the unzip helper

## Troubleshooting Highlights

- Chrome attach fails: make sure Chrome was launched with `--remote-debugging-port=9222` and that no other process is using that port.
- ZIP files are not landing in the expected folder in attach mode: existing Chrome profiles can ignore fresh download preferences; use `--fresh` if you want a cleaner browser environment.
- Proton keeps asking about multiple downloads: approve the prompt once in that Chrome profile, or use `--fresh`.
- The tool suddenly stops finding months or buttons: Proton may have changed the Photos UI.

More detail lives in [docs/troubleshooting.md](docs/troubleshooting.md).

## Verification Status

- Automated unit tests cover config, progress persistence, download detection, pipeline sequencing, CLI behavior, unzip behavior, and selected failure paths.
- Packaging is verified with `uv build`.
- Manual desktop validation steps live in [docs/manual-verification.md](docs/manual-verification.md).

## Development

Set up a local environment:

```bash
uv sync
```

Run the full test suite:

```bash
uv run python -m unittest discover -s tests -v
```

Build the distributable artifacts:

```bash
uv build
```

Useful docs:

- [docs/architecture.md](docs/architecture.md)
- [docs/troubleshooting.md](docs/troubleshooting.md)
- [docs/manual-verification.md](docs/manual-verification.md)
- [docs/release-checklist.md](docs/release-checklist.md)

## Limitations

- Proton UI changes can break selectors and flow assumptions.
- Download speeds and packaging delays depend on Proton and your network.
- This project currently targets the Photos experience, not the full Proton Drive file browser.
- Some media edge cases may still require manual retry or follow-up extraction checks.

## Contributing

Issues and pull requests are welcome, especially around:

- Proton UI changes that break selectors
- cross-platform Chrome launch differences
- safer recovery from interrupted or partial exports
- additional automated validation for DOM and transfer edge cases
