# MedQ backend

FastAPI service for patient validation, deterministic triage assessment, persistent patient records, priority queues, analytics, and nurse alerts. The live service does not load a trained or calibrated ML model.

## Requirements and installation

Use Python 3.10 or newer. From the repository root:

```sh
cd FULL_CODE/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Install the extra test client dependency before running tests:

```sh
python -m pip install -r requirements-dev.txt
```

## Database

The database path is set with `SMARTCARE_DB`. If unset, the service uses `FULL_CODE/backend/smartcare.db`. On application startup, the service creates missing tables and applies additive nurse-alert association and assessment-idempotency migrations. Importing the Python module does not initialize or modify a database. Keep `SMARTCARE_DB` pointed at a separate file for tests or experiments; existing database files are not reset.

Example using a local database path:

```sh
SMARTCARE_DB="$PWD/smartcare.db" python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

## OIDC authentication

Protected API routes require a verified OIDC bearer token. `/health` and `/auth/oidc-config` are public; when OIDC settings are missing, protected routes return `503` rather than allowing unauthenticated access. The checked-in `.env.example` intentionally leaves issuer, audience, and JWKS URL blank.

After your identity provider and API registration are configured, copy `.env.example` to `.env`, replace the blank settings with the provider's exact values, and update the role map and patient-ID claim to match signed token claims:

```sh
cp .env.example .env
# Edit .env with your provider configuration.
set -a
. ./.env
set +a
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

`SMARTCARE_OIDC_ISSUER`, `SMARTCARE_OIDC_AUDIENCE`, `SMARTCARE_OIDC_JWKS_URL`, `SMARTCARE_OIDC_ROLE_CLAIM`, `SMARTCARE_OIDC_PATIENT_ID_CLAIM`, and `SMARTCARE_OIDC_ROLE_MAP_JSON` must all be configured. Issuer and JWKS URLs must use HTTPS except on localhost. The API accepts RS256 and ES256 signed access tokens and verifies their trusted JWKS signature, issuer, API audience, expiration, issued-at time, subject, and configured role claim. The role map must map provider role values to exactly one of `patient`, `nurse`, `doctor`, or `admin`. Patient access tokens must include the configured patient-ID claim. The frontend uses the OIDC ID token for its validated subject and display information, then obtains its canonical MedQ role and patient link from authenticated `GET /auth/me`; the ID token does not need to contain the API authorization claims. The frontend checks that the ID-token subject matches the backend-validated access-token subject.

`SMARTCARE_CORS_ORIGINS` is a comma-separated allow-list of exact frontend origins. The example allows only `http://127.0.0.1:5173` for local development; set the actual HTTPS origin(s) in deployed environments. If the variable is omitted, the backend remains restricted to that one local origin. Wildcards, insecure non-local HTTP origins, paths, and malformed origins are rejected at startup. CORS credentials are disabled; allowed methods and headers are explicitly limited for the current API.

The frontend uses Authorization Code with PKCE. Configure its API base URL, authority, public client ID, and provider-approved scopes separately in `application/.env.local`; the frontend callback URL is `http://127.0.0.1:5173/auth/callback` for the documented local Vite origin and must be registered with the provider. The API audience and requested scopes are provider-specific and must result in an access token accepted by the API. Backend claim names and role mappings must match the access-token claims. Browser tokens are stored in tab-scoped `sessionStorage`; this prototype has not been security-reviewed for production or real patient data.

Until an identity provider, claim names, role map, client, audience, and callback are configured and tested together, live sign-in and protected backend workflows are unavailable. The demo sign-in is not API authentication.

## Run and test

Start the backend from `FULL_CODE/backend`:

```sh
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

Health check: `http://127.0.0.1:8001/health`. Interactive API documentation: `http://127.0.0.1:8001/docs`.

Run the backend test suite from the same directory:

```sh
python -m unittest discover -s . -p 'test_*.py' -v
```

Tests that use the API client or database create isolated temporary SQLite files and do not use the default database.

Generate a chronological H1 training holdout report (this is not hidden-test or clinical validation):

```sh
python evaluate_rule_engine.py --holdout-fraction 0.2
```

For Phase 2, the final 20% was evaluated once for retrospective reporting after prior analysis had already informed development. Treat those metrics as contaminated evidence, not an independent holdout; do not use that tail for further tuning or claim it as a blind validation set.

## Implemented API

