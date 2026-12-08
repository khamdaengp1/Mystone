---
name: den-qa
description: >
  QA localization and UI defect scanning, pointer-annotated screenshot capture,
  and consolidated Google Sheets bug reporting. Use when auditing web applications
  across multiple locales (Lao, Vietnamese, English, Chinese), verifying i18n
  coverage, detecting hardcoded strings or text leaks, capturing screenshots with
  red pointer bounding boxes for all defects on a page, and recording grouped
  bugs into a test tracker or spreadsheet (1 page = 1 row).
---

# QA Localization & UI Defect Reporting Skill

Comprehensive workflow for auditing web applications for internationalization (i18n), localization (L10n), and UI defects across multiple languages (e.g., Lao, Vietnamese, English, Chinese). Enforces strict **Page-Level Defect Consolidation (1 Page = 1 Row)**, automated **Visual Pointer Annotations (Red Rectangle Boxes)** on screenshots, public image hosting, and standardized Google Sheets logging.

---

## 🎯 Core Operating Principles

### 1. The Golden Rule: 1 Page = 1 Row (Grouped Defects)
> [!IMPORTANT]
> **Never split multiple bugs occurring on the same page into separate spreadsheet rows.**
> If a single screen/page has 2 or more bugs (e.g., a phone input placeholder bug, a text leak, and an untranslated button), they **MUST** be consolidated into **1 single row / list item**.
> - **Title:** Summarize the defect category for that page (e.g., `Multiple UI & Localization Bugs on Consultation Registration Page (Lao UI)`).
> - **Description:** Itemize every defect clearly as `(1) ...; (2) ...; (3) ...; (4) ...`.
> - **Recommendation / Note:** Itemize the exact proposed fix for each defect matching the numbers `1) ...; 2) ...; 3) ...`.
> - **Screenshot:** A single screenshot of that page showing **red rectangle boxes pointing to each and every defect** on the page.

### 2. Visual Pointer Boxes on Screenshots
- Every detected defect must be enclosed in a visible **Red Rectangle Box** (border width 3–4px, color `#FF0000` or `#E53E3E`).
- Use `getBoundingClientRect()` relative to viewport or full-page coordinates to accurately calculate the defect coordinates.
- Ensure all defects on the page are visible in the capture (use `full_page=True` or scroll/zoom if defects span across sections).
- Upload the annotated screenshot to a permanent, accessible image host (e.g., `freeimage.host` or `ibb.co`) to generate a direct viewer link for the QA sheet.

---

## 🔍 Defect Detection Checklist

When auditing a page in a specific language (e.g., Lao `lo`, English `en`, Chinese `zh`):

