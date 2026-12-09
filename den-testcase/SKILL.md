---
name: den-testcase
description: >
  Generate comprehensive, project-wide QA test cases by reading Unitel/Viettel
  project specifications — TLNV_PYC.docx (Business Requirement Document / Tài liệu
  nghiệp vụ), TLGP_PYC.docx (Solution Design Document / Tài liệu giải pháp), and
  optional PYC PDFs. Produces a styled, multi-sheet Excel (.xlsx) workbook in the
  standard Unitel QA schema (grouped page-by-page by URL path with live COUNTIF
  Pass/Fail/PE formulas), covering UI/Validation, multi-language i18n (LA/EN/VI),
  RBAC across all roles, and API Gateway/Error handling — plus optional live UAT
  probing and direct Google Sheets export.
---

# Den-Testcase — Specification-to-Testcase Generator (TLNV + TLGP + PYC)

End-to-end workflow for reading `TLNV*.docx` (ເອກະສານອະທິບາຍທຸລະກິດ), `TLGP*.docx` (ເອກະສານວິທີແກ້ໄຂທາງເຕັກນິກ), and optional `PYC*.pdf` files in a project folder and generating a complete, executable QA Test Case suite following the **Unitel QA Standard (`KỊCH BẢN KIỂM THỬ`)**.

- **Default Output Language:** Lao (`LA` — `ພາສາລາວ`; always write Lao language code as **`LA`**, never `LO`) + exact English/Vietnamese technical terms, route paths, field IDs, and API endpoints so Lao QA testers can execute directly against the live UI (switch to pure Vietnamese `VI` or English `EN` if requested).
- **Companion Skills:** Pair with `/den-qa` (automated localization/UI screenshot auditing + Google Sheets bug logging) and `/den-bughunter` (deep API/RBAC/security verification).

---

## 🎯 Core Operating Principles

1. **Extract First, Never Guess:** Always extract the full text, Table of Contents, screen IDs (`SCR`, `SYS-SCR`, `MOB-SCR`), business rules (`BR-*`), role/permission matrices, data formats, and API endpoints from the actual `.docx` / `.pdf` files in the workspace before writing test cases.
2. **Page-by-Page Granularity (`PAGE: /path`):** Every screen/URL path must be grouped under a clear `PAGE: /path — Screen Name` section banner and have **multiple granular test cases** covering:
   - **UI & Layout** (elements present, Lao font rendering, no horizontal overflow, no dev/debug badges or internal SRS/BR codes)
   - **Positive Functional Flows** (every button, tab, modal, filter, search, pagination, Export Excel, CRUD action)
   - **Validation & Negative / Edge Cases** (empty required fields, leading/trailing whitespace `trim()`, special characters, invalid email/phone/IP/SIM serial, date `From > To`, duplicate entries)
   - **Multi-language & Format (i18n `LA` / `EN` / `VI`)** (placeholders, subtitles, pagination buttons, backend error messages, dates `DD/MM/YYYY`, currency `LAK` dot separator)
   - **RBAC & Data Scope Parity** (test every role in the `TLNV` matrix on both UI visibility AND direct URL / backend API `403` enforcement + tenant/partner data isolation)
   - **API Gateway & Error Handling** (from `TLGP`: `200`, `401`, `403`, `404`, `422`, timeout/`UNKNOWN` non-retry rules, CSRF, secret/token masking)
3. **Zero Empty Boilerplate:** Every test case must contain concrete, copy-pasteable **Steps**, **Test Data**, and verifiable **Expected Results** tied to the project's actual screens and rules.

---

## 🛠️ Step-by-Step Workflow

### Phase 1: Document Discovery & Extraction
Scan the workspace for `TLNV*.docx`, `TLGP*.docx`, `PYC*.pdf`, and any existing `Testcase*.xlsx` files. Extract full text from `.docx` files cleanly using Python standard library (`zipfile` + `xml.etree.ElementTree`, no extra dependencies required):

```python
import os, zipfile, xml.etree.ElementTree as ET

def extract_docx_text(path):
    with zipfile.ZipFile(path) as z:
        tree = ET.fromstring(z.read("word/document.xml"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines = []
    for p in tree.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        if texts:
            lines.append("".join(texts).strip())
    return "\n".join(lines)
```

From the extracted text, map out a structured blueprint before generating any test cases:
1. **Project Metadata:** Request Code (`PYC-xxx`), System (`BCCS3`, `Partner CMS`, etc.), Target Scope (e.g., 50k `4EVER_4G` subscribers), Supported Languages (`LA / EN / VI`), Date/Currency formats.
2. **Screen Inventory (from `TLNV`):** Every `SCR`, `SYS-SCR`, `MOB-SCR` screen, its URL path, fields (read-only vs editable), filters, buttons, and modals.
3. **Role & Permission Matrix (from `TLNV`):** Every role and its allowed/forbidden modules & write actions.
4. **API & Integration Inventory (from `TLGP`):** Gateway routes, auth/VSA mechanisms, validation rules, error/timeout rules (`UNKNOWN`), and sensitive fields requiring masking.

---

### Phase 2: Optional Live UAT Probing (When URL + Accounts Provided)
If the user supplies a UAT/Staging URL and test accounts:
1. Run a quick headless Playwright recon pass to capture:
   - Exact live URL routes & sidebar menu links per role
   - Real input IDs/placeholders, dropdown options, and button labels
   - Real backend `GET` API paths and HTTP status codes
