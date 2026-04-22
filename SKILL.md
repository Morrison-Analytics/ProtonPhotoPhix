# Skill: Bulk Download Proton Drive Photos via Browser Automation

## Purpose
Download all photos from Proton Drive cloud storage month-by-month using browser automation (Claude in Chrome), saving to a local folder and tracking progress in a CSV.

---

## Prerequisites
- Chrome with Claude extension installed
- Target folder created: `C:\Users\<user>\Downloads\ProtonDrivePhotos\`
- Progress CSV initialized: `download_progress.csv` with header `Month,Year,Status,FileName,DownloadedAt,Notes`
- User must log in manually to Proton Drive (2FA may be required)

---

## Key DOM Selectors (Proton Drive Photos page)

| Element | Selector / Method |
|---|---|
| Scrollable photo container | `.photos-grid-container-left` |
| Month group label (with name) | `label.checkbox-container:has([data-testid="photos-group-checkbox"])` |
| Month group checkbox | `[data-testid="photos-group-checkbox"]` |
| Read month name from label | Clone the label, remove `span`/`svg`, read `.innerText` |
| Clear selection button | `button` whose `.innerText` matches `/^\d+ selected$/` — clicking it deselects all |
| Download button | `button` with `.innerText === 'Download'` (only appears when items selected) |

**Reading month name from label (reliable method):**
```javascript
const label = document.querySelector('[data-testid="photos-group-checkbox"]').closest('label');
const clone = label.cloneNode(true);
clone.querySelectorAll('span, svg').forEach(e => e.remove());
const monthName = clone.innerText?.trim(); // e.g. "January", "March", "November 2025"
```
> Note: Current-year months show without year (e.g. "January"), older months show with year (e.g. "November 2025").

---

## Download Loop (per month)

1. **Reload** the photos page (`navigate to https://drive.proton.me/u/0/photos`) — do this at the start of EACH month to avoid virtual list state getting stuck
2. **Step-scroll** from 0 to target position using the React onScroll trick (see Scrolling section)
3. **Verify** the correct month label is visible via `label.checkbox-container:has([data-testid])`
4. **Click** `[data-testid="photos-group-checkbox"]` to select all items in that month
5. **Check count** via `button` matching `/^\d+ selected$/`
6. **If count > ~500 or total file size seems very large** → use batch splitting (see below)
7. **Click Download** button
8. **Poll** Proton's in-page transfer status for packaging progress, then `C:\Users\mitch\Downloads\` for `.crdownload` → `.zip` transition
9. **Move** completed zip to `ProtonDrivePhotos\YYYY-MM_MonthName.zip`
10. **Update CSV** with: `Month,Year,Downloaded,filename,timestamp,notes`
11. Proceed to next month (back to step 1)

---

## Scrolling Between Months — THE CRITICAL PART

The photos are in a **React virtualized scroll container** (`.photos-grid-container-left`). Setting `scrollTop` directly does NOT update the React component — you must call its internal `onScroll` handler.

### The React onScroll Trick
```javascript
const container = document.querySelector('.photos-grid-container-left');
const fiberKey = Object.keys(container).find(k => k.startsWith('__reactFiber'));
const onScroll = container[fiberKey].memoizedProps?.onScroll;

function triggerScroll(top) {
  container.scrollTop = top;
  onScroll({ target: container, currentTarget: container });
}
```

### Step-Scroll Pattern (Required)
You MUST step through positions incrementally — do NOT jump directly to the target. Large single jumps leave the virtual list stuck at its previous render position.

```javascript
// Step from 0 to target in 1000px increments, 300ms apart
const target = 12000; // example: January 2026
const steps = [];
for (let pos = 1000; pos <= target; pos += 1000) steps.push(pos);
steps.forEach((pos, i) => setTimeout(() => triggerScroll(pos), i * 300));
// Then wait ~(steps.length * 300 + 2000)ms before reading the DOM
```

