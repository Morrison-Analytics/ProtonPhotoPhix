# Manual Verification

Use this checklist before calling a release ready for wider use.

## Fresh Browser Flow

1. Run `proton-photos-downloader --fresh --output-dir <test-dir> --verbose`
2. Log in to Proton Drive Photos manually
3. Confirm the tool finds month anchors and prints a fast-scroll preview
4. Confirm the first ZIP lands in `<test-dir>/downloads`
5. Confirm `download_progress.csv` records a `Downloaded` row
6. Stop the tool mid-run and restart it
7. Confirm previously downloaded months are skipped

## Attach Flow

1. Start Chrome with `--remote-debugging-port=9222`
2. Open Proton Drive Photos and log in manually
3. Run `proton-photos-downloader --output-dir <test-dir>`
4. Confirm the tool attaches to the existing session and starts traversal
5. Confirm Chrome does not block downloads or, if it does, that approving the prompt unblocks the run

## Unzip Flow

1. Run `proton-photos-unzip --base-dir <test-dir>`
2. Confirm each archive extracts into `<test-dir>/unzipped/<zip-stem>/`
3. Re-run the command
4. Confirm already extracted folders are skipped rather than overwritten silently

## Sanity Checks

1. Inspect `downloader.log` and `unzip_progress.log`
2. Confirm no personal paths or machine-specific instructions leaked into public docs
3. Confirm README instructions match the actual CLI behavior on Windows, macOS, and Linux
