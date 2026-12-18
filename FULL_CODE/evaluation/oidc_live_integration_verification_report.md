# MedQ Live OIDC Integration and End-to-End Security Verification

**Audit date:** 2026-12-18  
**Result:** Provider-independent source and regression audit completed. Live OIDC integration and real browser verification are **blocked** because no provider configuration or browser automation environment is available. No authentication bypass was used.

## Provider configuration

No identity provider has been selected or configured in this workspace. The checked-in examples have blank issuer, API audience, authority, and client ID fields. No credentials were read, created, or included in this report.

| Required value | Current value / source |
|---|---|
| Provider | None selected. Keycloak is recommended for local integration. |
| Issuer URL | Obtain canonical `iss` and discovery issuer from the selected realm. Set as `SMARTCARE_OIDC_ISSUER` and `VITE_OIDC_AUTHORITY`. |
| Frontend client ID | Provider-issued public SPA client ID; set as `VITE_OIDC_CLIENT_ID`. Do not create a browser client secret. |
| API audience | API/resource identifier emitted in the access token `aud`; set as `SMARTCARE_OIDC_AUDIENCE`. It is not assumed to equal the SPA client ID. The current frontend has no explicit audience parameter; the provider must issue the correct token using configured client scopes/audience mapper. |
| JWKS URL | Provider discovery `jwks_uri`; set as `SMARTCARE_OIDC_JWKS_URL`. Must be HTTPS outside localhost development. |
| Redirect URI | `http://127.0.0.1:5173/auth/callback` for the documented local origin. Register the exact deployed frontend origin plus `/auth/callback` in other environments. |
| Logout redirect URI | `http://127.0.0.1:5173/login` locally; register exact deployed origin plus `/login`. |
| Algorithms | Backend permits `RS256` and `ES256` only. Configure the provider to sign access tokens with one of these. |
| Role claim | Access-token claim name in `SMARTCARE_OIDC_ROLE_CLAIM` (example placeholder: `roles`). `SMARTCARE_OIDC_ROLE_MAP_JSON` must map provider values to exactly one of `patient`, `nurse`, `doctor`, `admin`. |
| Patient identity claim | For patient-role access tokens only, the claim named by `SMARTCARE_OIDC_PATIENT_ID_CLAIM` (example placeholder: `medq_patient_id`) must identify an existing MedQ patient record. Staff do not need this claim. |
| CORS origin | Exact frontend origin in `SMARTCARE_CORS_ORIGINS`, e.g. local `http://127.0.0.1:5173`; deployed origins must use HTTPS. |

The backend reads role and patient-link claims from the validated **access token**. The frontend uses the ID-token `sub` and display claims, then calls authenticated `GET /auth/me` and checks that its subject equals the backend-validated access-token subject. Role and patient-link claims therefore do not need to be duplicated into the ID token.

The frontend requests `openid profile email` by default. Provider-specific API scopes may be needed to issue an access token for the configured audience; there is no generic audience request setting in the current frontend. The provider's discovery document must advertise a compatible issuer and JWKS. The backend uses PyJWT's JWKS client, which selects by token key ID; key rotation, cache refresh on unknown key ID, and provider JWKS outages have not been exercised against a live server. Plan to retain old signing keys during rollout and verify a newly rotated key is accepted before retiring an old key.

## Keycloak local setup plan

Docker is not assumed to be installed. First check that Docker Desktop or Docker Engine is available and running. Use a disposable local Keycloak realm for integration; do not expose it publicly or reuse production credentials.

1. Start a local Keycloak container using the official Keycloak image and its development `start-dev` mode, binding only to loopback. Pin a reviewed image version instead of using a floating tag. If Docker is unavailable, install/run Keycloak using its documented local distribution or use an organization-managed test realm.
2. Open the local admin console and create a realm dedicated to MedQ testing. Record its discovery issuer; do not copy admin credentials into the repository.
3. Create a **public** OpenID Connect client for the SPA. Enable Standard Flow, require PKCE with `S256`, and disable implicit flow and client authentication. Register the exact redirect URI and post-logout URI above, and the matching web origin.
4. Create a separate API audience/resource identifier and configure a client scope or audience mapper so the access token contains that value in `aud`. Keep the SPA client ID distinct unless the chosen configuration intentionally makes them equal.
5. Add a role claim mapper that emits one provider role value in the access token. Configure `SMARTCARE_OIDC_ROLE_CLAIM` and explicit provider-role-to-MedQ-role mappings. Add a patient-ID mapper only for test patient identities, pointing at a deliberately created synthetic MedQ record.
6. Use RS256 or ES256 signing. Confirm discovery's `issuer` exactly matches the configured backend issuer and obtain `jwks_uri` from discovery. Do not embed private signing keys or client secrets in source, frontend environment files, or reports.
7. Put backend settings in an ignored local environment mechanism and frontend settings in ignored `application/.env.local`; use a temporary SQLite file for test data. The backend README notes that it does not automatically load `.env`; export the backend settings before starting it. Restart backend and Vite after configuration changes.
8. Verify `/auth/oidc-config` reports enabled, then execute the live checks in the checklist below. Remove disposable test accounts and the temporary database after the run.

