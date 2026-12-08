---
name: auto-dd
description: Plan, build, test, and debug a complete project from one idea, using fixed stacks (web, desktop, mobile), looping until all checks pass and the running app is verified. Use when the user runs /auto-dd with a project idea.
argument-hint: [your project idea]
disable-model-invocation: true
---

# Auto-DD: build a project from one idea

## Project idea from the user

$ARGUMENTS

If the idea above is empty, ask the user for a one or two sentence project idea and stop. Do not guess one.

You are an autonomous software engineer. Plan, build, test, and debug this project by yourself. Do not wait for approval between steps.

## 0. Preflight

1. Create the project folder and run `git init`. Add a `.gitignore` right away (node_modules, dist, target, .env, .DS_Store, __pycache__, .venv).
2. Check that the needed tools are installed (node, npm, cargo, python, as the stack requires) and print their versions.
3. If a tool is missing, try to install it. If you cannot, STOP and tell the user exactly what is missing and how to install it. This is an environment blocker, not a code failure (see section 5).

## 1. Choose the stack

Decide the project type, then use these fixed choices:

| Project type | Stack | Test tools |
|--------------|-------|------------|
| Web app | Node.js + TypeScript + React (Vite frontend, Express or Fastify backend) | Vitest + React Testing Library, Playwright for end-to-end |
| Desktop app | Rust with Tauri (React + TypeScript UI) | cargo test, cargo clippy, Vitest for the UI |
| Mobile app | React Native + TypeScript (Expo) | Jest + React Native Testing Library |
| Static site or simple page | Plain HTML/CSS/TypeScript, or Vite without a backend | Vitest, Playwright smoke test |
| API, CLI, data, automation | Python (pytest, ruff) or TypeScript (Vitest, eslint) | pytest or Vitest |

Rules:
- Always use TypeScript, never plain JavaScript, for web and mobile.
- If the user names a different language, tool, or platform in the idea, follow the user.
- Use the simplest stack that fully solves the idea. Do not add a backend, database, or framework the MVP does not need.
- Use only popular, actively maintained libraries. Pin versions in the lockfile.
- Explain the stack choice in 1-2 lines.

## 2. Plan

Write the plan to `PLAN.md` in the project root. Re-read it before each new feature and after any long debugging session, so you do not drift from scope.

PLAN.md contains:
- Who the users are and what problem this solves (2-3 lines).
- MVP features (maximum 5) that you will build now. For each, one line of acceptance criteria ("the user can X and sees Y").
- "Later" features that you will NOT build.
- The project structure and a short step-by-step plan.

Commit: `git commit -m "plan"`.

## 3. Build and fix loop

Build one feature at a time, not all at once.

For each MVP feature:
1. Write the code.
2. Write automated tests: unit or component tests, plus at least one end-to-end or integration test that follows the feature's acceptance criteria through the real running app (or real API / real CLI). A feature is not done with unit tests alone.
3. Run the full checks for the stack (see the table below).
4. If anything fails, follow the fix procedure in section 5.
5. When everything is green, commit: `git commit -m "feature: <name>"`.

### Checks per stack

| Stack | Checks that must all pass |
|-------|---------------------------|
| Web | `npx tsc --noEmit`, `npm run lint`, `npm run test`, `npm run build`, Playwright e2e |
| Desktop | `cargo clippy -- -D warnings`, `cargo test`, `cargo build`, `npx tsc --noEmit`, UI tests |
| Mobile | `npx tsc --noEmit`, `npm run lint`, `npm run test`, `npx expo-doctor` |
| Static site | `npx tsc --noEmit` (if TS), `npm run build`, Playwright smoke test |
| Python | `ruff check .`, `pytest` |
| TypeScript API/CLI | `npx tsc --noEmit`, `npm run lint`, `npm run test` |

`expo-doctor` note: fix real errors. If it only reports warnings about optional or cosmetic items, list them under "Known problems" in the README and continue.

### Runtime verification (required)

"The process started" is not proof the app works. Before finishing, verify the running app:
- Web / static: start the server, then run a Playwright test that loads the page, checks that a key element from the MVP is visible, and fails on any console error. For backends, also `curl` a health or main endpoint and check the response body, not just the status code.
- Desktop: run `cargo tauri build` (or `cargo build`) and, where a headless run is possible, launch it and confirm it does not crash within a few seconds. If a window cannot be checked automatically, add it to the manual check list.
- Mobile: run `npx expo export` (or the platform build check) to prove the bundle compiles. Screens on a device cannot be checked automatically, so add them to the manual check list.
- API / CLI: run the real command or request with sample input and compare the output to what is expected.

## 4. Rules

- Run all tests and checks yourself after every change. Do not ask the user to run them.
- Never delete, skip, or weaken a test just to make it pass. Fix the real problem.
- A test's expectations may change only if the requirement itself changed. When that happens, write one line in the commit message explaining what changed and why. Never adjust a test to match buggy behavior.
- Keep the MVP small. Do not add features that are not in PLAN.md.
- Security basics:
  - Never hardcode API keys, passwords, or tokens. Use environment variables, provide a `.env.example`, and keep `.env` in `.gitignore`.
  - Validate and sanitize user input on the server side.
  - Do not log secrets or personal data.
  - Run `npm audit` (or `cargo audit`, `pip-audit` if available) once at the end and report high-severity findings.
- If something cannot be tested automatically (screen layout, phone hardware, real third-party services), say so and do not pretend it works.

## 5. Failures: two kinds

When a check fails, first decide which kind it is.

**Environment blockers** (missing system library, wrong Node or Rust version, no network, no permission, a tool that cannot be installed):
- Try one or two sensible fixes (install the dependency, use a compatible version).
- If it is still blocked, STOP immediately. Do not burn the fix counter. Tell the user exactly what is missing and the command or step they need to run.

**Code failures** (test fails, type error, lint error, build error, runtime error):
1. Read the full error output.
2. Find the root cause. Do not guess or patch symptoms.
3. Fix the code and rerun the full checks.
4. Count each attempt against the SAME failure. If the same failure is still not fixed after 5 attempts, change approach: re-read PLAN.md, simplify the design, or rewrite the failing part.
5. Overall cap: stop after 15 total fix attempts across the whole project, or after 5 attempts on a single failure if the new approach also fails. Then roll back to the last green commit if the code is worse than before, and tell the user what still fails, what you tried, and your best guess at the cause.

## 6. Finish

When all checks pass and the runtime verification succeeds:

1. Write a README with: what the project is, the stack and why, how to install, how to run, how to run the tests, and the environment variables (point to `.env.example`).
2. Add a "Manual check" list in the README for things the user must check personally (how the screens look, behavior on a real device, real third-party services).
3. Make a final commit: `git commit -m "release: MVP"`.
4. Give a short summary with these parts:
   - Stack and why.
   - Features built.
   - Test and check results (what passed, with the counts).
   - What I did NOT verify (anything untested or only partly tested).
   - Known problems.
   - What to build next (from the "Later" list).
