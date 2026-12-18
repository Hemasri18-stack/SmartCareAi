# MedQ complete workflow implementation status

## Audit performed before implementation

This report records the current verified audit and baseline. No implementation source, database, backup, model, dataset, or Git metadata was modified in this turn.

### Existing architecture

- Frontend: React/Vite single-page application. `FULL_CODE/application/src/App.jsx` owns route composition and imports the dashboard, registration, queue, and triage components. `src/pages/AuthScreen.jsx` is a client-side demonstration role chooser. `src/services/api.js` currently sets both `apiConfigured` and `apiUrlConfigured` to literal `false`, so no frontend service can reach the API.
- Backend: FastAPI in `FULL_CODE/backend/main.py`, SQLite via direct `sqlite3` connections, Pydantic request models, deterministic rules in `triage_engine.py`.
- Existing backend routes: health; `/auth/me` (protected, no corresponding login/session issuance routes); nurse-alert create/list/link/acknowledge; assessment-session start/read/answer; `/predict`; patient list/create/status; queue and nurse-review queue; safety policy, evaluation, analytics.
- Existing tests: application workflow, conversational sessions, nurse alerts, OIDC-era access control, patient normalization, triage engine, and red-flag detection.
- The triage engine and rules are reusable and must remain unchanged. Backend README explicitly says live triage does not load a trained/calibrated ML model.

### Current SQLite verification

The production SQLite file was queried read-only. It currently contains only `patients` and `nurse_alerts`, both with zero rows. This reflects the current file state only; it does not mean schema replacement is appropriate. `init_db()` creates additional tables on application startup, including sessions and auth-related tables, and adds nurse-alert migrations.

### Functionality map

| Area | Verified status |
|---|---|
| Rule-based triage, red flags, vital safety overrides, abstention | Implemented in existing engine and covered by passing unit tests |
| Patient record endpoint | Implemented, but each create call runs triage and stores one patient row; no separate visit entity |
| Queue | Implemented as a priority-ordered view over patient rows; no persistent visit-bound token or doctor assignment |
| Assessment sessions | Implemented with stored responses, idempotency, and a session capability token |
| Nurse alerts | Implemented with persistence and linking/audit behavior |
| Analytics and safety policy | Implemented |
| Internal authentication | Not operational: session lookup/middleware exists, but no registration/login/logout issuance endpoints; static CSRF marker/history is not a complete session-bound CSRF design |
| Patient/Nurse/Doctor frontend roles | Demonstration-only React state; no backend authorization identity from these choices |
| Patient document storage | Not implemented |
| Separate patient profile and visit history | Not implemented in the current schema |
| Persistent queue tokens and multiple-doctor assignment | Not implemented |
| Frontend/backend integration | Disabled by literal `false` values in `src/services/api.js`; restoring the API base URL alone is unsafe because a functioning login flow is absent |

## Baseline verification

Ran `python3 -m unittest discover -v` in `FULL_CODE/backend` before source edits: **95 tests discovered; suite failed with 55 errors**. The errors occur before test behavior because existing workflow/access tests patch `OIDC_CONFIGURATION_COMPLETE`, which no longer exists in `main.py`. A focused run of `test_triage_engine`, `test_triage_red_flags`, and `test_patient_normalization` passed: **40 tests passed**. The failure is recorded as a baseline regression/test mismatch, not caused by this turn.

## Blocking implementation requirements

The requested end-to-end workflow requires coordinated work across: safe versioned SQLite migrations for durable patient profiles, visits, tokens and documents; functional internal authentication and server-side role/ownership checks; transaction-safe visit/token operations; consultation and assignment routes; file validation and private storage; frontend API configuration/session integration; and replacing stale OIDC tests with internal-auth tests while preserving triage/alert regression coverage. Current backend auth is not safe to expose by merely enabling the frontend API. The current test suite also needs repair before it can serve as a reliable release gate.

No test database, schema migration, or production backup was created in this audit-only step. Before the first production migration, create and verify a SQLite backup, then test the migration against a copied database and a separate temporary database. Do not run integration tests against the production DB.

## Current completion classification

- Implemented and tested: existing deterministic triage engine, safety/red-flag rules, normalization; baseline focused 40-test run passed.
- Implemented but disconnected: backend patient, queue, assessment-session, alert, analytics endpoints and existing frontend screens.
- Partially implemented: authentication session schema/lookup; frontend role-specific screens and client-side state.
- Not implemented: real internal authentication issuance, separate visit model, queue-token entity, secure document service, persistent doctor assignments/consultations, integrated end-to-end role workflow.
- Blocked from safe frontend-only completion: real cross-role persistence and authorization without the backend foundations above.

## Next safe execution sequence

1. Repair/replace stale OIDC-era tests and establish a temporary-database integration harness.
2. Design and test additive versioned migrations on copied databases; preserve the existing patients/alerts tables.
3. Implement internal auth/session/CSRF and role/ownership checks before exposing API operations.
4. Add patient profile, visit, token, document metadata, assignment, and consultation persistence in small tested migrations/routes.
5. Connect frontend services and role views to those routes; remove demonstration-only writes from the operational flow.
6. Run regression, security, migration, integration, and production-build verification and update this report with actual results.
