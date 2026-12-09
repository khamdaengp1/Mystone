---
name: den-qa
description: "QA localization and UI defect scanning, pointer-annotated screenshot capture, and consolidated Google Sheets bug reporting. Use when auditing web applications across multiple locales (Lao, Vietnamese, English, Chinese), verifying i18n coverage, detecting hardcoded strings, raw i18n keys or text leaks, checking text overflow, encoding and typography, capturing screenshots with red pointer bounding boxes for all defects on a page, and recording grouped bugs into a test tracker or spreadsheet (1 page = 1 row). RBAC / API scope audits live in the separate `den-qa-rbac` skill.\n"
---

# QA Localization & UI Defect Reporting Skill

Comprehensive workflow for auditing web applications for internationalization (i18n), localization (L10n), and UI defects across multiple languages (e.g., Lao, Vietnamese, English, Chinese). Enforces strict **Page-Level Defect Consolidation (1 Page = 1 Row)**, automated **Visual Pointer Annotations (Red Rectangle Boxes)** on screenshots, upload to a **controlled** image host, and standardized Google Sheets logging with **per-item severity and status**.

---

## Prerequisites

| Requirement | Used in | If missing |
| :--- | :--- | :--- |
| Playwright (Python) + Pillow | Phases 2-3 | `pip install playwright pillow && playwright install chromium` |
| `gsheets` CLI | Phases 5-6 | Export the rows to CSV and paste them into the sheet manually |
| `browser` subagent | Phase 6 | Skip the live walkthrough and mark findings "headless-only, unverified" |
| `QA_UPLOAD_URL` and `QA_UPLOAD_TOKEN` env vars | Phase 4 | Keep screenshots as local files and attach them manually. **Do not fall back to a public host.** |

Never write secrets (API keys, tokens, passwords) into this file or into reports. Read them from environment variables.

---

## Core Operating Principles

### 1. The Golden Rule: 1 Page = 1 Row (Grouped Defects)
> [!IMPORTANT]
> **Never split multiple bugs occurring on the same page into separate spreadsheet rows.**
> If a single screen/page has 2 or more bugs, they **MUST** be consolidated into **1 single row / list item**.
> - **Title:** Summarize the defect category for that page (e.g., `Multiple UI & Localization Bugs on Consultation Registration Page (Lao UI)`).
> - **Description:** Itemize every defect with its own severity and status: `(1) [High][Open] ...; (2) [Low][Open] ...; (3) [Medium][Fixed] ...`.
> - **Recommendation / Note:** Itemize the exact proposed fix matching the numbers: `1) ...; 2) ...; 3) ...`.
> - **Screenshot:** A single screenshot of that page showing **red rectangle boxes pointing to each and every defect**, numbered to match the description.
> - **Row-level Priority** = the highest severity among items that are not yet Fixed. **Row-level Status** = `Open` while any item is Open, `Fixed` only when all items are Fixed, `Closed` only after all are verified.

### 2. Visual Pointer Boxes on Screenshots
- Every detected defect must be enclosed in a visible **Red Rectangle Box** (border 3-4px, color `#FF0000`), with a small numbered badge (1, 2, 3...) matching the description numbering.
- Box the **whole control**, not just the defective part. A placeholder cannot be boxed on its own, so box the whole input.
- Ensure all defects on the page are visible in the capture. See Phase 3 for DPR and scroll-container handling.
- Upload the annotated screenshot to the **controlled host** (Phase 4), never to a public image service.

### 3. Lao Language Code Standard (`LA`, Never `LO`)
- Always write and refer to the Lao language code as **`LA`** (e.g., `LA/EN/VI`, `Lao (LA)`) in all reports, test cases, spreadsheets, and UI checks (and flag `LO` as a localization defect if Unitel standard requires `LA`).

### 4. Severity Rubric (apply per item)

| Severity | Definition | Examples |
| :--- | :--- | :--- |
| **Critical** | Blocks a user task, exposes data, or shows legally/financially wrong content. | Wrong currency or amount; raw stack trace; another tenant's data visible; form cannot be submitted in the locale. |
| **High** | Task is possible but the user is misled or the page is unusable in the locale. | Wrong-language text on a primary action; phone placeholder with the wrong country code; raw i18n keys on a main screen; clipped button label hiding the action. |
| **Medium** | Visible quality defect that does not mislead. | One untranslated catalog item; inconsistent date format; unnatural literal translation of a UI term; text truncated but still understandable. |
| **Low** | Cosmetic or polish. | Minor spacing from longer text; tab title not translated; punctuation or spacing differences. |

