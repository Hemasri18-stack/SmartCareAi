# MedQ backend

FastAPI service for patient validation, NLP red-flag detection, safety-rule triage, persistent patient records, and the live queue.

## Start

```sh
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8001
```

Interactive API documentation is available at `http://127.0.0.1:8001/docs`.

## Main endpoints

- `GET /health`
- `POST /predict`
- `GET /nurse-alerts`
- `POST /nurse-alerts`
- `PATCH /nurse-alerts/{alert_id}/acknowledge`
- `GET /patients`
- `POST /patients`
- `PATCH /patients/{patient_id}/status`
- `GET /queue`
- `GET /nurse-review-queue`
- `GET /safety-policy`
- `GET /evaluation`
- `GET /analytics`

Patient data is stored in `smartcare.db` by default. Set `SMARTCARE_DB` to change the SQLite database location.
Unacknowledged nurse alerts are also stored in this database and appear in the frontend alert banner while the backend is connected. Startup applies an additive SQLite migration that associates new patient-linked alerts with their patient; existing alerts are retained and remain unlinked.

An abstaining assessment is saved with `triage_level: "ABSTAIN"` and status `Nurse review`. It retains its abstention reason and null department/confidence, creates a persistent review alert, and appears in both `/nurse-review-queue` and `/queue`. The `/predict` response includes the persisted alert as `nurse_alert`; the frontend displays it and does not create a second alert for the same abstention. For repeated anonymous requests within one conversation, send the returned alert ID as `nurse_alert_id` to update/reuse that active alert. Acknowledged alerts remain resolved; a later abstention creates a new alert. An anonymous request without a matching saved `visit_id` or an existing `nurse_alert_id` still creates an unlinked alert, so independent anonymous requests cannot be deduplicated by patient. The general queue places known level 1/2 emergencies ahead of nurse-review cases, then routine levels.

## Assessment behavior and transparency

`POST /predict` uses deterministic vital-sign escalation rules and keyword matching. Critical vital overrides and detected red flags are evaluated before insufficient-information abstention; their existing thresholds are unchanged. Its response reports usable vital names, excluded values, data sufficiency, verification warnings, red flags, override reasons, and the selected department. A critical recorded vital prompts immediate rechecking by clinical staff.

The service does not load a trained or calibrated model. `confidence`, `model_confidence`, and `class_probabilities` are therefore returned as `null`; the response identifies the assessment method and explains that calibration is unavailable.

The conversational intake uses predefined symptom-specific questions and the same local safety-rule endpoint; it does not call a generative AI model or provide verified translation for every language. Emergency, urgent, skipped-question, and not-assessable cases can create persistent nurse alerts. This is a demo notification inside the connected app, not an external paging/SMS service; staff must still follow local emergency procedures.

`GET /safety-policy` describes the scoring policy, including the 20-point missed-emergency cost. `GET /evaluation` serves the updated engine's chronological labelled holdout report when generated, separately from the older baseline report. The hidden test set is not evaluated because its labels are unavailable.

Generate the current engine report from this directory with:

```sh
python evaluate_rule_engine.py --holdout-fraction 0.2
```

The script holds out the last 20% of labelled visits by arrival time and scores them with the project's official `evaluate.py`. It writes `../evaluation/live_engine_holdout_score.json`. The evaluator's Python dependencies (`numpy` and `pandas`) must be installed.

All data and labels are synthetic. This service is an academic decision-support demonstration, not a clinically validated diagnosis or triage system.
