# MedQ frontend

React/Vite interface for the MedQ OPD triage demonstration. The UI distinguishes browser demo seed data from records loaded from the connected FastAPI service.

## Requirements and installation

Use Node.js 18 or newer. From the repository root:

```sh
cd FULL_CODE/application
npm ci
cp .env.example .env.local
```

The example configures `VITE_API_BASE_URL=http://127.0.0.1:8001` and leaves the OIDC authority and client ID blank. Edit `.env.local` if the backend uses another URL. Protected API workflows are enabled only when the API URL and frontend OIDC settings are present; Vite reads these values at startup, so changing them requires restarting the frontend. `.env.local` is ignored by Git.

## Start the application

In one terminal, start the backend following [the backend setup guide](../backend/README.md). Then start Vite from `FULL_CODE/application`:

```sh
npm run dev -- --host 127.0.0.1
```

Open the URL Vite prints (normally `http://127.0.0.1:5173`). If the API URL or frontend OIDC settings are missing, the interface uses clearly labelled demo data and does not send protected workflow requests. The public health check still reports when the backend is reachable but OIDC setup is required. With OIDC unconfigured, protected backend endpoints fail closed with `503`; demo sign-in does not authenticate API requests.

Build and preview the production bundle:

```sh
npm run build
npm run preview -- --host 127.0.0.1
```

## Implemented screens and connected behavior

- `/` overview dashboard
- `/register` patient intake; persists through `POST /patients` after authenticated OIDC sign-in
- `/patients` patient directory
- `/triage` full assessment form; sends `POST /predict`, displays safety status, data quality, flags, and warnings
- `/conversation` persistent scripted assessment with backend-selected complaint-specific prompts, a backend-enforced 10-question ceiling, and browser speech APIs where supported; answer-conditioned clinical branching is not implemented
- `/queue` connected queue and nurse-alert list, with refresh, active-patient status updates, alert acknowledgement, and linking of unlinked alerts to an existing patient record
- `/departments`, `/analytics`, `/insights`, `/system`, `/settings`

Registration and the assessment form expose loading/error states. A failed backend registration keeps the form values available for correction or retry. Assessments for a saved patient refresh the local patient list and queue. The triage form sends a stable UUID `Idempotency-Key` for retries; the backend owns alert creation so a browser retry does not create a second alert for the same assessment. An assessment without a verified patient record is marked unlinked, and any urgent alert remains visible in the staff queue. Authorized staff can link it to an existing patient record; the backend records the linking actor, role, time, and source. The dashboard does not calculate average wait time; historical queue timing is not a live operational metric in this demo.

The frontend uses the same deterministic triage engine through the API. It does not contain or invoke a trained ML model. The conversation stores questions and answers in SQLite and restores the active session after a page refresh. The opening complaint question counts toward the backend-enforced maximum of 10. Level 1/2 results interrupt routine questioning and create a persistent nurse alert; this remains a deterministic demonstration, not a diagnosis.

Conversation prompts are implemented in English, Hindi, and Hinglish only. Other listed language choices create a nurse/interpreter referral rather than an automated assessment. Browser voice recognition is restricted to local processing where supported. Recognized speech is shown in an editable response field and is not submitted until the patient confirms it. Voice features depend on browser support and locally installed speech packs.

## Demo data and limitations

`src/data/demo.js` contains fictional example patients, charts, departments, and queue stages. When protected API access is unavailable, these values are clearly identified as demo data; they are not backend records. Connected patient data is stored in the backend SQLite database and kept only in application memory, not copied into the browser's demo-data storage. Demo records use a separate browser-storage key. Some dashboard arrival charts and department overview values remain illustrative demo data even when backend totals are connected.

The OIDC client uses Authorization Code with PKCE and stores tokens in tab-scoped `sessionStorage`. Configure `VITE_API_BASE_URL`, `VITE_OIDC_AUTHORITY`, `VITE_OIDC_CLIENT_ID`, and provider-approved `VITE_OIDC_SCOPE` after registering the exact callback URL (`/auth/callback`) and logout URL (`/login`). Set `VITE_OIDC_PROVIDER=keycloak` to enable the hosted Keycloak registration action. The MedQ page never collects passwords: login, password confirmation and policy, email verification, and password reset remain on the identity provider. The OIDC library validates the ID token for sign-in; the backend independently validates the API access token and returns the canonical MedQ role and patient link through `GET /auth/me`. The role and patient-link claims are required in the access token only, and the frontend verifies that its ID-token subject matches the API-validated subject. Backend claim mapping and CORS origins are documented in [the backend setup guide](../backend/README.md). No provider is configured, so live account authentication remains unavailable. Patient history and reports are not implemented. Nurse notifications are in-app only and are not paging/SMS or guaranteed real-time escalation. All included patient datasets are synthetic. This academic demo is not clinically validated and must not be used to make real-care decisions.

## MedQ frontend demonstration access

The frontend login is a demonstration-only gate. Any nonempty email and password opens the existing dashboard in local React state; the values are not sent to an authentication API and are not saved as a real account. This is not secure authentication. Do not enter a real password or use this mode to protect sensitive data. Dashboard data remains demonstration data because backend API integration is disabled in this frontend mode.