**If the virtual list gets stuck** (rendered range doesn't match scrollTop):
- Navigate to `https://drive.proton.me/u/0/photos` to reload the page
- Step-scroll from 0 again

### Known Month Header Positions (approximate, may shift slightly between sessions)
| Month | Year | Approx scrollTop |
|---|---|---|
| April | 2026 | 0 |
| March | 2026 | ~3,725 |
| February | 2026 | ~8,828 |
| January | 2026 | ~12,093 |
| November | 2025 | ~19,312 |

> These positions are consistent within a session. After a page reload, they stay the same.
> Scroll a few hundred px BEFORE the target position so the header is in the viewport.

### Detecting What's Currently Rendered
```javascript
const container = document.querySelector('.photos-grid-container-left');
const tops = Array.from(container.querySelectorAll('[style*="top:"]'))
  .map(el => parseFloat(el.getAttribute('style').match(/top:\s*([\d.]+)/)?.[1] || 0))
  .filter(v => v > 0).sort((a,b) => a-b);
console.log('Rendered range:', Math.round(tops[0]), '-', Math.round(tops[tops.length-1]));
```
If the rendered range doesn't bracket your scrollTop, the virtual list is stuck → reload page.

---

## Clearing Selection

**IMPORTANT:** Do NOT try to individually uncheck checkboxes to deselect — when the virtual list re-renders, `.click()` on previously-checked items will SELECT newly-rendered unchecked items instead.

**Correct method:** Click the `{N} selected` button.

```javascript
const selectedBtn = Array.from(document.querySelectorAll('button'))
  .find(b => b.innerText?.trim().match(/^\d+ selected$/));
selectedBtn?.click();
```

---

## Batch Splitting (when a month exceeds Proton's size limit)

Signs a batch is too large:
- Download stalls at 0 MB for > 3 minutes with no Proton packaging progress shown
- Error toast appears on the page
- Proton packaging never reaches 100%

**Splitting strategy using Shift+Click:**
1. Click the first photo in the month to select it
2. Shift+click a photo ~halfway through the month
3. Download → move → record as `_part1`
4. Clear selection, then shift+click from mid-point to last photo
5. Download → move → record as `_part2`

*(Exact individual photo selectors TBD — inspect DOM when needed)*

---

## Monitoring Download Progress

### Check Proton's server-side packaging status (in-page):
```javascript
const statusEls = Array.from(document.querySelectorAll('*'))
  .filter(el => el.children.length === 0)
  .map(el => el.innerText?.trim())
  .filter(t => t && /progress|download|error|fail|%/i.test(t) && t.length < 80);
```
Proton packages server-side first (can take 1–5 min at 0 MB on disk), then streams. The in-page status shows packaging % before the `.crdownload` file starts growing.

### Check disk (PowerShell — keep commands SHORT, no sleep loops):
```powershell
$cr = Get-ChildItem "C:\Users\mitch\Downloads" -Filter "*.crdownload" | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$z  = Get-ChildItem "C:\Users\mitch\Downloads" -Filter "*.zip" | Where-Object { $_.LastWriteTime -gt (Get-Date).AddMinutes(-60) } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Write-Host "CR: $(if($cr){"$($cr.Name) $([math]::Round($cr.Length/1MB,2))MB"} else {"none"}) | ZIP: $(if($z){"$($z.Name) $([math]::Round($z.Length/1MB,2))MB"} else {"none"})"
```
> **IMPORTANT**: Do NOT use `Start-Sleep` inside PowerShell commands — the MCP tool has a 60s timeout. Poll by calling the tool repeatedly instead (~60s between calls).

Download is complete when: no `.crdownload` exists AND a new `.zip` exists with recent `LastWriteTime`.

Zip names follow pattern: `Download YYYY-MM-DDThh-mm-ss-mssZ.zip`

---

## File Naming Convention
`YYYY-MM_MonthName[_partN].zip`

Examples: `2026-04_April.zip`, `2026-03_March.zip`, `2025-12_December_part1.zip`

---

## Progress CSV Format
```
Month,Year,Status,FileName,DownloadedAt,Notes
April,2026,Downloaded,2026-04_April.zip,2026-04-21 10:55:27,200 items - 824 MB
March,2026,Partial,2026-03_March_PARTIAL_91items.zip,...,Accidental partial
March,2026,Downloaded,2026-03_March.zip,2026-04-21 11:04:48,279 items - 3081 MB
February,2026,Downloaded,2026-02_February.zip,2026-04-21 11:27:17,174 items - 829 MB
```
**Statuses:** `Downloaded`, `Partial`, `Skipped`, `Failed`, `In Progress`

---

## Known Issues & Gotchas

1. **Virtual list stuck after download**: After a download completes, the virtual list React state can get out of sync. Always do a soft page reload (`navigate to photos URL`) before navigating to the next month.
2. **Step-scroll required**: Never jump directly to a large scrollTop — always step in 1000px increments at 300ms intervals via the React onScroll trick.
3. **Accidental selections on scroll**: Cleared items can get re-selected if you scroll while items are still technically selected. Always clear selection BEFORE scrolling.
4. **Don't iterate checkboxes to deselect**: Calls `.click()` on rendered checkboxes will SELECT new items as virtual list re-renders. Use the `{N} selected` button instead.
5. **Long packaging time**: Proton packages photos server-side first. Expect 1–5 min at 0 MB on disk. Monitor via in-page Proton status, not just disk.
6. **PowerShell timeout**: MCP PowerShell tool times out at 60s. Use short single-shot commands; poll by calling them repeatedly (not `Start-Sleep` inside a command).
7. **`chrome://settings` inaccessible**: Cannot navigate there via extension. Set Chrome download folder manually or via registry if needed.
8. **Browser visibility**: Chrome does NOT need to be focused/visible. JavaScript `.click()` and `onScroll` calls work on background tabs.
9. **Year labels**: Current-year months omit the year (e.g. "January"). Older months include it (e.g. "November 2025"). Infer year from position in timeline.
10. **scrollHeight varies**: The total `scrollHeight` of the photos container can differ between sessions (e.g. 121,848 vs 167,927). Month header `top` positions are consistent within a session but verify after reload.

---

## Session Resume

1. Check `download_progress.csv` for the last `Downloaded` entry
2. Navigate to `https://drive.proton.me/u/0/photos`
3. Step-scroll from 0 to the expected position of the NEXT month
4. Verify correct month label, then continue the loop

---

*Last updated: 2026-04-21 | Version: 2.0*
