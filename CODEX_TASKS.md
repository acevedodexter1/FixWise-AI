# alalAI — Codex Tasks

**Goal:** Safely fix verified issues and improve reliability without breaking existing features. Keep changes small and backward-compatible.

## 1. Read first

Read `PROJECT_CONTEXT.md`, then inspect the relevant files and tests before editing. Treat the running source code as the source of truth; verify every item below because notes can become outdated.

## 2. Non-negotiable rules

- Preserve the current architecture: safety checks run before AI; AI may analyze/classify but **must never generate troubleshooting steps**; curated decision trees remain the source of guided steps.
- Guest access has been intentionally removed; preserve language selection, keyword fallback, screenshot flow, CSRF, login/ownership checks, saved history, and reports for signed-in workspace accounts.
- Do not rewrite decision trees, routes, models, or services unnecessarily. Do not remove or rename existing routes, fields, categories, or session keys without a compatibility plan.
- Make one focused change at a time. Add/update tests with each change. Avoid unrelated refactors and new dependencies unless necessary.
- Never delete data, reset databases, weaken security, expose secrets, or change production configuration just to make tests pass.
- Before editing any empty/placeholder file, check whether it is actually used. Do not fill placeholders blindly.

## 3. Fix these first (verify, then implement)

1. **Validate problem length on the server.** `templates/home.html` limits input to 1,000 characters, but `routes/troubleshoot.py` must enforce the same limit on POST. Return a clear validation message; do not call AI or save an invalid request.
2. **Reject invalid answer indexes.** In `routes/troubleshoot.py`, validate `choice` is an integer and `0 <= choice_index < len(node["options"])` before indexing. Add tests for `-1`, out-of-range, and non-numeric values.
3. **Correct logout tests.** Some tests call `client.get("/logout")`, but logout is POST-only. Update those test actions to `client.post("/logout")`; retain tests proving GET is rejected and CSRF protection remains active where applicable.
4. **Test configuration.** `tests/conftest.py` does not set a test `SECRET_KEY` before importing the app. Check whether the test environment supplies one; if not, set a strong test-only key before app import. Never add a weak fallback to production config.
5. **Review session state.** `routes/troubleshoot.py` stores problem text, analysis, and answer history in Flask's client-side signed session. Assess cookie size and privacy. If moving state server-side is justified, propose/implement it as a separate, tested change; preserve saved-session resume behavior. Do not silently change session structure.

## 4. Security and reliability improvements

- Add server-side rate limiting for AI/screenshot/lesson endpoints. Current counters in `routes/ai.py` use the browser session and can be reset; do not treat them as abuse or cost protection.
- Set production cookie options deliberately (`Secure` only behind HTTPS, `HttpOnly`, and an appropriate `SameSite`). Keep local HTTP development working.
- Add Flask-Migrate/Alembic only with a safe migration plan. `db.create_all()` does not migrate existing tables; do not remove it or alter the schema until migrations are tested against a copy of the current database.
- Keep upload validation, file-size limits, CSRF, ownership checks, safe error handling, and secret handling intact.

## 5. Improvements after fixes

- Improve unclear-problem handling with clarification questions; do not guess a category when confidence is low.
- Track failed/skipped troubleshooting steps and avoid recommending the same failed step again.
- Review evidence/source freshness and provide clear source attribution.
- Improve `/learn` only after checking its current route and templates; document accurately whether it is a placeholder or a working catalog.
- Consider admin knowledge-base editing only with validation, preview, audit trail, and approval before publishing decision-tree changes.

## 6. Required verification

After each focused change:

- Run the relevant pytest tests, then the full `pytest -q` suite.
- Validate all knowledge JSON files and decision-tree references.
- Test guest and signed-in flows, CSRF, ownership isolation, hazard referral, AI-unavailable fallback, screenshot validation, and troubleshooting completion.
- Run Python syntax checks.
- Report exact files changed, tests run/results, known failures, and any migration/manual steps. Never claim tests passed if they were not run.

**Stop rule:** Fix the verified issues first. Do not start optional feature work until the existing test suite is green (or all remaining failures are documented and understood).
