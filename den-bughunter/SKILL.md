---
name: den-bughunter
description: >-
  Den-Bughunter: Antigravity-native bug bounty, web/API security testing, and
  red-team orchestration skill remade from Claude-BugHunter. Use when hunting
  vulnerabilities, auditing targets in scope, running recon or attack-surface
  mapping, classifying endpoints into hunt-* playbooks, chaining bugs (A->B->C),
  validating PoCs through the 7-Question Triage Gate, redacting evidence, or
  drafting HackerOne/Bugcrowd/pentest reports.
---

# Den-Bughunter

Antigravity-native remake of `Claude-BugHunter`, unifying its 85 installed security skills, 16 command workflows, and `cbh` deterministic CLI into a single Antigravity orchestration workflow.

> **Core Principle — No Theoretical Bugs:**
> *"Can an attacker do this RIGHT NOW against a real user who has taken NO unusual actions — and does it cause real harm (stolen funds, leaked PII, account takeover, code execution)?"*
> If **NO** — stop, do not report, and move on.

---

## Installed Ecosystem Paths

- **Installed Skills (85+):** `C:\Users\DELL\.gemini\config\skills\`
- **Source Repo & CLI:** `C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\`
- **Deterministic CLI Runner (`cbh`):**
  ```powershell
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" <subcommand>
  ```
  Subcommands: `scope`, `recon`, `surface`, `diff`, `classify`, `triage`, `report`.

---

## Non-Negotiable Operating Rules

1. **Authorized Scope First:** Verify every domain, IP, repo, or app is explicitly in scope before sending traffic. Never test out-of-scope assets.
2. **Impact Over Vulnerability Class:** Prove real business impact (ATO, PII exfiltration, financial loss, RCE). Drop theoretical or precondition-heavy findings immediately.
3. **5-Minute / 1-Hour Discipline:** If an endpoint or target yields only 401/403/404 after 5 minutes of probing, move on. If stuck for 1 hour with no progress, switch context.
4. **A -> B -> C Cluster Hunting:** When you confirm Bug A, map all sibling endpoints in the same controller/API group, test them for A, and chain A + B into a higher-severity C (e.g., Open Redirect + OAuth -> ATO; SSRF + Metadata -> IAM creds; Info Disclosure + XSS -> Stored ATO).
5. **7-Question Triage Gate:** Never write a final report until the finding passes `triage-validation` (and `cbh.py triage <finding.md>`).
6. **Evidence Hygiene:** Always redact passwords, session cookies, API keys, and victim PII before saving artifacts or drafting reports (follow `evidence-hygiene`).

---

## End-to-End Hunting Pipeline (Antigravity Workflow)

Execute phases non-linearly as signals emerge:

### Phase 1: Scope & Engagement Setup
- Import or verify program scope:
  ```powershell
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" scope import h1:<program> -o scope.md
  ```
- Confirm exclusions, rate limits, and allowed testing headers.

### Phase 2: Recon & Attack Surface Mapping
- Run passive recon and live-host probing (add `--burp` if routing through Burp proxy):
  ```powershell
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" recon <target.com>
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" surface <recon-manifest>
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" diff <target.com>
  ```
- For deeper methodology, read `bb-methodology/SKILL.md` and `bb-local-toolkit/SKILL.md`.
- For live web app exploration and UI state inspection, delegate to the `browser` subagent.

### Phase 3: Endpoint Classification & Deep Hunting
- Classify interesting URLs/endpoints to map them directly to `hunt-*` playbooks:
  ```powershell
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" classify "<url>"
  ```
- Read only the matching `hunt-*` skill(s) from `C:\Users\DELL\.gemini\config\skills\<skill>\SKILL.md` on demand (see routing table below).
- Test one bug class deeply at a time; watch for anomalies (error leaks, timing differences, unexpected state transitions).

### Phase 4: Exploit Completion & Chaining
- Escalate confirmed signals using `exploit-completion/SKILL.md`.
- Check for sibling bugs and multi-step chains (`bug-bounty/SKILL.md` A->B->C matrix).

### Phase 5: Validation, Triage & Reporting
- Run the 7-Question Gate:
  ```powershell
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" triage <finding.md>
  ```
- Read `triage-validation/SKILL.md` and `evidence-hygiene/SKILL.md` to verify reproducibility, severity (CVSS/VRT), and PII redaction.
- Generate platform-ready report drafts (`hackerone` or `bugcrowd`):
  ```powershell
  python "C:\Users\DELL\.gemini\antigravity\scratch\Claude-BugHunter\scripts\cbh.py" report <finding.md> --platform bugcrowd --out draft.md
  ```
- Read `bugcrowd-reporting/SKILL.md` for VRT-aligned submission formatting. If documenting visual UI/localization defects alongside security findings, pair with `den-qa`.

---

## 🧪 Enterprise UAT & QA Functional Bug-Hunting Mode (Unitel / Web + DB + Google Sheets)

When hunting bugs on an authorized internal/UAT web application with test accounts, spec docs (`TLNV`/`TLGP`/`PYC`), optional DB access, and a Google Sheet tracker:

1. **Multi-Role RBAC & UI-vs-API Parity Matrix:**
   - Log in with **every** provided test role (e.g., Super Admin, Operator, Report Viewer, Partner Admin/Supervisor/Staff/Viewer) and pull the backend Role–Permission matrix.
   - Check for **3 high-impact RBAC defect classes:**
     - **Frontend-only RBAC (API Bypass):** Route redirects to `/forbidden` in UI, but direct `GET` API returns `200 OK` with sensitive JSON.
     - **UI Write-Control Leakage:** Read-only roles (`*_viewer`, `operator_admin`) still see enabled Edit/Create/SMS/VAS/Connect buttons or can open write modals.
     - **Dashboard Information Disclosure:** Low-privilege dashboards return full admin alerts (Security Logs, VSA expiry) or other members' activity feeds + clickable links to forbidden pages.
2. **DB-vs-Web Root-Cause Verification (Read-Only `SELECT`):**
   - When UAT DB credentials (e.g., MySQL via `pymysql`) are provided, run **read-only `SELECT`** queries to cross-check Web API responses vs DB truth:
     - Verify tenant/partner data scope filtering (e.g., partner seeing out-of-scope packages/subscribers).
     - Isolate exact root causes (e.g., `Accept-Language` header returning empty `[]` on mandatory dropdowns, blank `prodPackageCode`, `stock_total` vs `stock_sim` desync, invalid `imsi='1'` accepted with `200 OK`, duplicate `stock_number` rows).
3. **End-to-End Flow, Validation & Popup/Alert Audit:**
   - Walk multi-step business flows (Step 1 → Step 4) with real UAT test data (stopping before irreversible commits) to uncover hard blockers, missing spec features, HTTP 4xx/5xx API errors, missing Security Headers (`CSP`, `X-Frame-Options`, `X-Content-Type-Options`, server version disclosure), exposed `DEMO_*` / fake routes, and unlocalized popups/modals/error toasts.
4. **Live Browser Verification & Google Sheets Reporting:**
   - Demonstrate findings live step-by-step in the `browser` subagent so the user verifies every bug in real time (zero false positives: drop anything already fixed or working as designed).
   - Annotate proof screenshots with red bounding boxes, upload to `freeimage.host`, and write cleanly to Google Sheets via `gsheets readonly read` + `gsheets mutate batch <SHEET_ID> -f batch.json` (matching the target sheet's exact columns, language, and optional `Step to Recheck` column).
   - **Lao Language Code Standard:** Always write **`LA`** (never `LO`) when referring to the Lao language.

---

## Skill Routing Table (On-Demand Activation)

Load the relevant `SKILL.md` from `C:\Users\DELL\.gemini\config\skills\<name>\SKILL.md` only when needed:

| Focus Area | Skills to Load |
| :--- | :--- |
| **Master & Methodology** | `bug-bounty`, `bb-methodology`, `redteam-mindset`, `bb-local-toolkit` |
| **Auth & Account Takeover** | `hunt-ato`, `hunt-auth-bypass`, `hunt-oauth`, `hunt-jwt-crypto`, `hunt-forgot-password`, `hunt-session-fixation`, `hunt-mfa-bypass`, `hunt-saml`, `hunt-captcha-bypass`, `hunt-brute-force` |
| **Access Control & Logic** | `hunt-idor`, `hunt-business-logic`, `hunt-race-conditions`, `hunt-mass-assignment`, `hunt-exceptional-conditions` |
| **Injection & Server-Side** | `hunt-sqli`, `hunt-nosqli`, `hunt-ssti`, `hunt-ssrf`, `hunt-xxe`, `hunt-rce`, `hunt-deserialization`, `hunt-path-traversal`, `hunt-file-upload`, `hunt-pdf-injection` |
| **Client-Side & Web** | `hunt-xss`, `hunt-dom`, `hunt-csrf`, `hunt-cors`, `hunt-clickjacking`, `hunt-open-redirect`, `hunt-postmessage`, `hunt-prototype-pollution`, `hunt-html-injection` |
| **HTTP, Cache & Infra** | `hunt-http-smuggling`, `hunt-cache-poison`, `hunt-host-header`, `hunt-websockets`, `hunt-subdomain-takeover`, `hunt-api-misconfig` |
| **APIs & Modern Stacks** | `hunt-graphql`, `hunt-fintech-graphql`, `hunt-grpc`, `hunt-llm-ai`, `hunt-cicd`, `hunt-k8s`, `hunt-cloud-misconfig`, `hunt-aspnet` |
| **Enterprise & Mobile** | `cloud-iam-deep`, `enterprise-vpn-attack`, `apk-redteam-pipeline` |
| **Triage & Reporting** | `triage-validation`, `exploit-completion`, `evidence-hygiene`, `bugcrowd-reporting` |
