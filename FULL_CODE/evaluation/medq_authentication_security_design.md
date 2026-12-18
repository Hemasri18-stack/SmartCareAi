# MedQ internal authentication security design

## Status and verified starting point

This is a proposed architecture only; no source, database, backup, or Git metadata was changed to produce it. The backend already defines `users`, `auth_sessions`, `password_reset_tokens`, and `auth_login_attempts`. `users` has a unique case-insensitive email, roles constrained to `patient`, `doctor`, and `admin`, statuses `active`, `pending_approval`, and `deactivated`, plus doctor approval fields and an optional patient link. Sessions store a SHA-256 token digest, user ID, creation/expiry times, and remembered flag. Reset rows store digest, user ID, creation/expiry, and used time. Argon2 password helpers and opaque token generation exist. The middleware still accepts Bearer tokens and now also looks for a `medq_session` cookie; no endpoint issues that cookie. The current fixed CSRF marker is not a real CSRF token. OIDC is still in use by the frontend.

## Deployment recommendation

Prefer serving the frontend and API through one HTTPS origin (for example, frontend at `/` and API under `/api`). This avoids cross-origin cookie complexity while retaining explicit CSRF controls. Set the cookie `Secure` in production, `HttpOnly`, `SameSite=Lax`, `Path=/`, and a bounded `Max-Age`. `SameSite` is defense in depth, not the CSRF mechanism. Never use wildcard origins with credentialed CORS.

If separate origins are required, configure `SMARTCARE_CORS_ORIGINS` as the exact frontend origin(s), enable `allow_credentials=True`, and allow only required methods and headers, including `Content-Type`, `X-CSRF-Token`, and `X-CSRF-Preflight`. Frontend requests must set `withCredentials: true`. Use HTTPS for both origins. For truly cross-site deployments the cookie generally needs `SameSite=None; Secure`; this increases CSRF exposure and makes exact Origin checking and token validation mandatory. Avoid unrelated registrable domains if possible.

## Authentication and session flow

1. A client first requests a public CSRF bootstrap endpoint. The server returns a cryptographically random pre-auth token in JSON and binds its digest to a short-lived, `HttpOnly` pre-auth cookie (or server-side short-lived state). The token is not an authentication credential. The browser keeps the returned token in memory and sends it in `X-CSRF-Token` for registration, login, and password-reset requests. Require a matching allowed `Origin` (and reject `Sec-Fetch-Site: cross-site` when present). This prevents login CSRF before a user session exists; SameSite and CORS are supplemental.
2. Registration accepts full name, email, password, confirmation, and only `patient` or `doctor`; role is selected from a strict allowlist and never accepts `admin`. Normalize/validate email, enforce six-character minimum and confirmation server-side, hash with the existing Argon2 helper, and rely on the unique email constraint. Patient accounts can be active and linked to a patient row only under a documented, safe linking rule; do not link by a frontend-supplied patient ID. Doctor accounts are created as `pending_approval`, cannot obtain clinical access, and require an admin action.
3. Login validates email/password server-side, performs uniform error responses, applies existing login-attempt throttling, and refuses inactive accounts. Pending doctors receive a non-authenticating pending status response; they do not receive a session. For active accounts create a high-entropy opaque token (existing `new_opaque_token`), store only its SHA-256 digest in `auth_sessions`, and send the raw token only in a cookie. Expiration is 8 hours by default or 14 days for an explicit remember choice, matching existing constants. Set the cookie Max-Age to the selected lifetime. Rotate the pre-auth CSRF state and issue a new session-bound CSRF token on successful login.
4. Every authenticated request hashes the cookie token and looks it up in `auth_sessions`, checks `expires_at > now`, and checks current account status. A missing, malformed, unknown, expired, revoked, or deactivated session returns 401. Role and patient linkage come from the database row, never from request data. Session renewal, if later added, must rotate the opaque token and atomically revoke the old digest; do not extend indefinitely without rotation.
5. Logout validates CSRF, deletes/revokes the current digest server-side, clears the cookie using the same Path/SameSite/Secure attributes, and clears the CSRF cookie/state. Expiration is enforced on every request; periodic cleanup may remove expired session rows. Account deactivation and password reset should revoke all that user's sessions.

## CSRF lifecycle and validation