When unsure between two levels, pick the higher one and note the reason in the description.

### 5. Per-Item Status
Each numbered item carries its own status: `Open` / `Fixed` / `Verified` / `Won't Fix`. Update the item's tag in the Description when it changes, and recompute the row-level Status and Priority as defined in Principle 1.

---

## Defect Detection Checklist

When auditing a page in a specific language (e.g., Lao `LA`, English `EN`, Chinese `ZH`):

| Check Category | What to Look For | Example Defect |
| :--- | :--- | :--- |
| **1. Text Leaks (Foreign Language Strings)** | Text displayed in a language different from the selected locale. | `Số di động Lào (020 hoặc 030) để Unitel liên hệ...` displayed when locale is `LA`. |
| **2. Placeholder & Hint Format Mismatches** | Placeholders showing foreign country codes, foreign language abbreviations, or mismatched formats. | Phone placeholder `+62 21 ...` instead of Lao `+856 20/21`; Tax ID showing `VD:` instead of Lao `ຕົວຢ່າງ:`. |
| **3. Untranslated Catalog Items** | Static options, dropdowns, or checkbox labels returned from backend APIs in only one language. | Checkbox `International DPLC` in English while surrounding items are Lao. |
| **4. Unnatural / Literal Translations** | Technical terms translated too literally or without localized IT context. | "Portal" translated as `ປະຕູ` (physical door) instead of `ລະບົບ Portal`. |
| **5. Font & Typography Fallbacks** | CSS lacking proper font-family for non-Latin scripts, causing fallback and clipped vowel marks. | Lao text rendered without `Noto Sans Lao` or `Saysettha OT`, causing diacritic clipping. |
| **6. i18n Dictionary Key Parity** | Comparing client locale dictionaries against Master (e.g., Vietnamese). | `/api/v1/public/i18n/la` has 2,215 keys vs VI Master with 2,346 keys. |
| **7. Dev/Spec Artifacts & Fake Data** | Debug badges, internal SRS/BR/OPEN tags, personal dev emails, or `DEMO_*` routes left in UAT. | Sidebar showing `Live data (backend)`, alert showing `(BR-010)`. |
| **8. Date, Currency & Pagination Leaks** | Mixed ISO vs `DD/MM/YYYY`, wrong thousand separator, or untranslated pagination buttons. | `2026-11-25` next to `07/10/2026`; `190,000 LAK` instead of `190.000 LAK`; `Trang sau` next to `ໜ້າກ່ອນ`. |
| **9. Raw i18n Keys in the UI** | Dictionary keys shown instead of translated text (missing key with no fallback). | Button reads `common.save`; heading reads `register.consult.title`. |
| **10. Unresolved Placeholders** | Interpolation tokens not replaced. | `Xin chao {name}`, `Total: %s`, `{{count}} items`, `%1$s`. |
| **11. Text Overflow / Truncation** | Lao and Vietnamese strings are often longer or taller than English: clipped buttons, ellipsis hiding meaning, overlapping labels, vowel/tone marks cut off by `line-height` or `overflow: hidden`. | Lao button label cut to `ບັນທຶກຂໍ້ມ...`; tabs wrapping onto two lines and overlapping content. |
| **12. Lao Line-Breaking** | Lao has no spaces between words, so wrapping can split mid-word or overflow the container. Check `word-break`, `overflow-wrap`, and `line-break`; Lao dictionary-based breaking depends on the browser and a correct `lang="lo"`. | Long Lao sentence overflowing a card, or breaking in the middle of a word. |
| **13. Mojibake / Encoding Errors** | Garbled characters, `?`, `□`, ``, or `Ã¡`-style sequences from wrong charset, DB collation, or double-encoding. Check pages, API JSON, exported CSV/Excel, and URL-encoded values. | `à»\u0083àº...` instead of Lao; Vietnamese `Ä\u0091` instead of `đ`. |
| **14. Plural & Gender Forms** | Counts and messages built by concatenation, wrong plural for English, hardcoded gendered forms or honorifics. Lao/Vietnamese/Chinese have no inflected plural, so check for stray English `(s)` or "1 items". | `1 items`, `Selected 0 file(s)`; wrong honorific (`Mr.`/`Ms.`) for the user's gender. |
| **15. Sorting & Collation** | Lists sorted by byte/code point instead of locale (Lao consonant order, Vietnamese diacritics such as `a, ă, â`), mixed-script lists grouped wrongly. | Vietnamese names with diacritics sorted after `z`; Lao names not in consonant order. |
| **16. Mixed Scripts in One Label** | Two scripts in a single label or sentence: Lao + Latin, Lao + Vietnamese, Lao + Chinese. Includes leftover source-language words and inconsistent brand/product naming. | `ເລືອກ Service ທີ່ຕ້ອງການ` when the term should be translated; label with both Lao and Vietnamese words. |
| **17. Page Title & Meta Tags** | `<title>`, meta description, `og:*` tags, `<html lang>`, favicon alt text, `aria-label`, and image `alt` text not localized or left as the default/framework name. | Browser tab shows `React App` or the Vietnamese title in the Lao UI; `<html lang="en">` on the Lao page. |
| **18. Email, SMS & PDF Outputs** | Notifications and generated documents triggered by the page: subject, body, templates, fonts embedded in PDF (missing Lao glyph boxes), SMS length/encoding (UCS-2 for Lao), date/currency formats, links. | OTP SMS arrives in Vietnamese for a Lao user; PDF invoice shows empty boxes for Lao text; email subject untranslated. |