| Check Category | What to Look For | Example Defect |
| :--- | :--- | :--- |
| **1. Text Leaks (Foreign Language Strings)** | Text displayed in a language different from the selected locale (e.g., Vietnamese leaking into Lao UI). | `Số di động Lào (020 hoặc 030) để Unitel liên hệ...` displayed when locale is `lo`. |
| **2. Placeholder & Hint Format Mismatches** | Placeholders showing foreign country codes, foreign language abbreviations, or mismatched formats. | Phone field placeholder showing Indonesia code `+62 21 …` instead of Lao `+856 20/21`; Tax ID showing `VD:` (Vietnamese for "Ví dụ") instead of Lao `ຕົວຢ່າງ:`. |
| **3. Untranslated Catalog Items** | Static options, dropdowns, or checkbox labels returned from backend APIs in only one language. | Service catalog checkbox displaying `International DPLC` in English while surrounding items are Lao (`ອິນເຕີເນັດທຸລະກິດ`). |
| **4. Unnatural / Literal Translations** | Technical terms translated too literally or without localized IT context. | "Portal" translated as `ປະຕູ` (physical door) instead of `ລະບົບ Portal` or `ເວັບໄຊ Portal`. |
| **5. Font & Typography Fallbacks** | CSS lacking proper font-family declarations for non-Latin scripts, causing browser fallback and clipped vowel marks. | Lao text rendered with default system fonts missing `Noto Sans Lao` or `Saysettha OT`, causing diacritic clipping. |
| **6. i18n Dictionary Key Parity** | Comparing client locale dictionaries against Master (e.g., Vietnamese). | API `/api/v1/public/i18n/lo` has 2,215 keys vs VI Master with 2,346 keys (131 missing keys falling back to VI). |
| **7. Dev/Spec Artifacts & Fake Data** | Debug badges, internal SRS/BR/OPEN tags, personal dev emails, or `DEMO_*` / fake upstream routes left in UAT. | Sidebar showing `ຂໍ້ມູນຈິງ (backend)` / `Live data (backend)`, alert showing `(BR-010)`, or `DEMO_ADMIN_ONLY` routes enabled in UAT. |
| **8. Date, Currency & Pagination Leaks** | Mixed ISO `YYYY-MM-DD` vs `DD/MM/YYYY`, wrong thousand separator (`,` vs `.`), or untranslated pagination buttons. | VSA expiry showing `2026-11-25` next to `07/10/2026`, `190,000 LAK` instead of `190.000 LAK`, or `Trang sau` next to `ໜ້າກ່ອນ`. |
| **9. UI vs API RBAC & Scope Parity** | Low-privilege or read-only roles seeing active write buttons in UI, or bypassing UI `/forbidden` via direct `GET` API calls. | Read-only `partner_viewer` seeing enabled Edit/SMS/VAS buttons in AIO, or `GET /api/v1/workspace/settings` returning `200 OK` while UI blocks `/workspace/settings`. |

---

## 🛠️ Step-by-Step Workflow

### Phase 1: Locale Setup & Target Navigation
1. Set the target language in local storage / session storage or via the UI language switcher:
   ```javascript
   localStorage.setItem("uccp.lang", "lo");
   window.dispatchEvent(new Event("storage"));
   location.reload();
   ```
2. Navigate to target routes (e.g., `/`, `/login`, `/register`, `/register?type=consult`, `/tickets`, etc.).
3. Allow dynamic contents and translation bundles to load (`domcontentloaded` or network idle).

### Phase 2: Defect Extraction & Bounding Box Calculation
Extract element coordinates for all defective elements on the page:
```python
coords = page.evaluate('''() => {
    const getRect = (el) => {
        if (!el) return null;
        const r = el.getBoundingClientRect();
        return {
            x: Math.round(r.left + window.scrollX),
            y: Math.round(r.top + window.scrollY),
            w: Math.round(r.width),
            h: Math.round(r.height)
        };
    };
    return {
        bug1: getRect(element1),
        bug2: getRect(element2),
        bug3: getRect(element3)
    };
}''')
```

### Phase 3: Screenshot Capture & Red Box Annotation
Capture the screenshot and draw red pointer boxes around every identified bug:
```python
from PIL import Image, ImageDraw

page.screenshot(path='raw_page.png', full_page=True)
img = Image.open('raw_page.png')
draw = ImageDraw.Draw(img)

def draw_red_pointer(draw_obj, rect, padding=6, width=4):
    if not rect: return
    x1 = max(0, rect['x'] - padding)
    y1 = max(0, rect['y'] - padding)
    x2 = rect['x'] + rect['w'] + padding
    y2 = rect['y'] + rect['h'] + padding
    for w in range(width):
        draw_obj.rectangle([x1 - w, y1 - w, x2 + w, y2 + w], outline='#FF0000')

for key, rect in coords.items():
    draw_red_pointer(draw, rect)

img.save('annotated_page.png')
```

### Phase 4: Image Upload to Public Host
Upload the annotated image to an image host (e.g., `freeimage.host` API) to get a clean public viewer URL:
```python
import base64, requests

with open('annotated_page.png', 'rb') as f:
    b64 = base64.b64encode(f.read()).decode('utf-8')

response = requests.post(
    'https://freeimage.host/api/1/upload',
    data={
        'key': '6d207e02198a847aa98d0a2a901485a5',
        'action': 'upload',
        'source': b64,
        'format': 'json'
    }
)
viewer_url = response.json().get('image', {}).get('url_viewer')
```