Use a synchronizer-token design, not a static marker. Generate tokens with a cryptographically secure random source (at least 256 bits), bind the digest to the session record/state, and compare in constant time. The browser receives the token only through a same-origin JSON response and keeps it in memory; it is not stored in localStorage. A session-bound CSRF token can be stored server-side in a new column/table or derived with an HMAC from the session secret and a server-held key. Prefer a separate session-CSRF table/column if key rotation and operational key management are not already established. Do not place a CSRF secret in the session cookie because it is HttpOnly.

For every cookie-authenticated state-changing request (POST/PATCH/PUT/DELETE), require: valid session, matching CSRF token, exact allowed Origin, and an appropriate Fetch Metadata value when supplied. Public registration/login/reset requests use the pre-auth token plus exact Origin checks. GET/HEAD must not mutate state. CORS preflights are handled before authentication and return only configured origins, credentials, and approved headers. Keep a token refresh endpoint for expired pre-auth/session CSRF state; it must not authenticate the user by itself.

## Proposed endpoint contracts

All endpoints use JSON. Error responses must not leak whether an email exists or whether a password was correct.

| Endpoint | Access and behavior |
|---|---|
| `GET /auth/csrf` | Public bootstrap; sets short-lived HttpOnly pre-auth cookie and returns random CSRF token JSON. Exact Origin policy applies. |
| `POST /auth/register` | Pre-auth CSRF required. Inputs: `full_name`, `email`, `password`, `password_confirmation`, optional `phone`, `account_type` limited to patient/doctor. Never accepts admin. Patient success creates active account; doctor success creates pending account. |
| `POST /auth/login` | Pre-auth CSRF required. Inputs: email, password, optional `remember_me`. Generic invalid-credential response; no session for inactive/pending doctor. Active success sets session cookie and returns minimal profile plus CSRF token. |
| `POST /auth/logout` | Authenticated session and session CSRF required. Revokes current server session and clears cookies. |
| `GET /auth/me` | Authenticated session; returns database-derived profile, role, status, and linked patient ID if authorized. |
| `POST /auth/forgot-password` | Pre-auth CSRF required. Always returns the same generic response. Create time-limited single-use token only for eligible active accounts. If SMTP is configured, email a reset link; otherwise do not claim delivery and document an operator-only recovery path that does not expose token in public responses. |
| `POST /auth/reset-password` | Pre-auth CSRF required. Accepts reset token and new password/confirmation. Atomically checks digest, unused state, and expiry; updates Argon2 hash, marks token used, and revokes all sessions. |
| `GET /auth/admin/users` | Active admin only; paginated minimal fields; never returns password hashes or token digests. |
| `POST /auth/admin/approve-doctor` | Active admin only and CSRF; doctor user ID and decision (approve/reject). Approval sets approval metadata and active status; rejection leaves non-active status. Audit actor and timestamp. |
| `PATCH /auth/admin/users/{user_id}/status` | Active admin only and CSRF; allow only active/deactivated, enforce doctor approval invariant, prevent accidental disabling of last admin, revoke sessions on deactivation. |

Existing stored fields appear sufficient for users, sessions, reset tokens, and login throttling. A CSRF token binding mechanism may require a new table or column; inspect migration state and choose a backward-compatible `CREATE TABLE IF NOT EXISTS`/`ALTER TABLE` migration only after confirming no equivalent exists. Do not recreate or reset the existing tables. Approval audit history is not represented by the inspected users columns; if durable history is required, add an append-only audit table in a migration. No migration is needed merely to record current doctor approver and time because those fields already exist.

## Authorization policy

Backend authorization is authoritative. Patient requests are scoped to the authenticated user's patient link; any requested patient ID must match it. Patient registration must not permit arbitrary linking. Doctor routes require role `doctor`, active status, and non-null approval metadata. Admin endpoints require role `admin` and active status. Admin is provisioned out-of-band by a trusted operator or migration, never public signup. Deny by default for unknown roles/routes. Review existing route policy because the current broad role filter does not prove ownership for every patient-read path; add row-level checks to each endpoint that reads or mutates patient records. Avoid granting doctor access to admin-only evaluation/user-management operations without an explicit policy.

## Password recovery and inactive accounts