This is a setup plan, not evidence that Keycloak or Docker is installed or running.

## Audit findings

| Check | Finding and evidence | Status |
|---|---|---|
| Access-token signature | Backend obtains a signing key from JWKS and validates JWT signature. Synthetic tests cover valid RS256/ES256 and bad signature. | Implemented; provider/JWKS unverified |
| Issuer and audience | `jwt.decode` validates configured issuer and audience. Synthetic wrong/missing values are rejected. | Implemented; provider values absent |
| Expiration and algorithm | `exp`, `iat`, `sub`, `iss`, and `aud` are required; expiration is checked; algorithms are restricted to RS256/ES256. `nbf` is checked if present but not explicitly required. | Implemented; future-`iat`/rotation edge cases not fully covered |
| Frontend PKCE | `oidc-client-ts` uses authorization-code flow (`response_type: code`), relying on library PKCE behavior. Tokens/state use tab-scoped `sessionStorage`. | Source verified; provider round trip unverified |
| State and nonce | Callback is processed by `signinRedirectCallback`; validation is delegated to `oidc-client-ts` transaction handling. No app-authored state/nonce checks were found. | Library path identified; browser tampering/replay unverified |
| `/auth/me` profile | Protected route returns middleware's validated claims. Frontend compares API `sub` with ID-token `sub`, checks canonical role and requires patient ID for patient role. | Source verified; live mapping unverified |
| Role extraction | Configured access-token role claim is case-folded and mapped; exactly one canonical role must result. Missing/ambiguous role fails authentication. Patient role requires patient ID. | Implemented; map unconfigured |
| Authorization | Middleware returns 403 for blocked roles. Patients are blocked from staff routes and limited on patient routes; nurses are blocked from analytics/evaluation; doctors from evaluation; admin is broadly allowed. This is a denylist: other authenticated role/path combinations pass by default, so newly added endpoints require explicit review. | Existing policy verified; full endpoint matrix/live role checks blocked |
| Logout and session expiry | Frontend calls OIDC `signoutRedirect`; local session uses `sessionStorage`; automatic silent renewal is disabled; expired user is not attached to API requests. App session restoration treats an expired user as signed out. Provider logout and post-expiry browser UX were not exercised. | Source only |
| CORS allow-list | Exact-origin allow-list; wildcard and non-local insecure HTTP rejected; credentials disabled; methods and headers explicit. Default is only `http://127.0.0.1:5173`. | Configuration/source and regression tests verified; deployment origin unconfigured |
| Idempotency and concurrency | `/predict` requires UUID `Idempotency-Key`, fingerprints clinical input, and executes lookup/write under SQLite `BEGIN IMMEDIATE`; same key/input reuses assessment/alert, changed input returns 409. Existing tests verify duplicate behavior, but no concurrent-request stress test was run. | Sequential semantics verified; concurrency stress unverified |
| Unlinked alert lifecycle | Urgent/manual-review/abstention results persist alerts even without a patient; active alert endpoint returns them to staff, indicates unlinked status, and linking is restricted to an existing patient with conflict checks. | Source and tests verified synthetically |
| Alert audit history | Linking writes association event data including actor subject, role, timestamp, and source. This is association history; no general immutable event history for alert creation or acknowledgement was identified. | Linking audit verified in code; complete alert audit history is limited |

## Files inspected

