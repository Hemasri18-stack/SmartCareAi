# MedQ Real Authentication Implementation Report

## Result

The demo login and self-selected browser role flow has been removed from the frontend authentication path. MedQ now relies on the existing OIDC Authorization Code with PKCE integration. Email/password entry, password confirmation and policy enforcement, email verification, and password reset are handled by the identity provider's hosted pages; MedQ does not receive passwords.

No identity provider is configured in the checked-in environment examples. Therefore genuine registration, login, verification email, password recovery, role issuance, logout at the provider, and session-expiry behavior remain **blocked for live verification**. The implementation does not simulate successful authentication.

## Existing implementation audited

- `AuthScreen.jsx` previously offered email, a password field, and role selection only when OIDC was absent. Submitting those fields returned a message that real authentication was not connected. A separate demo button then created a client-only profile.
- `App.jsx` restored that profile from `sessionStorage`, let the user switch among patient, nurse, doctor, and admin roles, and rendered the dashboard without a backend bearer token. Demo patient registration could write browser-local records.
- With OIDC configured, the existing `auth.js` used `oidc-client-ts` Authorization Code with PKCE, `sessionStorage`, `/auth/callback`, and `/login` post-logout redirect. The frontend then called `GET /auth/me` with the access token and required a matching OIDC subject and canonical backend role.
- The backend verifies access-token signature, issuer, audience, time claims, and configured role mapping. `/auth/me` returns the validated backend context. Patient access additionally requires the configured patient-ID claim. These backend controls were inspected and left unchanged.
- Example issuer, audience, JWKS URL, and frontend OIDC authority/client ID values are blank. No credentials were present or added.

## Implementation

- Removed demo login, demo signup, browser demo-session restoration, local role switching, and auth-screen password collection.
- Added an email field used only as the optional OIDC `login_hint`. Login redirects to the provider. Passwords are typed only on the provider's domain.
- Added distinct MedQ sign-in and create-account screens, email-format validation, visible sign-in/create-account actions, and a forgot-password action. When provider settings are absent, the actions remain visible and explain that secure authentication is not connected; pressing them reports the configuration blocker without simulating success.
- Added a Keycloak-only “Create patient account” action using the OIDC `prompt=create` request. It is enabled only when `VITE_OIDC_PROVIDER=keycloak`; the realm must enable user registration. No self-assigned roles are sent.
- Added a “Forgot password?” action that opens the normal hosted sign-in page with the optional email hint. The user selects the provider's “Forgot password?” link there. MedQ displays no account-existence result and does not call a user-enumerating endpoint.
- Callback/profile failures now clear the local OIDC user and display a generic sign-in error. Existing token validation and `/auth/me` matching remain in force. Existing tab-scoped `sessionStorage` and provider logout behavior remain.
- Patient registration fallback now fails with an authenticated-backend-required message instead of storing a patient locally.
- Updated the frontend environment example and setup documentation. No backend code, roles, patient data, or production database was changed.

Passwords, confirmation fields, password-strength feedback, duplicate-email checks, email verification instructions, and registration success/error details appear on the provider-hosted screens. Duplicating password fields in MedQ would send secrets through the SPA and undermine the existing OIDC design. The identity provider must enforce password policy and return tokens only after its configured verification workflow. The app's return to an authenticated dashboard depends on successful OIDC callback and backend `/auth/me`; it does not show a fabricated registration-success state.

## Provider configuration required

The following are placeholders and instructions, not configured credentials:

| Setting | Required configuration |
|---|---|
| Realm / issuer | Create a Keycloak realm. Its canonical issuer is `http://localhost:8080/realms/<realm>` for a loopback-only local setup; use the exact discovery-document `issuer` value for both `SMARTCARE_OIDC_ISSUER` and `VITE_OIDC_AUTHORITY`. Replace `<realm>` with the actual realm name. |
| Frontend client | Create a public OIDC client; enable Standard Flow, require PKCE `S256`, and do not create/use a browser client secret. Set its actual client ID as `VITE_OIDC_CLIENT_ID`. |
| Redirect URI | Register the exact frontend callback, locally `http://127.0.0.1:5173/auth/callback`. |
| Logout redirect | Register the exact post-logout URI, locally `http://127.0.0.1:5173/login`. |
| Web origin | Allow only the exact frontend origin `http://127.0.0.1:5173`; production must use the deployed HTTPS origin. Backend CORS must allow the same origin via `SMARTCARE_CORS_ORIGINS`. |
| API audience | Choose an API/resource identifier and set the same value in `SMARTCARE_OIDC_AUDIENCE`. Configure Keycloak audience mapping so the **access token** contains that value in `aud`. It is not necessarily the frontend client ID. |
| JWKS | Set `SMARTCARE_OIDC_JWKS_URL` to the realm discovery document's `jwks_uri` (normally `<issuer>/protocol/openid-connect/certs`). |
| Scopes | Start with `openid profile email` in `VITE_OIDC_SCOPE`, plus only provider-approved scopes needed for the API audience. |
| Roles | Configure an access-token mapper to emit a root `roles` claim (or set `SMARTCARE_OIDC_ROLE_CLAIM` to the actual claim name). Set `SMARTCARE_OIDC_ROLE_MAP_JSON` to map actual provider role values to exactly one of `patient`, `nurse`, `doctor`, or `admin`. Do not expose staff role assignment to public registrants. |
| Patient linkage | Set `SMARTCARE_OIDC_PATIENT_ID_CLAIM=medq_patient_id` only if that is the chosen claim. An authorized process must link a patient's identity to an existing MedQ patient record and issue its ID in the access token. A new public account without that link is rejected by `/auth/me`. Staff tokens do not require this claim. |

