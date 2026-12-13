# alalAI

Guided computer troubleshooting in English, Tagalog and Bisaya. The app gives safe,
one-step-at-a-time guidance for laptop, desktop and router/Wi-Fi problems. Dangerous
electrical work and hardware teardown are referred to a technician.

## Accounts

Guest access is disabled. Starting an interview, checking a screenshot, viewing reports
or history, and saving devices all require an account.

Accounts are restricted to the workspace email domain (default `@nemsu.edu.ph`).
Google Workspace sign-in is wired in and enforced when OAuth credentials are present.
Until then, a clearly labelled password fallback is available for workspace emails only.

### Enable Google Workspace sign-in

1. In Google Cloud, create an OAuth 2.0 client (Web application).
2. Add this authorized redirect URI: `<PUBLIC_BASE_URL>/auth/google/callback`
3. Copy `.env.example` to `.env` and set:
   - `GOOGLE_CLIENT_ID`
   - `GOOGLE_CLIENT_SECRET`
   - `WORKSPACE_DOMAINS=nemsu.edu.ph` (comma-separated if more domains are needed)
4. Restart the app. The Google button appears on the login page automatically.
5. Once sign-in works, set `LOCAL_LOGIN_ENABLED=0` to remove the temporary password form.

Verified Google profiles are matched to `WORKSPACE_DOMAINS`; personal Gmail accounts
are rejected. Sign-in state is checked on every OAuth callback.

## Administrator

Give an existing account admin access with:

```bash
python make_admin.py workspace-account@nemsu.edu.ph
```

The admin panel is at `/admin`. It covers users and roles, active sessions, knowledge
files, AI pause/resume/retry, and an audit trail. All control actions are CSRF-protected
and recorded.

## Local setup

```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env   # then fill in SECRET_KEY and DATABASE_URL
python app.py
```

## Checks

```bash
python -m pytest -q
python tests/run_golden_symptoms.py
```

The golden-symptom score measures the frozen keyword fallback set, not open-ended AI text.

## React frontend

Before starting Flask after a fresh checkout, run npm ci and npm run build from the project root. This creates the static React shell served by Flask.