### Phase 5: Google Sheets Consolidation (1 Row per Page)
Use the modern namespaced `gsheets` CLI (`gsheets readonly read` to inspect existing headers/rows, and `gsheets mutate batch` with a JSON file to write cleanly without Windows `.cmd` escaping or comma-splitting issues):
```bash
# 1. Inspect sheet tabs & existing headers
gsheets readonly info <SPREADSHEET_ID>
gsheets readonly read <SPREADSHEET_ID> "'<TAB>'!A1:R5" --json

# 2. Write rows cleanly via JSON batch file (UTF-8 safe for Lao/Vietnamese/commas/&/newlines)
# batch_ops.json format:
# [{"op": "write", "range": "'<TAB>'!A2:P2", "data": [["1", "PYC-582", ...]]}]
gsheets mutate batch <SPREADSHEET_ID> -f batch_ops.json
```

#### Standard 14-Column QA Schema (+ Optional Recheck Columns):
1. **Index #**: Consecutive test/bug number (e.g. `1`, `2`, `3`).
2. **Request Code**: Feature/Ticket ID (e.g. `PYC-551`).
3. **Function**: Specific page or component URL (e.g. `Consultation Form (/register?type=consult)`).
4. **Title**: Grouped title specifying multiple bugs on that page.
5. **Description**: Itemized defect list: `On [Page] in [Locale]: (1) [Bug 1]; (2) [Bug 2]; (3) [Bug 3]...`.
6. **Screenshot**: Direct URL of the multi-boxed screenshot (`https://freeimage.host/...` or `https://ibb.co/...`).
7. **Status**: `Open` / `In Progress` / `Fixed` / `Closed`.
8. **Bug Environment**: `UAT (10.120.44.70:8088)` / `Production` / `Staging`.
9. **Priority**: `Critical` / `High` / `Medium` / `Low`.
10. **Module**: System module name (e.g. `Cổng đối tác (Portal)`).
11. **Status Tester Unitel**: `New` / `Pending` / `Verified`.
12. **Note**: Numbered fix instructions matching the description: `1) ...; 2) ...; 3) ...`.
13. **cURL**: Associated API endpoint or curl reproduction if applicable.
14. **Created By**: `QA Tester`.
15. *(Optional)* **Step to Recheck**: Numbered manual re-verification steps (`Account → URL → Action → Expected PASS criteria`) so testers can recheck each bug directly from the sheet.
16. *(Optional)* **Recheck Result (P/F)**: Blank column for manual Pass/Fail tracking during re-testing.

---

### Phase 6: Interactive Live Browser Walkthrough & Verified Dev Bug Log Transfer
When the user wants to visually verify bugs step-by-step before logging them to an official Dev/Project Bug Sheet (e.g., `Log-Bug`):
1. **Live Walkthrough (`browser` subagent):** Reuse a single `browser` subagent session across follow-ups on the same target site. Walk through each bug visibly (login with the exact test role, navigate to the exact route, trigger the validation/RBAC/UI defect, and leave the browser open on the defect screen for the user to inspect).
2. **Live Fact-Checking (Zero False Positives):** Update or drop any finding that live browser verification shows was already fixed or behaves differently than an initial headless scan (e.g., dropdown options that load lazily on open, or buttons that are already disabled).
3. **Schema-Matched Transfer to Dev Sheet:** Read the target Dev Bug Log sheet's header and existing rows (`gsheets readonly read`) first, then map each confirmed bug into the exact target columns, tester name, and language (e.g., Vietnamese for Dev team) using `gsheets mutate batch`.
4. **Page-by-Page Manual Retest Workbook (Optional):** When requested, generate a structured `.xlsx` workbook grouped strictly by URL path (`PAGE: /login`, `PAGE: /workspace/aio/customer-care`, etc.) with granular positive/negative/i18n/RBAC test cases per page and a `0_Summary` tab using `COUNTIF` formulas for live `Pass (P)` / `Fail (F)` / `Pending` tracking.