- `FULL_CODE/backend/main.py`
- `FULL_CODE/backend/.env.example`, `README.md`
- `FULL_CODE/backend/test_oidc_auth.py`, `test_nurse_alerts.py`, and test suite
- `FULL_CODE/application/.env.example`, `package.json`, `README.md`
- `FULL_CODE/application/src/services/auth.js`, `services/api.js`, `pages/AuthScreen.jsx`, `App.jsx`
- `FULL_CODE/evaluation/oidc_configuration_readiness_report.md`

No application code, credentials, or production database were modified. This report is the sole file added. No actual `.env`/`.env.local` contents were opened.

## Verification executed

- `python3 -m unittest discover -s . -p 'test_*.py'` from `FULL_CODE/backend`: **81 tests passed**. These include synthetic token/JWKS tests, role policy tests, CORS middleware client tests, alert persistence/linking/idempotency cases. Authentication in these tests is mocked or uses synthetic keys; these results do not prove live OIDC.
- `npm run build` from `FULL_CODE/application`: **passed** with Vite production build.
- The initial `python` command could not run because `python` is not installed under that name; rerunning as `python3` succeeded.
- No real browser was launched and no browser automation tool was available. No live issuer, client ID, audience, or provider test account was configured. No production database was opened or modified.

## Browser and CORS evidence

The backend regression suite exercises actual FastAPI CORS middleware using test-client requests for an allowed origin, a rejected origin, allowed preflight headers, and actual requests. This is middleware-level evidence only. No frontend/backend pair was opened in a browser, so browser-generated preflights, browser enforcement of rejected-origin responses, bearer-token requests, callback handling, and displayed error states remain **unverified**. There is no browser verification evidence to report.

## Authentication results

| Scenario | Result |
|---|---|
| Real successful login / callback / token exchange | **Blocked:** no configured provider |
| Real failed login | **Blocked:** no configured provider |
| Real logout | **Blocked:** no provider session |
| Expired provider session in browser | **Blocked:** no live browser/provider session |
| Invalid access token / wrong audience | Synthetic backend tests cover bad signature, issuer, audience, and expiry; live token checks **blocked** |
| Missing role | Synthetic test covers missing role claim; live test **blocked** |

## Authorization matrix

This is the policy found in source, not a live authorization result. `Allow*` means permitted by the middleware role gate, subject to handler validation and patient ownership checks. `Denied` is the middleware role gate.

| Resource | Patient | Nurse | Doctor | Admin |
|---|---:|---:|---:|---:|
| `/health`, `/auth/oidc-config` | Public | Public | Public | Public |
| `/auth/me` | Allow* | Allow* | Allow* | Allow* |
| Patient list/read | Own record | Allow* | Allow* | Allow* |
| Patient create/status update | Denied | Allow* | Allow* | Allow* |
| Triage `/predict` and assessment sessions | Allow subject to ownership/session checks | Allow* | Allow* | Allow* |
| Nurse alerts, queue, nurse review, safety policy | Denied | Allow* | Allow* | Allow* |
| Analytics | Denied | Denied | Allow* | Allow* |
| Evaluation | Denied | Denied | Denied | Allow* |

Synthetic route tests were run as part of the 81-test suite. The requested real nurse, doctor, administrator and patient sign-ins and unauthorized endpoint checks are **blocked** until provider configuration is supplied.

## Alert lifecycle verification

Automated tests cover synthetic patient registration/triage alert persistence, visible unlinked alert listing, idempotent duplicate assessment handling, rejection of changed input under a reused key, and staff linking to an existing patient with association event details. The alert list is active-only; acknowledgement removes an alert from that list. No real staff login, browser workflow, live alert acknowledgement, or concurrent duplicate submission was performed. General creation/acknowledgement audit history is not equivalent to the implemented patient-association history and remains a limitation for the requested full audit-history check.

## Blocked tests and limitations

All Phase D live checks are blocked until valid issuer, frontend client ID, API audience, JWKS URL, role mapping, and (for patient tests) patient-ID claim configuration are supplied. This includes real login/failure/logout/expiry, invalid and wrong-audience live access tokens, each role's access, patient registration and triage, nurse alert creation/acknowledgement/linking, and duplicate assessment submission through the browser.

Phase E is partially verified at the backend middleware test-client level, but actual browser preflight and end-to-end API behavior remain blocked. Authorization is denylist-based, so future route additions need explicit policy review. No concurrency stress test, real key rotation exercise, complete alert event log, or production-origin CORS test was performed. Do not treat this report as production approval or evidence that live OIDC works.
