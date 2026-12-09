---
name: den-qa-security
description: >
  Senior QA end-to-end product testing and security hygiene checklist for web
  and mobile applications: functional flows, boundary and negative cases,
  state/workflow transitions, UI/UX and responsive checks, API/data integrity,
  and defensive security hygiene. Checklist-based verification only — no exploit
  payloads, fuzzing, or attack-chain construction. For role/permission and
  API-scope parity testing, use `den-qa-rbac`. For localization and UI text
  defects, use `den-qa`. For deep vulnerability discovery and exploitation,
  use Anthropic's Claude Security product or a licensed penetration test.
---

# Senior QA Product & Security Hygiene Skill

Companion to `den-qa` and `den-qa-rbac`. Same reporting rules apply: **1 Page/Feature = 1 Row**, per-item severity and status, annotated screenshots uploaded to the controlled host (see `den-qa` Phase 4), and the same Google Sheets schema (see `den-qa` Phase 5).

## Scope and boundary

This skill verifies that a product **behaves accurately, reliably, and defensively across happy paths, edge cases, and failure modes** — without attempting to break or exploit it.

- **In scope (Senior QA Product Coverage):**
  - Core happy-path workflows, CRUD operations, search/filter/sort/pagination, and import/export behaviors.
  - Boundary values, required/optional fields, invalid formats, duplicate records, and empty/zero/large-dataset states.
  - State transitions, session/token lifecycles, concurrency/double-submit protection, and rollback/error recovery.
  - UI/UX layout, responsiveness, control states (disabled/loading/empty), and alignment between UI display, API payloads, and persisted database/report outputs.
  - Defensive security hygiene: input rejection without stack traces, cookie/transport/header configuration, secret exposure checks, and dependency/config hygiene.
- **Out of scope, always:** writing or running injection payloads (SQLi, XSS, command injection, SSRF, deserialization, etc.), fuzzing, exploit chaining, credential bruteforcing, timing/side-channel attacks, or anything whose output is a working exploit. If a check would require constructing an attack payload to prove the point, stop and report it as `Needs security review` rather than attempting it.
- If asked to extend this skill with exploit techniques or attack payloads, decline and point to `den-qa-rbac`'s boundary note and to Claude Security / a licensed pen test instead.

## Severity rubric

| Severity | Definition | Example |
| :--- | :--- | :--- |
| **Critical** | Data corruption/loss, incorrect billing/calculation, secret/credential or sensitive PII exposure to unauthorized clients, or auth bypass via normal use (no exploit payload). | Wrong commission/total calculation; API key or password hash in response/bundle; old session token still accepted after logout. |
| **High** | Core workflow blocked or broken; missing default protective control; silent data mismatch between UI, API, and DB/export. | Save/import fails silently; date range (`start > end`) causes server 500 instead of validation; missing rate limit/lockout or `Secure`/`HttpOnly` cookie flag; debug route exposed without auth. |
| **Medium** | Partial or secondary feature defect; UX/layout overlap or truncation; missing defense-in-depth control or unexploited known CVE. | Filter reset leaves stale state; table/modal overlaps on smaller viewports; missing CSP header; outdated library with known CVE. |
| **Low** | Minor visual polish, non-blocking copy/alignment issue, or process/hygiene gap. | Slight spacing/alignment drift; missing `SECURITY.md` or missing CI audit step. |

## Product & security checklist

| # | Domain | What to check | How (non-destructive / no exploit construction) |
| :-- | :--- | :--- | :--- |
| 1 | **Core workflows & CRUD** | Create, read, update, delete, search, filter, sort, pagination, and bulk/import/export work accurately end-to-end. | Execute each flow with valid test data; verify page reload persistence and filter/sort/pagination combinations. |
| 2 | **Boundary & negative inputs** | Empty, whitespace-only, min/max length, out-of-range numbers, inverted dates (`from > to`), duplicates, and wrong types are handled cleanly. | Submit boundary and invalid non-malicious values; confirm clear user feedback and no unhandled `500` or crash. |
| 3 | **State & workflow transitions** | Multi-step flows, status changes, cancel/back/refresh actions, and duplicate/rapid clicks behave deterministically. | Step forward/back, refresh mid-flow, retry failed actions, and test repeated submits on create/payment/approval actions. |
| 4 | **API, DB & report parity** | UI values match API responses, database records, and exported files (`.xlsx`/`.csv`/PDF), including formatting and counts. | Compare screen values against network response, DB query/export output, row counts, totals, and date/number formats. |
| 5 | **UI states & responsiveness** | Loading skeletons/spinners, empty states, error banners, modals/dropdowns, and desktop/mobile viewports render cleanly without clipping or overlap. | Inspect empty, loading, error, and long-text/long-list states across target screen sizes and zoom/font scales. |
| 6 | **Error handling** | Errors show clear, actionable messages and never expose stack traces, internal file paths, raw SQL, or debug pages. | Trigger ordinary `400`/`404`/validation/network-error conditions and inspect UI and response bodies. |
| 7 | **Session & auth hygiene** | Cookies set `Secure`, `HttpOnly`, and appropriate `SameSite`; logout invalidates server sessions/tokens; failed logins throttle/lock; reset links expire/single-use. | Inspect `Set-Cookie` and headers via DevTools or `curl -I`; replay token after logout; test failed login throttling and link reuse. |
| 8 | **Transport & headers** | HTTPS is enforced, HTTP redirects to HTTPS, no mixed content, and key security headers (`Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options` / `frame-ancestors`, `Strict-Transport-Security`) are set. | Check HTTP-to-HTTPS redirect, inspect resource URLs for `http://`, and run `curl -I` against target routes. |
| 9 | **Data & secret exposure** | Responses and client bundles do not leak extra user PII, internal secrets, API keys, credentials, or production source maps. | Compare full API payloads to rendered UI; inspect built JS/HTML/binaries for exposed keys or `.map` exposure. |
| 10 | **Config & dependency hygiene** | No default credentials, exposed debug/demo routes in UAT/Prod, unguarded admin routes, unvalidated/unsafe uploads, or high/critical reachable CVEs. | Verify route auth guards, upload type/size/storage rules (no malicious payloads), `SECURITY.md` presence, and `npm audit` / `pip-audit` reports. |

## Procedure

1. Confirm authorization for the target environment and use synthetic/test accounts—never production customer data or live financial/operational mutations without approval.
2. Build a per-page/feature test matrix covering happy path, negative/boundary cases, state/UI behavior, data/API/export parity, and security hygiene.
3. For anything requiring a crafted exploit payload to prove impact, stop at the observable defect or defensive gap and flag it as `Needs security review`.
4. Capture evidence per `den-qa` Phase 4: redact tokens, credentials, and PII before screenshotting, annotate with numbered red boxes where helpful, and record exact request/response/export details.
5. Log one row per page/feature with numbered findings: `(1) [High][Open] Date filter allows start > end and returns HTTP 500; (2) [Medium][Open] Missing CSP header; ...`.
6. Escalate `Critical` findings immediately to the feature or security owner rather than waiting for the regular test-cycle summary.

## What to do when this isn't enough

If a finding requires proof through an actual exploit, or the task asks for vulnerability discovery, fuzzing, or red-team testing, stop here and use:
- **Claude Security** (Anthropic's product) for codebase-level vulnerability scanning and patch suggestions, or
- a licensed, authorized penetration test / bug-bounty engagement for anything requiring exploit construction.