Reset tokens are generated randomly, stored only as SHA-256 digests, expire after the existing 20-minute constant, and are consumed with a single atomic update guarded by `used_at IS NULL` and unexpired time. Never reveal account existence in HTTP status, response body, or materially different timing. Do not log reset tokens. SMTP configuration uses the existing `SMARTCARE_SMTP_*` settings; until all required settings are valid and a delivery attempt succeeds, report that email delivery is not configured/available. Pending doctors and deactivated accounts do not authenticate. Deactivation revokes sessions; activation does not reinstate old sessions. Password reset revokes existing sessions and requires a fresh login.

## Frontend integration

The current frontend uses `oidc-client-ts`, Authorization headers, and checks OIDC configuration before enabling protected APIs. A later frontend phase must replace those checks with backend session restoration via `GET /auth/me`, use Axios `withCredentials: true`, call `/auth/csrf` before public mutations, retain CSRF token only in memory, and attach `X-CSRF-Token` to all mutations. On 401, clear in-memory auth state and return to login; do not redirect on 403. UI role routing is convenience only; backend authorization remains mandatory. Remove OIDC code/dependencies only after all application imports, routes, docs, environment variables, and deployment configs are migrated and searched.

## Threats and mitigations

- **Session theft/replay:** opaque 256-bit token, digest-only storage, HttpOnly/Secure cookie, HTTPS, short expiration, server-side revocation, rotation on login/renewal, no token logging.
- **CSRF including login CSRF:** pre-auth synchronizer token for public mutations, session-bound token for authenticated mutations, strict Origin/Fetch Metadata checks, SameSite as defense in depth.
- **Credential stuffing:** existing login-attempt table, bounded rate limits and generic errors; consider deployment-level IP throttling and monitoring.
- **Privilege escalation:** never accept role or patient linkage as authority; admin provisioned out of band; doctor approval checked on every request.
- **Patient data exposure/IDOR:** row-level ownership checks in every patient endpoint, with negative tests using two patient identities.
- **Reset-token theft/reuse:** digest-only, short TTL, single-use atomic consume, no URL/query logging, revoke sessions after reset.
- **Email enumeration:** identical forgot-password response and timing behavior regardless of account presence.
- **Cross-origin credential leakage:** exact allowlist, no wildcard with credentials, HTTPS, explicit methods/headers, avoid permissive subdomain patterns.
- **Account deactivation race:** re-read active user state from DB on every authenticated request and revoke sessions as part of status change transaction.

## Test plan

Use a separate temporary SQLite database and FastAPI TestClient. Cover schema migration on a copy/new empty database; registration success, duplicate/invalid email, short/mismatched password, and admin-registration rejection; correct/incorrect/unregistered login and generic failures; pending doctor login denial, approval and subsequent access, rejection; cookies and flags for development/production settings; session restoration, expiry, malformed/unknown/revoked token, logout and replay rejection; CSRF bootstrap, missing/wrong token, cross-origin rejection, pre-auth login CSRF, and valid protected mutation; CORS preflight/credential headers; password reset unknown-account indistinguishability, expiry, reuse, password policy, session revocation, SMTP-disabled honest response; patient A cannot read/update patient B; patient cannot reach admin/staff routes; doctor cannot reach admin routes; admin-only management and last-admin safety; account deactivation immediately invalidates sessions. Also run all existing backend tests to detect OIDC compatibility regressions while OIDC remains installed.

## Unresolved decisions before implementation

1. What exact production frontend origin(s) and API origin will be deployed? Same-origin reverse proxy is recommended.
2. Should “remember me” persist for 14 days as the existing constant suggests, and should the default be session-only/8 hours?
3. How will patient accounts be associated with existing patient records? Safe automatic matching rules are not established; never trust a client-supplied patient ID.
4. What SMTP provider and sender will be configured? Until then, password reset can create tokens but cannot deliver them safely to end users.
5. Where and how will admins be provisioned initially, and should doctor rejection be represented as `deactivated` or a distinct status? Existing status constraint offers no rejected state.
6. Is durable approval/deactivation audit history required beyond current `doctor_approved_at` and `doctor_approved_by` fields?
7. Which browser origins must be supported in development and production, and is TLS terminated at a trusted reverse proxy?

Until these decisions are resolved and the endpoint/CSRF design is implemented and tested, the current cookie lookup and static CSRF marker must not be treated as a complete authentication system.
