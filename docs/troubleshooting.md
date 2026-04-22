# Troubleshooting

## Chrome Attach Fails

Symptoms:

- Selenium cannot connect to Chrome
- You see connection or debugger address errors

Checks:

- Launch Chrome with `--remote-debugging-port=9222`
- Make sure no other process is already using that port
- Close stale Chrome or Chromedriver processes and retry
- If attach mode remains unreliable, switch to `--fresh`

## Downloads Do Not Appear In The Expected Folder

Attach mode uses an existing Chrome profile, and Chrome can ignore fresh automation download preferences for that profile.

Try:

- approving Chrome's multiple-download prompt once for that profile
- using `--fresh` for a cleaner browser session
- pointing `--output-dir` at a simple local path without sync software in the middle

## Proton Buttons Or Month Anchors Are Missing

This project depends on Proton Drive's current Photos UI.

Try:

- reloading the Photos page
- re-running with `--verbose`
- checking whether Proton changed button text, layout, or test IDs

If the fast-scroll bar or group checkbox selectors changed, the automation code will need an update.

## A Month Keeps Retrying

If a month never reaches `Downloaded` in `download_progress.csv`, it will be retried on the next run.

Check:

- `downloader.log` for transfer errors or timeouts
- whether Proton created a partial ZIP but never completed it
- whether the month selection returned zero items

## Unzip Helper Reports Errors

Most unzip failures are one of these:

- the archive is incomplete or corrupted
- disk space is low
- the destination folder already contains partial output from a previous manual attempt

The unzip helper skips folders that already contain files. If you need to retry a month cleanly, remove that extracted folder first and run the command again.