2. Merge live routes & element names into the test case blueprint so every `PAGE: /path` and `Steps` entry matches the live application 1:1.

---

### Phase 3: Test Case Design (Standard Unitel QA Schema)
Organize the test cases into logical Module Sheets plus a live **`0_Tổng_Hợp` (Summary)** sheet:
- `0_Tổng_Hợp` — Project metadata, UAT URL, test accounts table, and automatic `COUNTIF` summary table (`Total TCs`, `Pass (P)`, `Fail (F)`, `Pending (PE)`, `Chưa thực hiện`, `% Pass`).
- `1_Auth_Common` — `/login`, `/forgot-password`, header/language switcher, profile/change password, security headers.
- `2_<Core_Module_1>` — e.g., Partner AIO / Core Business Screens (grouped by `PAGE: /path`).
- `3_<Core_Module_2>` — e.g., Mobile Connect / Multi-step Flows (grouped by `PAGE: /path`).
- `4_<Admin_CMS_Modules>` — Partners, Users, IAM, Integration, Reports, Logs, Config (grouped by `PAGE: /path`).
- `5_RBAC_API_Security` — Role-by-role UI + API `403` matrix, tenant/scope isolation, API error/timeout/CSRF/masking cases.

#### Standard 14-Column Unitel QA Schema (`KỊCH BẢN KIỂM THỬ`):
| Col | Header | Description |
| :-: | :--- | :--- |
| **A** | `Mã TC` | Unique ID by module (e.g. `LGN-01`, `AIO-01`, `MOB-01`, `RBAC-01`, `API-01`) |
| **B** | `Màn hình / Path (URL)` | Exact screen name & route path (e.g. `Login (/login)`) |
| **C** | `Nhóm kiểm thử` | `UI/Layout`, `Functional`, `Validation`, `i18n (LA/EN/VI)`, `RBAC`, `API/Security` |
| **D** | `Mục đích kiểm thử` | Clear 1-line objective in Lao (+ technical terms) |
| **E** | `Điều kiện / Role / Data test` | Required login account/role, precondition, and concrete test data |
| **F** | `Các bước thực hiện` | Numbered step-by-step instructions (`1. ... 2. ... 3. ...`) |
| **G** | `Kết quả mong muốn` | Exact verifiable PASS criteria (UI, language, format, HTTP status) |
| **H** | `Priority` | `Critical` / `High` / `Medium` / `Low` (color-coded) |
| **I** | `Lần 1` | Blank for execution round 1 (`P` / `F` / `PE`) |
| **J** | `Lần 2` | Blank for execution round 2 (`P` / `F` / `PE`) |
| **K** | `Lần 3` | Blank for execution round 3 (`P` / `F` / `PE`) |
| **L** | `Kết quả (P/F/PE)` | Final test result (counted by `0_Tổng_Hợp` `COUNTIF` formulas) |
| **M** | `Mã lỗi (Bug #)` | Reference to bug ID in bug tracker / Google Sheet |
| **N** | `Ghi chú (Note)` | Tester remarks / actual result |

---

### Phase 4: Styled Excel (`.xlsx`) Generation
Generate `<PYC_CODE>_Full_Testcase.xlsx` in the project workspace using `openpyxl`:
- **Font:** `Noto Sans Lao` (size 10 body, 11 bold headers) so Lao + Vietnamese + English render cleanly.
- **Formatting:** Dark navy header (`#1F4E78` white bold), light blue merged `PAGE: /path` section dividers (`#D9E1F2`), color-coded Priority cells (`Critical` `#FFC7CE`, `High` `#FFEB9C`, `Medium` `#E2EFDA`, `Low` `#EDEDED`), wrapped text, frozen header row (`A2`), and explicit column widths/row heights.
- **Live Formulas in `0_Tổng_Hợp`:**
  ```excel
  Total:   =COUNTA('<Sheet>'!A2:A500)-COUNTIF('<Sheet>'!A2:A500,"PAGE:*")
  Pass:    =COUNTIF('<Sheet>'!L2:L500,"P")
  Fail:    =COUNTIF('<Sheet>'!L2:L500,"F")
  Pending: =COUNTIF('<Sheet>'!L2:L500,"PE")
  Not Run: =B15-C15-D15-E15
  % Pass:  =IF(B15>0,C15/B15,0)
  ```

---

### Phase 5: Optional Google Sheets Export
If the user provides a Google Sheet URL/ID to publish the test cases:
1. Inspect existing tabs via `gsheets readonly info <SPREADSHEET_ID>`.
2. Write rows cleanly using `gsheets mutate batch <SPREADSHEET_ID> -f batch_tc.json` (`[{"op":"write","range":"'<TAB>'!A1:N<LAST>","data":[...]}]`) so Lao/Vietnamese UTF-8 characters, commas, and newlines transfer without escaping errors.

---

## ✅ Delivery Checklist
Before finishing, verify:
- [ ] Every major module and screen from `TLNV*.docx` & `TLGP*.docx` is covered.
- [ ] Every page has multiple test cases (positive, negative/validation, i18n, RBAC, API).
- [ ] `0_Tổng_Hợp` formulas calculate `Total`, `P`, `F`, `PE`, `Not Run`, and `% Pass` accurately.
- [ ] Provide a clickable `file:///` link to the generated `.xlsx` file and a concise summary table in Lao showing sheet names and TC counts.