> RBAC / API-scope parity checks (formerly item 9) moved to the separate **`den-qa-rbac`** skill. Use it when the task is about roles, permissions, or direct API access.

---

## Step-by-Step Workflow

### Phase 1: Locale Setup & Target Navigation
1. Set the target language through the UI language switcher, or via storage. The storage key is app-specific, so take it as a parameter:
   ```python
   LANG_KEY = os.environ.get("QA_LANG_KEY", "uccp.lang")   # app-specific, e.g. "uccp.lang"
   page.evaluate(f'''() => {{
       localStorage.setItem("{LANG_KEY}", "la");
       window.dispatchEvent(new Event("storage"));
   }}''')
   page.reload()
   ```
2. Navigate to target routes (e.g., `/`, `/login`, `/register`, `/register?type=consult`, `/tickets`).
3. Wait for dynamic content and translation bundles (`page.wait_for_load_state("networkidle")`), then wait for fonts: `page.evaluate("document.fonts.ready")`.

### Phase 2: Defect Extraction & Bounding Box Calculation
Collect each defective element's rectangle in **CSS pixels, relative to the document**, with a numeric label. Also record the device pixel ratio and any scroll container the element lives in.
```python
coords = page.evaluate('''(selectors) => {
    const out = [];
    selectors.forEach((sel, i) => {
        const el = document.querySelector(sel);
        if (!el) { out.push({n: i + 1, sel, found: false}); return; }
        // find nearest scrollable ancestor (inner scroll container), if any
        let sc = el.parentElement, scroller = null;
        while (sc && sc !== document.body) {
            const s = getComputedStyle(sc);
            if (/(auto|scroll)/.test(s.overflowY + s.overflowX) &&
                (sc.scrollHeight > sc.clientHeight || sc.scrollWidth > sc.clientWidth)) { scroller = sc; break; }
            sc = sc.parentElement;
        }
        const inIframe = !!el.ownerDocument.defaultView.frameElement;
        const r = el.getBoundingClientRect();
        out.push({
            n: i + 1, sel, found: true,
            x: Math.round(r.left + window.scrollX),
            y: Math.round(r.top + window.scrollY),
            w: Math.round(r.width), h: Math.round(r.height),
            inScroller: !!scroller, inIframe,
            sticky: ['fixed', 'sticky'].includes(getComputedStyle(el).position)
        });
    });
    return {dpr: window.devicePixelRatio, items: out};
}''', DEFECT_SELECTORS)
```
- Selectors must point to the **whole control** (the `<input>`, not its placeholder).
- Items with `inScroller`, `inIframe`, or `sticky` set need the fallback in Phase 3, Method B.

### Phase 3: Screenshot Capture & Red Box Annotation

