# alalAI — Project Context

## What this app is

**alalAI** is a Flask web app that helps students and beginners troubleshoot computer problems through a guided interview. It can use an optional OpenAI-compatible model to understand a problem, but the actual troubleshooting path comes from curated decision trees. The app aims to give safe, understandable steps and refer risky repairs to a professional.

The main user journey is: choose experience level and language → describe a problem or submit a screenshot → answer guided questions and try suggested steps → review the outcome, sources, and optional lesson/report.

## Stack and entry points

- Python 3, Flask, Jinja, React, Vite, JavaScript and CSS.
- React currently renders the shared navigation shell; Flask continues to render page bodies and owns forms, sessions, authentication, persistence and troubleshooting logic.
- Flask-SQLAlchemy/MySQL (PyMySQL), Flask-Login, Flask-WTF/CSRF.
- Optional OpenAI-compatible chat completions integration; provider URL/model are configured in environment settings. Without credentials, problem understanding falls back to keyword classification.
- `app.py` creates the Flask app, registers blueprints, imports the active models, and calls `db.create_all()`.
- `python app.py` runs locally at `127.0.0.1:5000` by default. See `README.md` and `.env.example` for setup/configuration.

## Implemented features

- Onboarding for experience level (non-technical, beginner, professional) and language selection; language helpers and translations live in `services/i18n_service.py`.
- Text-based problem intake, optional owned-device selection for signed-in users, category/symptom analysis, and safe fallback when AI is unavailable.
- Optional screenshot upload and vision analysis. Extracted problem text returns to the usual troubleshooting flow; file limits and error handling are configured in the app.
- Guided decision-tree interviews with progress, steps, outcomes, feedback, and safety referral paths.
- Curated error-message matching, evidence retrieval with source links, and step-specific tutorial/video-search links.
- Optional “Teach Me” lesson after troubleshooting, plus on-screen and PDF reports.
- Workspace-restricted accounts (Google sign-in when configured, temporary workspace-only password fallback), password reset/change, saved session history and resume, device management, and an admin control panel.
- Guest access is disabled: troubleshooting, screenshots, reports, history and devices require a signed-in workspace account. Every session is saved from the start.

## Main flow and important boundaries

1. `routes/home.py` handles onboarding and the home page. `/learn` currently renders a placeholder; do not describe it as a finished learning catalog.
2. `routes/troubleshoot.py:start()` validates the submitted problem and user settings. `services/safety_service.py` checks for hazards first; a referral bypasses the AI call.
3. For safe requests, `services/ai_service.py` analyzes the problem using retrieved evidence and falls back to `services/symptom_service.py` when needed. `services/knowledge_service.py` can override/fill category matches for known error messages. Screenshot category hints are only used when classification remains unknown.
4. `services/decision_tree_service.py` loads and validates JSON trees from `knowledge/decision_trees/`. These curated trees control the questions and steps; AI analysis does **not** generate or select repair steps.
5. User answers advance the tree. Outcomes can be resolved or referred/escalated. `services/troubleshooting_service.py` handles persistence; active interview state is also kept in the Flask session.
6. `services/retrieval_service.py` searches the local evidence corpus (SQLite FTS5 in memory) and eligible cited tree steps. `services/source_service.py` formats source links. `services/learning_service.py` generates the optional lesson.

Treat user input, screenshots, retrieved documents, and AI output as untrusted data. Preserve safety checks, ownership checks, validation, and the rule that AI must not provide the guided steps.

## Knowledge base

Fifteen category trees are present: `audio`, `battery`, `bluetooth`, `boot`, `camera`, `display`, `input`, `malware_popups`, `network`, `overheating`, `performance`, `software`, `storage`, `updates`, and `usb`. `unknown` is the fallback/referral category, not a category-specific flow. Shared nodes are in `_shared.json`. The `network` tree has a separate `networking` start node for the Router / Wi-Fi card, and router brands/models come from a device-scoped catalog rather than the computer catalog.

- `knowledge/decision_trees/*.json`: interview nodes, branches, steps, outcomes, and optional safety/source/tutorial metadata.
- `knowledge/categories/*.json`: category descriptions.
- `knowledge/error_cases/windows_common.json`: curated common error patterns and explanations.
- `knowledge/rag_documents.json`: curated, paraphrased evidence with publisher and source URL metadata.
- `knowledge/sources.json`: source registry used for citations.
- `knowledge/procedures/*.json` and `knowledge/tutorials.json`: supporting procedure and tutorial data.

Keep category names and tree structure in sync with `services/decision_tree_service.py`, classification, tests, and any admin views when adding or renaming a category.

## Code map

```text
app.py                       app factory, extensions, blueprint registration
routes/                      home, troubleshooting, auth, history, devices, reports, AI, admin
services/                    business logic: safety, AI, trees, retrieval, reports, learning, etc.
models/                      SQLAlchemy models registered by models/__init__.py
forms.py                     Flask-WTF forms and validation
knowledge/                   decision trees and curated reference data
templates/                   Jinja pages grouped by feature
static/css/, static/js/       styles and browser behavior
tests/                        pytest coverage for routes and services
```

For a feature change, start at its route, follow the service it calls, then inspect the matching template and tests. Prefer editing structured troubleshooting content in `knowledge/` instead of hard-coding it in a route or template.

## Persistence and configuration notes

- SQLAlchemy models are the effective schema. `database/schema.sql` is empty; `database/seed.sql` is separate. `app.py` calls `db.create_all()` for imported/registered models; there is no migration workflow documented here.
- Default database name is `fixwise_ai`; `DATABASE_URL` can override it. Configure `SECRET_KEY` and database settings in `.env` based on `.env.example`.
- AI, vision model, and provider settings are optional environment configuration. Actual AI behavior depends on a compatible endpoint, credentials, and model capability.
- No deployment platform/configuration is included. Use a production WSGI server for deployment, not Flask's development server.

## Current known gap

- `/learn` is a short guided introduction, not a complete standalone course/catalog. Tutorials currently support individual troubleshooting steps, and “Teach Me” is a follow-up to a troubleshooting session.