### Keycloak realm setup

1. In **Realm settings → Login**, enable **User registration**, **Forgot password**, and **Verify email**. Configure realm SMTP before testing verification or reset messages. Keycloak's documentation describes its hosted registration page and the `prompt=create` OIDC request for opening registration directly.
2. Configure a password policy appropriate to the deployment in **Authentication → Policies**. Keycloak validates the password on its own registration/reset pages. Use the registration screen's provider-side validation and confirmation; MedQ does not set a separate weaker minimum.
3. Assign a safe default `patient` role to self-registered identities only if public registration is intended. Ensure users cannot edit their role or assign staff roles. Assign nurse, doctor, and admin roles only through an authorized administrator process.
4. Do not grant a patient account a `medq_patient_id` merely from a user-entered value. Link it to a verified existing record through an authorized process. Until then, the backend intentionally denies the account's MedQ profile.
5. Configure the public client redirect, post-logout redirect, and web origin exactly as above. Add an audience mapper and access-token role mapper; verify the actual token claims using synthetic/test identities before any live access.
6. Put secrets only in the local provider/backend environment or secret manager. Never add them to Vite variables, source code, or reports. No Docker availability is assumed and no provider container was started for this verification.

Keycloak references: [Server Administration Guide — registration and `prompt=create`](https://www.keycloak.org/docs/latest/server_admin/#_redirect-to-registration-screen), [forgot-password configuration](https://www.keycloak.org/docs/latest/server_admin/#_enabling-forgot-password), [email verification and registration behavior](https://www.keycloak.org/docs/latest/server_admin/#_user-registration).

## Authorization and session behavior

The frontend no longer trusts a locally selected role. It accepts a session only after OIDC callback and a successful `/auth/me` response whose subject matches the ID-token subject and whose role is canonical. The backend continues to validate the API access token and enforce its existing role policy. A patient role also needs a patient-record link. The authentication session remains tab-scoped in `sessionStorage`; expiry is checked by the existing OIDC user handling, and logout uses the provider end-session redirect.

Public registration cannot select a role in MedQ. Safe default-role issuance is a Keycloak realm responsibility and has not been exercised. Backend role guards were not weakened or changed.

## Files inspected or modified

Modified:

- `FULL_CODE/application/src/pages/AuthScreen.jsx`
- `FULL_CODE/application/src/pages/auth-screen.css`
- `FULL_CODE/application/src/services/auth.js`
- `FULL_CODE/application/src/App.jsx`
- `FULL_CODE/application/.env.example`
- `FULL_CODE/application/README.md`
- `FULL_CODE/evaluation/medq_real_authentication_implementation_report.md` (this report)

Inspected, unchanged:

- `FULL_CODE/backend/main.py`
- `FULL_CODE/backend/.env.example`
- `FULL_CODE/backend/README.md`
- Existing OIDC readiness and live-verification reports
- Existing backend test suite and frontend package configuration

## Tests and results

- Backend: `python3 -m unittest discover -s . -p 'test_*.py'` from `FULL_CODE/backend` — **95 tests passed**.
- Frontend: `npm run build` from `FULL_CODE/application` — **passed** (Vite production build).
- No provider-driven authentication test or browser test ran because the OIDC provider configuration is absent. The backend tests are regression tests, not proof of live identity-provider behavior.
- No provider-specific UI unit-test harness is configured. The exact authorization redirect, provider form validation, and reset screens were not exercised in a browser.

| Requested scenario | Status |
|---|---|
| Valid/invalid email, weak password, confirmation mismatch | **Blocked live**; entered and validated on the provider-hosted registration form. |
| Duplicate registration and email verification | **Blocked live**; require configured realm, SMTP, and test mailbox. |
| Correct credentials, incorrect password, unregistered email | **Blocked live**; requires real provider test accounts. MedQ errors are generic to avoid account enumeration. |
| Password reset | **Blocked live**; requires Keycloak Forgot password, SMTP, and test mailbox. |
| Logout and expired session | **Blocked live**; existing OIDC handling inspected, but no provider session was available. |
| Unauthenticated protected API access | Existing backend regression suite passed; no new live-token browser request was made. |
| Nurse, doctor, administrator restrictions | Existing backend policy and regression suite retained; live role-token checks blocked. |
| Public registration cannot assign privileged roles | UI has no role selector; actual role assignment/default-role configuration must be verified in Keycloak before enabling registration. |

## Remaining blockers and limitations

- No issuer, client ID, API audience, JWKS URI, role mappings, patient claim, or SMTP provider settings are configured. Live login, registration, verification, reset, and session tests cannot yet run.
- The frontend uses the hosted Keycloak login/registration/reset forms so passwords and password confirmation never pass through MedQ. Immediate password-strength/mismatch feedback and duplicate-email handling are therefore provided by Keycloak, not duplicated in the MedQ SPA.
- Email verification is enforced by the identity provider's realm configuration; MedQ does not independently inspect an `email_verified` claim. Verify the realm is configured to block sign-in until verification before deployment.
- A public patient account cannot access the API until an authorized workflow links it to an existing patient record and the provider issues the configured patient-ID claim.
- The existing backend authorization policy was preserved as implemented; this work does not change its route-level role rules.

No live authentication is claimed by this report.