**Method A (preferred): inject DOM overlay boxes, then screenshot.** The browser draws the boxes where the elements really are, so DPR, inner scroll containers, and sticky headers all stay correct.
```python
page.evaluate('''(items) => {
    items.filter(i => i.found).forEach(i => {
        const el = document.querySelector(i.sel);
        const r = el.getBoundingClientRect();
        const box = document.createElement('div');
        box.className = '__qa_box';
        Object.assign(box.style, {
            position: 'fixed', left: (r.left - 6) + 'px', top: (r.top - 6) + 'px',
            width: (r.width + 12) + 'px', height: (r.height + 12) + 'px',
            border: '4px solid #FF0000', boxSizing: 'border-box',
            pointerEvents: 'none', zIndex: 2147483647
        });
        const badge = document.createElement('span');
        badge.textContent = i.n;
        Object.assign(badge.style, {
            position: 'absolute', top: '-14px', left: '-14px', background: '#FF0000',
            color: '#fff', font: 'bold 14px sans-serif', borderRadius: '50%',
            width: '24px', height: '24px', textAlign: 'center', lineHeight: '24px'
        });
        box.appendChild(badge);
        document.body.appendChild(box);
    });
}''', coords['items'])
page.screenshot(path='annotated_page.png', full_page=True, scale='css')
```
Notes:
- Overlays use `position: fixed`, so for a `full_page` capture of a long page, take one **viewport** screenshot per group of defects (scroll each defect into view with `el.scrollIntoView({block: 'center'})`, re-run the injection, capture), then stitch or attach multiple images when defects are far apart. Keep the "1 page = 1 row" rule: all images go in the same row's Screenshot cell, separated by a space or newline.
- For defects inside an inner scroll container, scroll the element into view inside its container first, then capture the viewport.
- Remove overlays afterward: `document.querySelectorAll('.__qa_box').forEach(e => e.remove())`.

**Method B (fallback): draw with Pillow.** Use only when overlay injection is blocked (CSP, canvas-only UIs). You **must** scale CSS-pixel coordinates by the device pixel ratio, and you must not use this for `inScroller`, `inIframe`, or `sticky` items without first scrolling them into view and capturing a viewport screenshot.
```python
from PIL import Image, ImageDraw, ImageFont

dpr = coords['dpr']
page.screenshot(path='raw_page.png', full_page=True)          # default scale = device pixels
img = Image.open('raw_page.png').convert('RGB')
draw = ImageDraw.Draw(img)
font = ImageFont.load_default()

def draw_red_pointer(rect, n, padding=6, width=4):
    x1 = max(0, (rect['x'] - padding) * dpr)
    y1 = max(0, (rect['y'] - padding) * dpr)
    x2 = (rect['x'] + rect['w'] + padding) * dpr
    y2 = (rect['y'] + rect['h'] + padding) * dpr
    for w in range(width):
        draw.rectangle([x1 - w, y1 - w, x2 + w, y2 + w], outline='#FF0000')
    draw.ellipse([x1 - 14, y1 - 14, x1 + 10, y1 + 10], fill='#FF0000')
    draw.text((x1 - 6, y1 - 11), str(n), fill='#FFFFFF', font=font)

for item in coords['items']:
    if item['found'] and not (item['inScroller'] or item['inIframe'] or item['sticky']):
        draw_red_pointer(item, item['n'])
    else:
        print(f"WARN item {item['n']} needs Method A or a viewport capture")

img.save('annotated_page.png')
```

**Before upload, check:** every defect number in the description has a visible box and badge in the image. If one is missing, fix the capture before uploading.

### Phase 4: Image Upload to a Controlled Host
Screenshots of internal environments (UAT, staging) can contain customer data, emails, tokens, and internal tags (BR/SRS). **Upload only to an internal or access-controlled store, never to a public image service.** Configure it through environment variables; never hardcode a key.

1. **Redact first.** Blur or box out customer names, phone numbers, emails, tokens, session IDs, and anything personal that is not itself the defect. Prefer test accounts and fake data.
2. **Check size.** Keep the file under the host's limit (default 10 MB). If larger, downscale or save as optimized PNG/WebP.
3. **Upload with error handling:**
```python
import os, sys, time, requests

UPLOAD_URL = os.environ.get("QA_UPLOAD_URL")      # internal, access-controlled endpoint
UPLOAD_TOKEN = os.environ.get("QA_UPLOAD_TOKEN")  # never commit this value
MAX_BYTES = int(os.environ.get("QA_UPLOAD_MAX_BYTES", 10 * 1024 * 1024))

def upload_screenshot(path, retries=3):
    if not UPLOAD_URL or not UPLOAD_TOKEN:
        raise RuntimeError("QA_UPLOAD_URL / QA_UPLOAD_TOKEN not set. Keep the file local and attach it manually.")
    if os.path.getsize(path) > MAX_BYTES:
        raise RuntimeError(f"{path} exceeds {MAX_BYTES} bytes. Downscale and retry.")
    for attempt in range(1, retries + 1):
        try:
            with open(path, 'rb') as f:
                r = requests.post(UPLOAD_URL, headers={"Authorization": f"Bearer {UPLOAD_TOKEN}"},
                                  files={"file": f}, timeout=30)
            if r.status_code == 429:               # rate limited
                time.sleep(2 ** attempt); continue
            r.raise_for_status()
            url = r.json().get("url")              # adapt the key to your host's response
            if not url:
                raise ValueError(f"No URL in response: {r.text[:200]}")
            return url
        except (requests.RequestException, ValueError) as e:
            print(f"upload attempt {attempt} failed: {e}", file=sys.stderr)
            time.sleep(2 ** attempt)
    raise RuntimeError("Upload failed after retries. Do not write a row with an empty Screenshot URL; report the failure.")
```
4. If a key was ever committed to a skill, repo, or chat, **treat it as compromised: rotate it** at the provider and remove it from history.

