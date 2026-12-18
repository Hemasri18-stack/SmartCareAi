# MedQ frontend

Responsive React/Vite interface for the MedQ OPD triage project.

## Run locally

```sh
npm install
npm run dev
```

For a production bundle, run `npm run build`.

## Connected backend

Start the included FastAPI backend:

```sh
cd ../backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

The frontend is configured in `.env` to use `http://localhost:8001`. It provides `/health`, `/predict`, `/patients`, `/queue`, `/analytics`, `/safety-policy`, `/evaluation`, and patient-status endpoints. Patient records are persisted in SQLite.

The `/triage` route is the primary full-input AI-assisted assessment: enter visit context, complaint, health history, and observed vital signs to generate the report with level, department, detected red flags, safety overrides, data quality, and warnings. Emergency and red-flag results are shown in a prominent alert and sent to the in-app nurse alert queue when connected. The `/conversation` route keeps the separate patient voice conversation available from the sidebar; it speaks scripted prompts and listens for patient answers when browser on-device speech is available. If the browser reports that its local language pack is missing, the page offers an install action; otherwise, patients can use the text fallback. To send and persist alerts, run the backend and configure `VITE_API_BASE_URL` to `http://localhost:8001`; active alerts appear in the staff banner and can be acknowledged there. This is an in-app notification only, not SMS, paging, or a guaranteed real-time alarm. If the API is disconnected, the interface explicitly says that no nurse was notified.

The conversational flow is scripted and uses the same deterministic rules plus keyword matching as the backend; it is **not a generative AI model** and does not provide verified translations for every language. English, Hindi, and Hinglish prompts are available; other selected languages immediately request human review/interpreter support. Speech recognition is requested in on-device mode; supported browser and installed language services are required. Never delay urgent care to finish the conversation.

The triage result view shows returned vital-quality details, verification requirements, red flags, override reasons, and assessment method. The backend has no trained or calibrated confidence model, so confidence and class-probability values are not presented as calibrated metrics. **Model insights** shows a chronological labelled holdout score for the updated rule engine when its report has been generated. This is not hidden-test or clinical validation.

The patient examples and chart series in `src/data/demo.js` are fictional interface seed data. Registration drafts and demo records use this browser's local storage. Login and role switching are session-only previews; passwords are not stored, and these are not secure accounts. A real login, account creation, or role authorization system requires a backend identity provider. Model insights describe the synthetic-data context; detailed metrics are not presented unless explicitly loaded from verified evaluation artifacts.

The sign-in page includes an animated original SVG clinician illustration and motion elements as a fallback. The connected Spline editor was unavailable while this scene was being authored, so no Spline scene is embedded yet.

## Routes

- `/` Overview dashboard
- `/register` Patient registration
- `/patients` Patient records
- `/triage` Full AI-assisted patient assessment
- `/conversation` Patient voice conversation
- `/queue` Priority-aware demo queue
- `/departments` Department overview
- `/analytics` Analytics and CSV export
- `/insights` Model insights
- `/system` System monitoring
- `/settings` Browser preferences
