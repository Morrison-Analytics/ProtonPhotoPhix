JS_GET_VISIBLE_MONTHS = """
const results = [];
document.querySelectorAll('[data-testid="photos-group-checkbox"]').forEach(cb => {
    const label = cb.closest('label');
    if (!label) return;
    const clone = label.cloneNode(true);
    clone.querySelectorAll('span, svg').forEach(e => e.remove());
    const month = clone.innerText?.trim();
    if (month) {
        const container = document.querySelector('.photos-grid-container-left');
        results.push({ month, scrollTop: container?.scrollTop ?? 0 });
    }
});
return results;
"""

JS_GET_FAST_SCROLL_MONTHS = """
return Array.from(document.querySelectorAll('.fast-scroll-bar .fast-scroll-dot'))
    .map(dot => ({
        label: dot.dataset.monthyear ?? '',
        year: parseInt(dot.dataset.year ?? '0', 10),
        month: parseInt(dot.dataset.month ?? '0', 10),
        top: parseFloat(dot.dataset.top ?? '0'),
    }))
    .filter(item => item.label && item.year && item.month);
"""

JS_CLICK_FAST_SCROLL_MONTH = """
const year = String(arguments[0]);
const month = String(arguments[1]);
const dot = document.querySelector(
    `.fast-scroll-bar .fast-scroll-dot[data-year="${year}"][data-month="${month}"]`
);
if (!dot) return false;
dot.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
dot.click();
dot.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
return true;
"""

JS_CLICK_MONTH_CHECKBOX = """
const cb = document.querySelector('[data-testid="photos-group-checkbox"]');
if (cb) { cb.click(); return true; }
return false;
"""

JS_GET_SELECTION_COUNT = """
const btn = Array.from(document.querySelectorAll('button'))
    .find(b => /^\\d+ selected$/.test(b.innerText?.trim()));
if (!btn) return 0;
return parseInt(btn.innerText.trim(), 10);
"""

JS_CLEAR_SELECTION = """
const btn = Array.from(document.querySelectorAll('button'))
    .find(b => /^\\d+ selected$/.test(b.innerText?.trim()));
if (btn) { btn.click(); return true; }
return false;
"""

JS_CLICK_DOWNLOAD = """
const btn = Array.from(document.querySelectorAll('button'))
    .find(b => b.innerText?.trim() === 'Download');
if (btn) { btn.click(); return true; }
return false;
"""

JS_GET_TRANSFER_STATUS = """
const texts = Array.from(document.querySelectorAll('*'))
    .filter(el => el.children.length === 0)
    .map(el => el.innerText?.trim())
    .filter(t => t && t.length < 100 && /progress|download|%|complet|error|cancel/i.test(t));
return texts.slice(0, 8);
"""

JS_CANCEL_ALL_TRANSFERS = """
const btn = Array.from(document.querySelectorAll('button'))
    .find(b => b.innerText?.trim() === 'Cancel all');
if (btn) { btn.click(); return true; }
return false;
"""

JS_DISABLE_BEFOREUNLOAD = """
window.onbeforeunload = null;
"""