### Phase 5: Google Sheets Consolidation (1 Row per Page)
Use the namespaced `gsheets` CLI (`gsheets readonly read` to inspect existing headers/rows, and `gsheets mutate batch` with a JSON file to write cleanly without Windows `.cmd` escaping or comma-splitting issues):
```bash
# 1. Inspect sheet tabs & existing headers
gsheets readonly info <SPREADSHEET_ID>
gsheets readonly read <SPREADSHEET_ID> "'<TAB>'!A1:R5" --json

# 2. Write rows cleanly via JSON batch file (UTF-8 safe for Lao/Vietnamese/commas/&/newlines)
# batch_ops.json format:
# [{"op": "write", "range": "'<TAB>'!A2:P2", "data": [["1", "PYC-582", ...]]}]
gsheets mutate batch <SPREADSHEET_ID> -f batch_ops.json
```
Always read the target sheet's header row first and **follow its columns** where it differs from the schema below.

#### Standard QA Schema (16 columns, the last two optional)
1. **Index #**: Consecutive test/bug number.
2. **Request Code**: Feature/Ticket ID (e.g. `PYC-551`).
3. **Function**: Specific page or component URL.
4. **Title**: Grouped title specifying multiple bugs on that page.
5. **Description**: `On [Page] in [Locale]: (1) [Severity][Status] Bug 1; (2) [Severity][Status] Bug 2; ...`
6. **Screenshot**: URL(s) of the annotated screenshot(s) from the controlled host.
7. **Status**: Row-level `Open` / `In Progress` / `Fixed` / `Closed` (derived from the items).
8. **Bug Environment**: `UAT (10.120.44.70:8088)` / `Production` / `Staging`.
9. **Priority**: Row-level `Critical` / `High` / `Medium` / `Low` (highest unfixed item).
10. **Module**: System module name.
11. **Status Tester Unitel**: `New` / `Pending` / `Verified`.
12. **Note**: Numbered fix instructions matching the description: `1) ...; 2) ...; 3) ...`.
13. **cURL**: Associated API endpoint or curl reproduction if applicable.
14. **Created By**: `QA Tester`.
15. *(Optional)* **Step to Recheck**: Numbered manual re-verification steps (`Account -> URL -> Action -> Expected PASS criteria`).
16. *(Optional)* **Recheck Result (P/F)**: Blank column for manual Pass/Fail tracking during re-testing.

---

### Phase 6: Interactive Live Browser Walkthrough & Verified Dev Bug Log Transfer
When the user wants to visually verify bugs step-by-step before logging them to an official Dev/Project Bug Sheet (e.g., `Log-Bug`):
1. **Live Walkthrough (`browser` subagent):** Reuse a single `browser` subagent session across follow-ups on the same target site. Walk through each bug visibly (login with the exact test role, navigate to the exact route, trigger the defect, and leave the browser open on the defect screen for the user to inspect).
2. **Live Fact-Checking (Zero False Positives):** Update or drop any finding that live verification shows was already fixed or behaves differently than an initial headless scan (e.g., dropdown options that load lazily on open, or buttons that are already disabled). Mark dropped items `Won't Fix` or remove them, and recompute the row's Priority and Status.
3. **Schema-Matched Transfer to Dev Sheet:** Read the target Dev Bug Log sheet's header and existing rows (`gsheets readonly read`) first, then map each confirmed bug into the exact target columns, tester name, and language (e.g., Vietnamese for Dev team) using `gsheets mutate batch`. Carry the per-item severity and status across.
4. **Page-by-Page Manual Retest Workbook (Optional):** When requested, generate a structured `.xlsx` workbook grouped strictly by URL path (`PAGE: /login`, etc.) with granular positive/negative/i18n test cases per page and a `0_Summary` tab using `COUNTIF` formulas for live `Pass (P)` / `Fail (F)` / `Pending` tracking.
