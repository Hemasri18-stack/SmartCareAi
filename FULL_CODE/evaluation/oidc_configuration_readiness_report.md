# MedQ OIDC Configuration Readiness Audit

**Audit date:** 2026-12-18  
**Audited workspace:** `/Users/yazhinivasu/Downloads/SmartCareAi-main/FULL_CODE`  
**Requested Windows path:** `E:\smartcare\H1_OPD_Triage_Assistant` was not available in this macOS session; the workspace above was audited instead.  
**Scope:** Follow-up status after the OIDC hardening changes. The original audit was read-only; this report now records the implemented follow-up and still-unverified provider-dependent behavior.

## Executive conclusion

**Readiness: NOT READY for live identity-provider use.** The provider-neutral OIDC authorization-code/PKCE frontend and JWT bearer-token resource-server foundation remain unconfigured. Synthetic tests now cover the requested hardening, but no real provider has been tested. In particular:

- No provider, issuer, client, API audience, JWKS endpoint, role values, or patient-ID claim is configured in the checked-in examples. The user also confirmed the provider is not configured.
- No live sign-in, callback, token exchange, logout, or real-provider token validation has been verified.
- The backend reads role and patient-link claims only from the validated **access token**. The frontend uses the OIDC-validated **ID token** for the subject and display fields, then obtains its canonical role/patient context from authenticated `GET /auth/me`; the ID token need not contain the API authorization claims.
- CORS uses an explicit `SMARTCARE_CORS_ORIGINS` allow-list, with a restrictive loopback development default, explicit methods/headers, and credentials disabled. Production origins still need to be configured and exercised.
- `/predict` requires an assessment UUID idempotency key, creates emergency/urgent/review alerts server-side, marks unlinked results, and supports audited staff linking to an existing patient record.
- Several authorization and readiness gaps remain; see [Gaps and recommendations](#gaps-and-recommendations).

This report does not claim that live authentication works.

## Status by area

| Area | Status | Evidence / qualification |
|---|---|---|
| Backend JWT verification | **Implemented, provider-unverified** | `main.py` uses a JWKS client, restricts algorithms to RS256/ES256, and checks signature, issuer, audience, `exp`, `iat`, and `sub`. No real provider or JWKS service was exercised. |
| Backend fail-closed gate | **Implemented** | Incomplete backend configuration returns `503` for protected paths; missing/invalid credentials return `401`; role restrictions return `403`. |
| Frontend OIDC client | **Implemented, provider-unverified** | `oidc-client-ts`, authorization-code flow, callback processing, ID-token subject validation against `/auth/me`, and tab-scoped storage are present. |
| Provider values | **Unconfigured** | Example issuer, audience, JWKS URL, frontend authority, and client ID are blank. Role names in examples are placeholders. |
| Frontend/backend claim agreement | **Implemented, provider-unverified** | The backend access token is the authorization source; `/auth/me` returns validated claims and the frontend requires a subject match with the ID token. Provider claim names remain unconfigured. |
| Role-based API access | **Implemented as a denylist** | Backend middleware enforces the existing patient/nurse/doctor/admin matrix. New routes remain allowed to all authenticated roles unless explicitly blocked. |
| Patient-record linking | **Partially implemented** | Patient access tokens require a patient-ID claim. `/predict` keeps unmatched assessments unlinked; staff can link an alert only to an existing patient, with an audit record. |
| CORS | **Implemented, deployment origins unconfigured** | Exact origins, methods, and headers are restricted; wildcard configuration is rejected. The default allows only the documented local frontend origin. |
| Demo authentication | **UI-only and separated from API auth** | Demo profiles do not supply a bearer token. Demo mode is disabled when frontend OIDC configuration is complete. |
| Live OIDC tests | **Not implemented / unverified** | Current tests use synthetic signing keys and mocked authentication; no configured-provider browser flow has been tested. |

## Files inspected

- [Backend OIDC configuration, middleware, routes, and CORS](../backend/main.py)
- [Backend environment example](../backend/.env.example)
- [Backend dependencies](../backend/requirements.txt)
- [Backend OIDC tests](../backend/test_oidc_auth.py)
- [Frontend OIDC client](../application/src/services/auth.js)
- [Frontend API client and readiness gating](../application/src/services/api.js)
- [Frontend auth screen and callback handling](../application/src/pages/AuthScreen.jsx)
- [Frontend app/session/role routing](../application/src/App.jsx)
- [Frontend environment example](../application/.env.example)
- [Frontend dependencies and scripts](../application/package.json)
- [Backend setup and OIDC notes](../backend/README.md)
- [Frontend setup and OIDC notes](../application/README.md)
- [Architecture and limitations](../ARCHITECTURE.md)
- Repository `.gitignore` OIDC/environment-file rules

Actual `.env`, `.env.local`, and process-environment values were **not opened or reported**. No secrets or credentials are included here.

## Configuration variables and locations

The backend reads environment variables at Python module import/startup. The frontend reads Vite variables at build/dev-server startup. Restart the backend or Vite after changing its respective configuration.

### Backend

Example file: [backend/.env.example](../backend/.env.example). The backend does not load `.env` itself; the README instructs users to export its values in the shell before starting Uvicorn.

| Variable | Required for backend OIDC enablement? | Purpose / observed behavior |
|---|---:|---|
| `SMARTCARE_OIDC_ISSUER` | Yes | Expected JWT `iss`. Source strips trailing `/` before comparison; see the issuer caveat below. |
| `SMARTCARE_OIDC_AUDIENCE` | Yes | Expected API audience in the access token `aud`. This is the API/resource audience, not necessarily the SPA client ID. |
| `SMARTCARE_OIDC_JWKS_URL` | Yes | Public signing-key endpoint used by `PyJWKClient`. HTTPS is required except for localhost. |
| `SMARTCARE_OIDC_ROLE_CLAIM` | Yes | Claim name whose value(s) are mapped to MedQ roles. |
| `SMARTCARE_OIDC_PATIENT_ID_CLAIM` | Yes | Claim name carrying the MedQ patient record ID for patient accounts. |
| `SMARTCARE_OIDC_ROLE_MAP_JSON` | Yes | Non-empty JSON object mapping provider role values to exactly one MedQ role: `patient`, `nurse`, `doctor`, or `admin`. |
| `SMARTCARE_CORS_ORIGINS` | No; defaults to loopback development origin | Comma-separated exact frontend origins. Production must set the intended HTTPS origin(s); wildcard, path, and non-local HTTP values are rejected. |
| `SMARTCARE_OIDC_CLIENT_ID` | **No** | Read and returned by public `/auth/oidc-config`, but not included in the backend “configuration complete” condition and not checked against access-token `azp`/client identity. It is not a backend client-binding control. |
| `SMARTCARE_DB` | No; unrelated to OIDC | SQLite path. The example uses `./smartcare.db`; source otherwise defaults to `backend/smartcare.db`. Use a separate synthetic/test database for verification. |

Backend OIDC is considered configured only when issuer, audience, JWKS URL, role claim, patient-ID claim, and a valid non-empty role map are present. The example intentionally leaves issuer, audience, and JWKS URL blank. Invalid role-map JSON or invalid configured URLs raise an error during module import rather than silently enabling access.

### Frontend

Example file: [application/.env.example](../application/.env.example). Vite reads `.env.local`; `.env`/`.env.*` are ignored by Git except the checked-in `.env.example`.

| Variable | Required for frontend OIDC initialization? | Purpose / observed behavior |
|---|---:|---|
| `VITE_API_BASE_URL` | Required for API calls | Example: `http://127.0.0.1:8001`. `apiConfigured` is true only when this and frontend OIDC configuration are present. |
| `VITE_OIDC_AUTHORITY` | Yes | Provider authority used by `oidc-client-ts` discovery. Must correspond to the same issuer configured on the backend. |
| `VITE_OIDC_CLIENT_ID` | Yes | Public SPA client ID. No client secret belongs in this browser app. |
| `VITE_OIDC_SCOPE` | No; defaults to `openid profile email` | Provider-approved scopes. The provider may require an additional API scope to issue a token with the configured API audience. |

The frontend does **not** define a `VITE_OIDC_AUDIENCE` or provider-specific authorization parameter. The provider must issue an access token whose audience matches `SMARTCARE_OIDC_AUDIENCE` through its registered API/scopes/grants, or a future provider-specific change may be required.

The frontend `oidcConfigured` flag requires the API base URL, authority, and client ID. Role mapping and patient-ID claim configuration remain exclusively in the backend.

## Expected provider values and callback URLs

No concrete issuer, audience, client ID, JWKS URL, claim path, role values, or scopes can be named from the repository. Do not substitute example or guessed values.

- **Issuer/authority:** The provider's canonical issuer/discovery authority. The ID/access token `iss` and backend issuer must match. The backend removes trailing slashes from the configured issuer; if the provider emits an `iss` that ends in `/`, this normalization can make validation fail.
- **API audience:** The resource/API identifier that the provider puts in the access token `aud`. It is not automatically the SPA client ID.
- **Frontend client ID:** The provider-issued public client identifier set in `VITE_OIDC_CLIENT_ID`.
- **JWKS URL:** The provider's signing-key endpoint set in `SMARTCARE_OIDC_JWKS_URL`.
- **Callback URI:** Constructed as `window.location.origin + "/auth/callback"`. With the documented local Vite origin, this is `http://127.0.0.1:5173/auth/callback`.
- **Post-logout URI:** Constructed as `window.location.origin + "/login"`. With that same local origin, this is `http://127.0.0.1:5173/login`.
- **Origin sensitivity:** `http://localhost:5173` and `http://127.0.0.1:5173` are distinct origins and produce distinct callback/logout URIs. Register the URI matching the actual browser origin. A deployed app must register its exact HTTPS callback and logout URIs.
- **Scopes:** The default is `openid profile email`; configure a provider-approved API scope if needed. The provider must return an API access token for the expected API audience.

The backend maps role and patient-link claims from the validated **API access token** only. The frontend receives the resulting canonical MedQ context from `GET /auth/me`; it does not parse role or patient-link claims from the ID token. The frontend also checks that the backend-validated access-token subject matches the ID-token subject. Configure the provider to issue the API role and patient-link claims in the access token; the ID token does not need to duplicate them.

## Authentication and session behavior

### Frontend

- `oidc-client-ts` is configured for `response_type: "code"` with the library's code-flow PKCE behavior.
- `AuthScreen` detects `/auth/callback`, calls `signinRedirectCallback`, then requests `/auth/me` with the access token; a subject mismatch or invalid MedQ role is surfaced as an error.
- The backend, not the browser, maps the access-token role claim to exactly one of `patient`, `nurse`, `doctor`, or `admin`. Patient access tokens also require the configured patient-ID claim.
- The app stores OIDC user/state in tab-scoped `sessionStorage`; `automaticSilentRenew` is disabled. Browser storage is accessible to same-origin JavaScript and is not equivalent to an HttpOnly BFF cookie.
- API requests receive `Authorization: Bearer <access_token>` only when OIDC is configured and a non-expired OIDC user with an access token is present.
- Demo sign-in is a UI-only session stored in `sessionStorage`; role switching is disabled when OIDC is configured. It does not create an API bearer token.

### Backend

- All paths except `GET /health` and `GET /auth/oidc-config` pass through OIDC middleware. This includes `/auth/me` and generated documentation/OpenAPI paths if exposed by FastAPI.
- With incomplete configuration, protected requests receive `503`.
- With complete configuration, missing/malformed bearer credentials receive `401`; invalid/unverifiable tokens or invalid role mappings receive `401`; restricted roles receive `403`.
- JWKS connection failure is reported as `503`.
- Accepted algorithms are restricted to `RS256` and `ES256`. Required JWT claims are `exp`, `iat`, `sub`, `iss`, and `aud`; `nbf` is validated when present but is not explicitly required.
- `/auth/oidc-config` is public and reports `enabled`, issuer, optional client ID, and audience. These values are not credentials.

## Protected endpoints and role policy

The middleware first requires a valid bearer token for every protected endpoint, then applies `role_is_blocked`. “Allowed” below means not blocked by that role gate; handlers may impose additional validation or ownership checks.

| Endpoint(s) | Public? | Patient | Nurse | Doctor | Admin |
|---|---:|---|---|---|---|
| `GET /health` | Yes | Allowed | Allowed | Allowed | Allowed |
| `GET /auth/oidc-config` | Yes | Allowed | Allowed | Allowed | Allowed |
| `GET /auth/me` | No | Allowed | Allowed | Allowed | Allowed |
| `GET /patients` | No | Own claim-linked record only | Allowed | Allowed | Allowed |
| `POST /patients` | No | Denied | Allowed | Allowed | Allowed |
| `PATCH /patients/{id}/status` | No | Denied | Allowed | Allowed | Allowed |
| `POST /assessment-sessions`, `GET /assessment-sessions/{id}`, `POST /assessment-sessions/{id}/answers` | No | Own patient link plus session capability token | Allowed with session capability token | Allowed with session capability token | Allowed with session capability token |
| `POST /predict` | No | Allowed, subject to the caveat below | Allowed | Allowed | Allowed |
| `/nurse-alerts` (list/create/acknowledge/link) | No | Denied | Allowed | Allowed | Allowed |
| `GET /queue`, `GET /nurse-review-queue` | No | Denied | Allowed | Allowed | Allowed |
| `GET /analytics` | No | Denied | Denied | Allowed | Allowed |
| `GET /evaluation` | No | Denied | Denied | Denied | Allowed |
| `GET /safety-policy` | No | Denied | Allowed | Allowed | Allowed |

The policy is a **denylist**: authenticated roles are otherwise allowed by default. New endpoints need an explicit role-policy review before release.

### Patient-link and anonymous assessment policy

Patient tokens must contain a non-empty patient-ID claim, but token authentication does not check that the ID exists in SQLite. `GET /patients` returns only a matching row (or an empty list). Session creation checks the patient record. `POST /predict` accepts an assessment without a visit ID and never fabricates one; if no existing patient record can be verified, the response and any alert are marked `unlinked`/anonymous. Level 1/2, red-flag, Level 3, ABSTAIN, and manual-verification outcomes create an in-app alert on the backend, including for anonymous assessments. A UUID `Idempotency-Key` prevents duplicate alerts for the same assessment and rejects reuse for different clinical input. Staff may link an unlinked alert only to an existing patient record. The link event records actor subject, role, time, and source. An alert already linked to another patient, or a conflicting active alert for the target patient, is not silently reassigned.

## Demo authentication paths

The remaining demo path is deliberately not backend authentication:

1. When frontend OIDC configuration is incomplete, the login page exposes demo role selection and a clearly labelled demo continuation.
2. Demo role/session data is held in browser `sessionStorage`; it is not a password check.
3. API functions are disabled unless an API URL and frontend OIDC settings are present. When enabled, the API interceptor attaches only an OIDC access token, not the demo profile.
4. The backend independently requires its own OIDC settings and a valid bearer token. It does not trust the frontend role field or demo session.

Thus the inspected demo path does not itself grant protected backend access. This conclusion is based on the current source; a complete browser-to-provider-to-API flow remains unverified.

## CORS readiness

Backend CORS uses `SMARTCARE_CORS_ORIGINS` as a comma-separated exact-origin allow-list. The default is only `http://127.0.0.1:5173`; set the actual HTTPS origin(s) in production. Wildcards, insecure non-local HTTP, paths, and malformed origins fail configuration rather than enabling unrestricted access. Methods are limited to `GET`, `POST`, `PATCH`, and `OPTIONS`; headers are limited to `Authorization`, `Content-Type`, `X-Assessment-Token`, and `Idempotency-Key`. Credentials remain disabled because the frontend uses bearer headers. Genuine browser preflights continue to bypass OIDC authentication and are then evaluated by CORS middleware. Automated tests cover the configured local origin, a rejected origin, and an unauthenticated preflight; deployed origins remain unverified.

## Gaps and recommendations

1. **No provider configuration:** Issuer, API audience, JWKS URL, SPA client, actual role names, patient-ID claim, and provider scopes remain unset. Live sign-in cannot be asserted.
2. **Client binding is not enforced:** `SMARTCARE_OIDC_CLIENT_ID` is optional and is not used by backend JWT validation. Backend relies on issuer and API audience; it does not check `azp` or another authorized-client claim. Confirm the provider's API grants ensure only intended clients can obtain tokens for this API, or decide whether client binding is required.
4. **Issuer trailing-slash normalization:** The backend strips trailing `/` from configured issuer before exact JWT issuer validation. Ensure the provider's `iss` matches that normalized value; otherwise adjust configuration/code in a later implementation task.
5. **Patient claim existence:** The patient claim is not verified against the database at token-validation time. Data handlers verify patient records where needed; unresolved `/predict` associations remain unlinked and escalate through the alert workflow.
6. **Denylist authorization:** New API routes default to every authenticated role unless added to `role_is_blocked`. Ensure every new route receives a documented role-policy review and regression tests.
7. **Production CORS values:** The allow-list implementation is in place, but the exact deployed frontend origins must be configured and verified. Do not retain the loopback default in production.
8. **API audience acquisition:** There is no frontend audience variable or provider-specific extra authorization parameter. Provider setup must issue the correct access-token audience via its registered scopes/grants; some providers may require a future client change.
9. **No frontend auth test suite:** `application/package.json` has build/dev/preview scripts but no automated OIDC unit/integration test script.
10. **No live integration evidence:** Existing tests use synthetic RSA signing keys and fake JWKS/authentication helpers. They do not prove discovery, provider login, PKCE callback, provider logout, or real access-token claim shape.
11. **No token refresh:** Silent renewal is disabled. Expired users need to reauthenticate; verify the provider/application UX and API behavior around expiry.

## Provider-independent setup instructions

These are configuration steps only; placeholders must be replaced with values from the chosen provider. Do not put a client secret or private key in frontend variables.

1. Choose and configure an OIDC provider and register:
   - a public SPA client using authorization code with PKCE;
   - the MedQ API/resource audience and required scopes/grants;
   - the exact callback URI and post-logout URI for each environment;
   - a role claim and, for patient accounts, a patient-ID claim in the API access token. The frontend does not require these authorization claims in the ID token.
2. From `FULL_CODE/backend`, copy `.env.example` to `.env`. Fill the backend issuer, API audience, JWKS URL, role claim, patient-ID claim, and role map from provider documentation. The sample role labels are placeholders. Export the values before starting Uvicorn; the app does not load `.env` automatically.
3. From `FULL_CODE/application`, copy `.env.example` to `.env.local`. Set the backend base URL, authority, public client ID, and provider-approved scopes. Use the actual browser origin when registering `/auth/callback` and `/login`.
4. Ensure the backend issuer matches the discovery issuer and token `iss`; ensure the configured audience matches the API access token `aud`; ensure the frontend client ID is the SPA's public ID.
5. Set `SMARTCARE_CORS_ORIGINS` to the exact deployed frontend HTTPS origin(s). The loopback default is for local development only.
6. Use a separate temporary SQLite database and synthetic test identities/records for verification. Do not use real patient data during readiness testing.
7. Restart the backend and Vite after environment changes. Confirm `/auth/oidc-config` reports `enabled: true` before attempting protected workflows.

## Manual verification checklist

- [ ] Confirm the chosen provider's discovery document, exact issuer, signing algorithms, JWKS URL, and API audience.
- [ ] Register the SPA as a public client with authorization code + PKCE; do not provision a browser client secret.
- [ ] Register the exact redirect URI `<frontend-origin>/auth/callback` and logout URI `<frontend-origin>/login`; verify both `localhost` and `127.0.0.1` cases only if both are intentionally used.
- [ ] Configure provider-approved scopes/grants so the access token has the MedQ API audience, a role claim, and the patient-ID claim for patient identities. The ID token does not need to duplicate authorization claims.
- [ ] Replace placeholder provider role values with the provider's actual nurse, doctor, admin, and patient values. Verify that every principal maps to exactly one canonical MedQ role.
- [ ] Create a synthetic existing patient record and issue a patient identity whose patient-ID claim exactly matches that record ID.
- [ ] With OIDC settings blank: verify `/health` is `200`, `/auth/oidc-config` says disabled, protected API routes return `503`, and demo sign-in cannot access protected data.
- [ ] With settings configured: verify `GET /auth/oidc-config` reports enabled; complete a real provider login; verify callback state/nonce validation and no token in the URL after callback processing.
- [ ] Verify `GET /auth/me` returns the expected mapped identity with a valid bearer token and rejects absent, expired, wrong-issuer, wrong-audience, wrong-signature, unsupported-algorithm, and unrecognized-role tokens.
- [ ] Verify patient `/patients` access returns only the linked row; a different patient cannot read another record/session; patient staff-only routes return `403`.
- [ ] Verify nurse can use queue/alerts but cannot access analytics/evaluation; doctor can access analytics but not evaluation; admin can access admin routes.
- [ ] Verify missing/unknown/ambiguous access-token role claims and missing patient ID fail closed.
- [ ] Verify patient `/predict` behavior with omitted, matching, mismatched, and nonexistent `visit_id`; confirm unlinked assessments create visible alerts and never attach to an unrelated record.
- [ ] Verify a stable `Idempotency-Key` returns the same alert on retry, rejects different clinical input, and supports a later audited link to a real patient record.
- [ ] Verify logout redirects to the registered URI and ends the local OIDC session; verify behavior after token expiration.
- [ ] From each configured frontend origin, verify preflight for `Authorization` and `Idempotency-Key` succeeds and actual requests work; from an unapproved origin, verify CORS blocks browser access.
- [ ] Confirm backend records are not copied into demo browser storage and that API responses are never populated from demo fallback data after authorization failures.

## Tests required before declaring OIDC integration complete

### Present in `backend/test_oidc_auth.py`

Current synthetic tests cover:

- valid RS256 token-to-role mapping with a fake JWKS client;
- permitted ES256 validation and HS256 rejection; invalid audience, issuer, signature, and expired token rejection;
- missing access-token role claim rejection;
- required patient-ID claim and ambiguous mapped-role rejection;
- fail-closed behavior when OIDC is unconfigured;
- missing bearer rejection;
- patient record/session ownership and staff-route denial;
- nurse/doctor/admin/patient route policy and patient denial for alert linking;
- allowed and disallowed CORS origins, explicit preflight headers, and actual allowed-origin responses;
- anonymous emergency/abstention alerts, idempotency, no fabricated patient association, and audited later linking.

The final backend regression run has **81 tests passing**. This does not constitute live OIDC provider verification. The frontend package currently has no dedicated auth test script.

### Additional automated tests needed

- Configuration completeness tests for every missing variable, invalid JSON/role map, invalid URL, and issuer normalization behavior.
- Additional JWT tests for missing `exp`/`iat`/`sub`, future `iat`, unknown `kid`, key rotation, JWKS outage, malformed role claim, and no mapped role.
- Authorization matrix tests for every endpoint and each of the four MedQ roles, including denial for future/default routes where appropriate.
- Patient-link tests for nonexistent claim IDs, mismatched/omitted `visit_id`, unlinked emergency/ABSTAIN alerts, idempotent retries, audited linking, and cross-patient session access.
- Frontend tests for authorization request parameters, PKCE/state, callback success/failure, invalid state/nonce, missing/ambiguous roles, patient-link mapping, token expiration, session-storage restoration, logout, and demo-mode separation.
- CORS tests for configured production origins, disallowed exact origins, preflight with required headers, and actual authenticated requests.
- End-to-end test against a configured non-production identity provider using synthetic accounts: patient, nurse, doctor, and admin; verify ID-token subject validation, access-token claim placement, and API audience.

**Completion gate:** Do not declare OIDC integration ready until the provider is configured, the automated checks above pass, all four roles are exercised against the real issuer using synthetic identities, and callback/logout/CORS behavior is verified in the target deployment environment.