- `GET /health`
- `GET /auth/oidc-config`, `GET /auth/me`
- `POST /predict`
- `POST /assessment-sessions`, `GET /assessment-sessions/{session_id}`, `POST /assessment-sessions/{session_id}/answers`
- `GET /nurse-alerts`, `POST /nurse-alerts`
- `PATCH /nurse-alerts/{alert_id}/acknowledge`
- `PATCH /nurse-alerts/{alert_id}/link`
- `GET /patients`, `POST /patients`
- `PATCH /patients/{patient_id}/status`
- `GET /queue`, `GET /nurse-review-queue`
- `GET /safety-policy`, `GET /evaluation`, `GET /analytics`

Patient registration runs the current deterministic assessment and persists the input, assessment, red flags, and status. An unassessable result is persisted as `ABSTAIN` and creates a nurse-review alert. Repeated active alerts for a saved patient are reused. The queue orders active patients by triage priority, with nurse-review cases after level 1/2 emergencies. Completed and discharged patients are excluded from the queue.

`POST /predict` accepts the triage fields used by the frontend and requires a UUID `Idempotency-Key` header. Replace the former body `nurse_alert_id` retry field with this header; `nurse_alert_id` is now rejected because an alert ID is not a reliable assessment identity. A retry with the same key reuses the same alert; reusing the key with different clinical input returns `409`. The response identifies the assessment and marks its association as `linked` or `unlinked`; no patient or visit ID is fabricated. Emergency, urgent, abstention, and manual-verification results create persisted alerts on the backend, including when there is no linked patient. Active alerts for one saved patient continue to be deduplicated. Authorized staff can link an unlinked alert to an existing patient record with `PATCH /nurse-alerts/{alert_id}/link`; actor, role, time, and source are retained in the association history. A link is rejected if the patient does not exist, the alert already belongs to another patient, or a conflicting active alert exists. `confidence` and class probabilities are `null`; no calibration is claimed. The patient status endpoint accepts `Waiting`, `Clinical review`, `Nurse review`, `In consultation`, `Completed`, or `Discharged`.

The existing backend role policy remains centralized in authentication middleware: patients are limited to their own patient data and cannot access staff queues/alerts; nurses can access queues and alerts but not analytics/evaluation; doctors can access analytics but not evaluation; admins retain the existing broad access. Demo browser roles do not grant any backend access.

The scripted conversation uses a persistent assessment session. The backend counts the opening complaint prompt and each issued follow-up, and will not issue more than 10 questions. Repeated start requests with the same request ID reuse the same session; repeated answers are idempotent, while a conflicting answer is rejected. Answers, question text, assessment, red flags, missing information, and session status are saved in SQLite. A session-scoped, 256-bit capability token is required to read or answer that session; only its hash is stored. The browser keeps the token in tab-scoped `sessionStorage` to restore the conversation after refresh. This is not patient authentication or role-based access control.

An existing engine result at Level 1 or 2 interrupts routine questions and persists a session-linked emergency alert. Level 3 creates an urgent alert and allows the scripted questions to continue. A skipped response, or an unknown/uncertain response to a danger-sign question, is retained as missing information rather than treated as negative; an unresolved or capped session is routed for nurse review. The backend selects the next prompt from the existing complaint-specific sequence, excluding questions already issued or answered; client-supplied `next_question` values are ignored. Free-text answer meaning does not reorder or suppress danger-sign questions, and clinician-reviewed answer-conditioned branching remains incomplete.

The live complaint rules normalize Unicode and case, match whole phrases, and apply limited clause-level negation, temporality, and patient-subject checks. This is deterministic keyword logic, not general language understanding. Reversed systolic/diastolic readings are excluded and escalated to Level 2 for manual verification rather than silently reordered. Negative ages are not clamped to infancy; the response flags age verification, and the frontend creates a nurse-review alert.

## Limitations

- All included triage data and labels are synthetic. The primer is a simplified hackathon rubric, not a clinical guideline.
- Assessment is based on hand-written vital thresholds and bounded phrase/keyword rules. Language coverage is limited and has not been clinically validated; it is not a trained model, diagnosis, or clinically validated triage system.
- Automated conversation prompts are currently implemented only in English, Hindi, and Hinglish. Other listed languages are referred to a nurse/interpreter. Session capability tokens are scoped to one assessment and do not replace OIDC patient authentication; OIDC remains unconfigured here.
- A nurse alert is an in-app database record, not SMS, paging, or a guaranteed real-time notification.
- OIDC verification and role/ownership guards are implemented, but no provider is configured in this repository. Provider integration, role mapping, and patient-claim linkage have not been tested with a real identity provider. Do not use real patient information.
- Offline NLP/model experiments and their datasets are not part of live request handling.
