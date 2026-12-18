# FULL_CODE file architecture and usage

File-by-file inventory of 327 files under `FULL_CODE/` (excluding regenerable `node_modules/`, `dist/`, Python caches and virtual environments). It covers source, synthetic datasets, and report artifacts.

## Live application flow

```text
Browser
  -> application/src/main.jsx
  -> application/src/App.jsx
       /triage       full-input clinical assessment and report
       /conversation persistent scripted patient assessment
  -> application/src/services/api.js
  -> backend/main.py (OIDC bearer verification and role/ownership guards)
       /assessment-sessions persistent session and question-limit API
       /predict existing full-form assessment API
  -> backend/triage_engine.py
  -> backend/SQLite database (patients, alerts, assessment sessions; SMARTCARE_DB)
```

The full assessment is the primary workflow. It sends visit context, symptoms, history, and measured vital signs to `POST /predict` with a UUID idempotency key; the backend returns level, department, red flags, override reasons and data-quality warnings. Emergency, urgent, abstention, and verification-required results can create persisted in-app nurse alerts. Assessments without a verified patient record are explicitly unlinked; staff can later associate an alert with an existing patient record, with actor and timestamp audit history. The separate conversation page stores its scripted questions and answers in an `assessment_sessions` table. Its API counts the opening complaint prompt, enforces a maximum of 10 issued questions, and interrupts on existing Level 1/2 safety results. It uses no generative model. The backend selects from the existing complaint-oriented question sequences and excludes previously issued/answered questions; free-text answer meaning does not reorder or suppress danger-sign questions. Clinician-reviewed answer-conditioned branching remains incomplete.

The live complaint rules normalize Unicode/case/contractions, use boundary-aware phrase matching, and apply limited clause-level negation, history, and patient-subject checks. This is deterministic keyword logic rather than general NLP. Invalid reversed blood-pressure readings are not reordered: they are excluded and escalated to Level 2 for manual verification. Negative ages are not treated as infants and are returned with an age-verification warning.

OIDC bearer-token validation and API role/ownership guards are present, but no provider is configured in the repository. Protected API routes fail closed until the provider issuer, API audience, JWKS endpoint, role mapping, and patient-ID claim are configured. The backend reads authorization claims from the validated access token; the frontend checks its validated ID-token subject against the subject returned by protected `GET /auth/me`. The frontend uses demo records unless the API URL and frontend OIDC settings are present; it distinguishes a reachable but authentication-locked backend from a usable protected API. The frontend demo login is not API authentication, and provider sign-in and patient portal history have not been verified or implemented, respectively.

## Which files are active

- **Web runtime:** `application/src/`, `application/index.html`, `application/vite.config.js`.
- **Assessment runtime:** `backend/main.py` and `backend/triage_engine.py`.
- **Local configuration/storage:** `application/.env.local` (copy from `.env.example`), backend SQLite database selected by `SMARTCARE_DB` (patients, nurse alerts, and assessment sessions).
- **Tests:** `backend/test_*.py`; run with unittest after installing `backend/requirements-dev.txt`. API/database tests use temporary SQLite files.
- **Offline/research:** `nlp/`, `models/`, `preprocessing/`, `evaluation/`, `data_audit/`, and `safety/`. These are not run on normal web requests.
- **Generated/review artifacts:** CSV/JSON/TXT files in report directories and serialized experiment files. These are outputs or review inputs, not services.

The backend initializes or migrates its configured database at application startup. Importing `backend/main.py` has no database side effect. Setup commands and the implemented-feature limitations are maintained in the application and backend READMEs.

## Folder guide

- `application/` - React/Vite frontend. Main runtime entry is App.jsx -> api.js -> FastAPI.
- `backend/` - Live FastAPI service. main.py owns HTTP/SQLite; triage_engine.py contains active assessment rules; tests verify behavior.
- `nlp/` - Offline symptom-vocabulary, annotation, and error-analysis work. Runtime keyword rules currently live in backend/triage_engine.py; research scripts/reports are not automatically imported.
- `models/` - Offline model/vital-sign experiments and audits: training, calibration, missing blood-pressure values, subgroup safety, prediction transitions, and error cohorts. The running API does not load an XGBoost model.
- `preprocessing/` - Offline experiments for normalization, spelling repetition, negation, temporality and symptom scope; not the live request pipeline.
- `evaluation/` - Offline scoring and saved evaluation artifacts; backend/evaluate_rule_engine.py produces the rule-engine holdout report.
- `data_audit/` - Offline dataset profiling and data-quality reports.
- `safety/` - Synthetic queue and wait-time simulation; not live hospital operations.

## Complete file-by-file inventory

Descriptions distinguish runtime use from offline analysis.

### `FULL_CODE/` root

| File | What it contains / how it is used |
|---|---|
| `ARCHITECTURE.md` | This file: complete inventory and live/offline usage map. |

### `application/`

| File | What it contains / how it is used |
|---|---|
| `application/.env` | Local Vite environment configuration (values intentionally not reproduced). |
| `application/index.html` | Vite HTML shell and app mount document. |
| `application/package-lock.json` | Pinned dependency resolution for reproducible npm installs. |
| `application/package.json` | Frontend scripts and dependency manifest (Vite, React, UI and chart libraries). |
| `application/public/favicon.svg` | Browser-tab favicon. |
| `application/README.md` | Frontend setup, routes, voice-chat limitations, and backend connection notes. |
| `application/src/App.jsx` | Application routes, staff layout/sidebar, full assessment form/report, nurse alert banner, and other dashboard pages. |
| `application/src/components/ClinicalHero.jsx` | Decorative clinician illustration used by the sign-in experience. |
| `application/src/components/ConversationalTriage.css` | Voice-chat, speech status, and conversation layout styles. |
| `application/src/components/ConversationalTriage.jsx` | Scripted, persistent patient conversation; API-enforced question cap, interrupt handling, and editable on-device speech transcripts. |
| `application/src/data/demo.js` | Fictional browser-demo patients and chart/department seed values. |
| `application/src/main.jsx` | React entry point; mounts the application and global stylesheet. |
| `application/src/pages/AuthScreen.jsx` | Demo sign-in, role selection, and account-preview UI. |
| `application/src/services/api.js` | Axios client and endpoint wrappers for triage, assessment sessions, patients, queue, analytics and alerts. |
| `application/src/styles.css` | Shared app, layout, form, dashboard, and responsive styles. |
| `application/src/triage-results.css` | High-contrast emergency and red-flag report styles. |
| `application/vite.config.js` | Vite development/build configuration. |
### `backend/`

| File | What it contains / how it is used |
|---|---|
| `backend/evaluate_rule_engine.py` | Offline chronological holdout evaluation for the deterministic rule engine. |
| `backend/main.py` | FastAPI endpoints, SQLite setup, patient normalization/CRUD, persistent conversation sessions, predictions, analytics, queue and nurse alerts. |
| `backend/README.md` | Backend setup, endpoints, rule-engine behavior, evaluation, and safety limitations. |
| `backend/requirements.txt` | Python dependencies for the FastAPI service. |
| `backend/smartcare.db` | Local SQLite database used by the API for patient records, nurse alerts and conversation sessions. |
| `backend/test_conversational_sessions.py` | Temporary-database tests for session access, restart persistence, idempotency, question limits, and emergency interruption. |
| `backend/test_nurse_alerts.py` | Unit tests for nurse-alert storage, urgency order, escalation and acknowledgement. |
| `backend/test_patient_normalization.py` | Unit tests for patient-input alias and normalization behavior. |
| `backend/test_triage_engine.py` | Unit tests for escalation, vital validation, red flags and abstention. |
| `backend/triage_engine.py` | Live deterministic assessment: vital cleaning, red-flag keyword matching, department choice and hard escalation rules. |
### `nlp/`

| File | What it contains / how it is used |
|---|---|
| `nlp/altered_sensorium_annotation_template.py` | Offline symptom-language detection experiment/helper: Altered sensorium annotation template; not directly mounted as an API endpoint. |
| `nlp/altered_sensorium_examples.py` | Offline symptom-language detection experiment/helper: Altered sensorium examples; not directly mounted as an API endpoint. |
| `nlp/analyse_altered_sensorium_candidate_noise.py` | Offline NLP experiment/annotation helper: Analyse altered sensorium candidate noise; scripted candidate labeling or error analysis. |
| `nlp/analyse_altered_sensorium_misses.py` | Offline NLP experiment/annotation helper: Analyse altered sensorium misses; scripted candidate labeling or error analysis. |
| `nlp/annotate_altered_sensorium.py` | Offline annotation/review dataset preparation: Annotate altered sensorium; creates or prepares review inputs. |
| `nlp/annotate_focused_altered_sensorium.py` | Offline annotation/review dataset preparation: Annotate focused altered sensorium; creates or prepares review inputs. |
| `nlp/audit_altered_sensorium_existing_matches.py` | Offline NLP audit/inspection: Audit altered sensorium existing matches; investigates coverage, context, false matches or remaining misses. |
| `nlp/audit_altered_sensorium_v2_concept_confusion.py` | Offline NLP audit/inspection: Audit altered sensorium version 2 concept confusion; investigates coverage, context, false matches or remaining misses. |
| `nlp/audit_altered_sensorium_vocabulary_coverage.py` | Offline NLP audit/inspection: Audit altered sensorium vocabulary coverage; investigates coverage, context, false matches or remaining misses. |
| `nlp/audit_child_danger_cluster.py` | Offline NLP audit/inspection: Audit child danger cluster; investigates coverage, context, false matches or remaining misses. |
| `nlp/audit_dehydration_concepts.py` | Offline NLP audit/inspection: Audit dehydration concepts; investigates coverage, context, false matches or remaining misses. |
| `nlp/audit_weakness_context.py` | Offline NLP audit/inspection: Audit weakness context; investigates coverage, context, false matches or remaining misses. |
| `nlp/automate_altered_sensorium_v2_annotation.py` | Offline NLP experiment/annotation helper: Automate altered sensorium version 2 annotation; scripted candidate labeling or error analysis. |
| `nlp/automate_independent_sensorium_annotations.py` | Offline NLP experiment/annotation helper: Automate independent sensorium annotations; scripted candidate labeling or error analysis. |
| `nlp/automate_vocabulary_review.py` | Offline NLP experiment/annotation helper: Automate vocabulary review; scripted candidate labeling or error analysis. |
| `nlp/build_altered_sensorium_unseen_audit.py` | Offline NLP analysis/report workflow: Build altered sensorium unseen audit; builds or compares detection evidence and metrics. |
| `nlp/build_altered_sensorium_v2_candidates.py` | Offline NLP analysis/report workflow: Build altered sensorium version 2 candidates; builds or compares detection evidence and metrics. |
| `nlp/build_altered_sensorium_vocabulary.py` | Offline NLP analysis/report workflow: Build altered sensorium vocabulary; builds or compares detection evidence and metrics. |
| `nlp/child_danger_detection_experiment.py` | Offline symptom-language detection experiment/helper: Child danger detection experiment; not directly mounted as an API endpoint. |
| `nlp/compare_altered_sensorium_v1_v2.py` | Offline NLP analysis/report workflow: Compare altered sensorium version 1 version 2; builds or compares detection evidence and metrics. |
| `nlp/consolidate_nlp_experiments.py` | Offline NLP analysis/report workflow: Consolidate NLP experiments; builds or compares detection evidence and metrics. |
| `nlp/correct_altered_sensorium_evidence.py` | Offline manual-review/validation workflow: Correct altered sensorium evidence; checks candidate annotations or phrase evidence. |
| `nlp/create_altered_sensorium_v2_annotation_dataset.py` | Offline annotation/review dataset preparation: Create altered sensorium version 2 annotation dataset; creates or prepares review inputs. |
| `nlp/create_altered_sensorium_vocabulary.py` | Offline annotation/review dataset preparation: Create altered sensorium vocabulary; creates or prepares review inputs. |
| `nlp/create_altered_sensorium_vocabulary_v2.py` | Offline annotation/review dataset preparation: Create altered sensorium vocabulary version 2; creates or prepares review inputs. |
| `nlp/create_dehydration_annotation_dataset.py` | Offline annotation/review dataset preparation: Create dehydration annotation dataset; creates or prepares review inputs. |
| `nlp/create_lethargy_annotation_template.py` | Offline annotation/review dataset preparation: Create lethargy annotation template; creates or prepares review inputs. |
| `nlp/dengue_warning_detection_experiment.py` | Offline symptom-language detection experiment/helper: Dengue warning detection experiment; not directly mounted as an API endpoint. |
| `nlp/detect_lethargy.py` | Offline symptom-language detection experiment/helper: Detect lethargy; not directly mounted as an API endpoint. |
| `nlp/discover_altered_sensorium_candidates.py` | Offline candidate/example discovery: Discover altered sensorium candidates; prepares cases for vocabulary review or audit. |
| `nlp/discover_drowsy_unseen_candidates.py` | Offline candidate/example discovery: Discover drowsy unseen candidates; prepares cases for vocabulary review or audit. |
| `nlp/discover_hindi_functional_impairment.py` | Offline candidate/example discovery: Discover hindi functional impairment; prepares cases for vocabulary review or audit. |
| `nlp/discover_impaired_arousal.py` | Offline candidate/example discovery: Discover impaired arousal; prepares cases for vocabulary review or audit. |
| `nlp/discover_impaired_arousal_broad.py` | Offline candidate/example discovery: Discover impaired arousal broad; prepares cases for vocabulary review or audit. |
| `nlp/discover_impaired_arousal_candidates.py` | Offline candidate/example discovery: Discover impaired arousal candidates; prepares cases for vocabulary review or audit. |
| `nlp/discover_lethargy_vocabulary.py` | Offline candidate/example discovery: Discover lethargy vocabulary; prepares cases for vocabulary review or audit. |
| `nlp/discover_poor_fluid_intake_false_negatives.py` | Offline candidate/example discovery: Discover poor fluid intake false negatives; prepares cases for vocabulary review or audit. |
| `nlp/discover_sleepy_unseen_candidates.py` | Offline candidate/example discovery: Discover sleepy unseen candidates; prepares cases for vocabulary review or audit. |
| `nlp/discover_sunken_eyes_false_negatives.py` | Offline candidate/example discovery: Discover sunken eyes false negatives; prepares cases for vocabulary review or audit. |
| `nlp/discover_sust_unseen_candidates.py` | Offline candidate/example discovery: Discover sust unseen candidates; prepares cases for vocabulary review or audit. |
| `nlp/discover_weakness_vocabulary.py` | Offline candidate/example discovery: Discover weakness vocabulary; prepares cases for vocabulary review or audit. |
| `nlp/evaluate_altered_sensorium_vocabulary.py` | Offline NLP analysis/report workflow: Evaluate altered sensorium vocabulary; builds or compares detection evidence and metrics. |
| `nlp/extract_child_danger_examples.py` | Offline candidate/example discovery: Extract child danger examples; prepares cases for vocabulary review or audit. |
| `nlp/extract_dengue_warning_examples.py` | Offline candidate/example discovery: Extract dengue warning examples; prepares cases for vocabulary review or audit. |
| `nlp/extract_unseen_emergency_complaints.py` | Offline candidate/example discovery: Extract unseen emergency complaints; prepares cases for vocabulary review or audit. |
| `nlp/filter_altered_sensorium_v2_candidates.py` | Offline candidate/example discovery: Filter altered sensorium version 2 candidates; prepares cases for vocabulary review or audit. |
| `nlp/inspect_altered_sensorium_vocabulary_overlap.py` | Offline NLP audit/inspection: Inspect altered sensorium vocabulary overlap; investigates coverage, context, false matches or remaining misses. |
| `nlp/inspect_impaired_arousal_metadata.py` | Offline NLP audit/inspection: Inspect impaired arousal metadata; investigates coverage, context, false matches or remaining misses. |
| `nlp/inspect_remaining_child_danger_cases.py` | Offline NLP audit/inspection: Inspect remaining child danger cases; investigates coverage, context, false matches or remaining misses. |
| `nlp/naudit_dehydration_concepts.py` | Offline symptom-language detection experiment/helper: Naudit dehydration concepts; not directly mounted as an API endpoint. |
| `nlp/ndiscover_sleepy_unseen_candidates.py` | Offline symptom-language detection experiment/helper: Ndiscover sleepy unseen candidates; not directly mounted as an API endpoint. |
| `nlp/nevaluate_altered_sensorium_spelling_normalization.py` | Offline symptom-language detection experiment/helper: Nevaluate altered sensorium spelling normalization; not directly mounted as an API endpoint. |
| `nlp/prepare_altered_sensorium_candidate_review.py` | Offline annotation/review dataset preparation: Prepare altered sensorium candidate review; creates or prepares review inputs. |
| `nlp/prepare_altered_sensorium_v2_review.py` | Offline annotation/review dataset preparation: Prepare altered sensorium version 2 review; creates or prepares review inputs. |
| `nlp/prepare_dehydration_manual_annotation.py` | Offline annotation/review dataset preparation: Prepare dehydration manual annotation; creates or prepares review inputs. |
| `nlp/prepare_focused_altered_sensorium_review.py` | Offline annotation/review dataset preparation: Prepare focused altered sensorium review; creates or prepares review inputs. |
| `nlp/prepare_independent_sensorium_review.py` | Offline annotation/review dataset preparation: Prepare independent sensorium review; creates or prepares review inputs. |
| `nlp/prepare_weakness_review_batch_01.py` | Offline annotation/review dataset preparation: Prepare weakness review batch 01; creates or prepares review inputs. |
| `nlp/prepare_weakness_review_batch_02.py` | Offline annotation/review dataset preparation: Prepare weakness review batch 02; creates or prepares review inputs. |
| `nlp/prepare_weakness_review_batch_03.py` | Offline annotation/review dataset preparation: Prepare weakness review batch 03; creates or prepares review inputs. |
| `nlp/red_flag_complaint_examples.py` | Offline symptom-language detection experiment/helper: Red flag complaint examples; not directly mounted as an API endpoint. |
| `nlp/red_flag_dataset_profile.py` | Offline symptom-language detection experiment/helper: Red flag dataset profile; not directly mounted as an API endpoint. |
| `nlp/red_flag_vocabulary_coverage.py` | Offline symptom-language detection experiment/helper: Red flag vocabulary coverage; not directly mounted as an API endpoint. |
| `nlp/reports/additional_lethargy_vocabulary_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Additional lethargy vocabulary candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_all_examples.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium all examples. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_candidate_discovery.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium candidate discovery. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_candidate_manual_review.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium candidate manual review. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_candidate_summary.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium candidate summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_evidence_audit.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium evidence audit. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_existing_match_audit.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium existing match audit. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_focused_review.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium focused review. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_focused_review_annotated.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium focused review annotated. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_manual_review.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium manual review. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_missed_case_analysis.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium missed case analysis. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_spelling_normalization_comparison.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium spelling normalization comparison. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_spelling_recovered.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium spelling recovered. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_unseen_audit.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium unseen audit. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_unseen_audit_summary.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium unseen audit summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_unseen_manual_review.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium unseen manual review. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v1_v2_comparison.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 1 version 2 comparison. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v1_v2_concept_comparison.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 1 version 2 concept comparison. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_annotation_dataset.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 annotation dataset. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_annotation_suggestions.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 annotation suggestions. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_concept_confusion_audit.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 concept confusion audit. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_concept_confusion_summary.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 concept confusion summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_filtered_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 filtered candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_multiple_concepts.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 multiple concepts. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_recovered_cases.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 recovered cases. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_remaining_misses.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 remaining misses. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_review.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 review. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_review_decisions.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 review decisions. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_v2_review_results.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium version 2 review results. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_coverage_audit.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary coverage audit. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_detection.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary detection. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_detection_summary.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary detection summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_missed.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary missed. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_review.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary review. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_review_autofilled.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary review autofilled. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_v1.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary version 1. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_v2.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary version 2. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/altered_sensorium_vocabulary_v2_before_loc_extension.csv` | Generated synthetic NLP review/evaluation artifact: Altered sensorium vocabulary version 2 before loc extension. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/child_danger_detection_results.csv` | Generated synthetic NLP review/evaluation artifact: Child danger detection results. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/child_danger_detection_summary.csv` | Generated synthetic NLP review/evaluation artifact: Child danger detection summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/child_danger_examples.csv` | Generated synthetic NLP review/evaluation artifact: Child danger examples. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/child_danger_unmatched_complaints.csv` | Generated synthetic NLP review/evaluation artifact: Child danger unmatched complaints. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/consolidated_altered_sensorium_comparison.csv` | Generated synthetic NLP review/evaluation artifact: Consolidated altered sensorium comparison. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/consolidated_altered_sensorium_spelling_summary.csv` | Generated synthetic NLP review/evaluation artifact: Consolidated altered sensorium spelling summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/consolidated_nlp_concept_summary.csv` | Generated synthetic NLP review/evaluation artifact: Consolidated NLP concept summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/consolidated_nlp_evaluation_report.txt` | Document/report artifact: Consolidated NLP evaluation report. |
| `nlp/reports/consolidated_nlp_overall_summary.csv` | Generated synthetic NLP review/evaluation artifact: Consolidated NLP overall summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/dehydration_annotation_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Dehydration annotation candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/dehydration_manual_annotation_template.csv` | Generated synthetic NLP review/evaluation artifact: Dehydration manual annotation template. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/dengue_detection_results.csv` | Generated synthetic NLP review/evaluation artifact: Dengue detection results. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/dengue_detection_summary.csv` | Generated synthetic NLP review/evaluation artifact: Dengue detection summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/dengue_unmatched_complaints.csv` | Generated synthetic NLP review/evaluation artifact: Dengue unmatched complaints. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/dengue_warning_examples.csv` | Generated synthetic NLP review/evaluation artifact: Dengue warning examples. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/drowsy_unseen_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Drowsy unseen candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/hindi_functional_impairment_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Hindi functional impairment candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/impaired_arousal_manual_review.csv` | Generated synthetic NLP review/evaluation artifact: Impaired arousal manual review. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/independent_sensorium_automated_suggestions.csv` | Generated synthetic NLP review/evaluation artifact: Independent sensorium automated suggestions. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/independent_sensorium_automated_summary.csv` | Generated synthetic NLP review/evaluation artifact: Independent sensorium automated summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/independent_sensorium_review_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Independent sensorium review candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/lethargy_detector_validation.csv` | Generated synthetic NLP review/evaluation artifact: Lethargy detector validation. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/lethargy_manual_annotation_template.csv` | Generated synthetic NLP review/evaluation artifact: Lethargy manual annotation template. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/multiple_red_flag_summary.csv` | Generated synthetic NLP review/evaluation artifact: Multiple red flag summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/poor_fluid_intake_false_negative_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Poor fluid intake false negative candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/red_flag_complaint_examples.csv` | Generated synthetic NLP review/evaluation artifact: Red flag complaint examples. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/red_flag_complaint_summary.csv` | Generated synthetic NLP review/evaluation artifact: Red flag complaint summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/red_flag_frequency.csv` | Generated synthetic NLP review/evaluation artifact: Red flag frequency. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/red_flag_vocabulary_coverage.csv` | Generated synthetic NLP review/evaluation artifact: Red flag vocabulary coverage. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/sepsis_detection_results.csv` | Generated synthetic NLP review/evaluation artifact: Sepsis detection results. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/sepsis_detection_summary.csv` | Generated synthetic NLP review/evaluation artifact: Sepsis detection summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/sepsis_signs_examples.csv` | Generated synthetic NLP review/evaluation artifact: Sepsis signs examples. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/sepsis_unmatched_complaints.csv` | Generated synthetic NLP review/evaluation artifact: Sepsis unmatched complaints. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/severe_bleeding_detection_results.csv` | Generated synthetic NLP review/evaluation artifact: Severe bleeding detection results. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/severe_bleeding_detection_summary.csv` | Generated synthetic NLP review/evaluation artifact: Severe bleeding detection summary. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/severe_bleeding_examples.csv` | Generated synthetic NLP review/evaluation artifact: Severe bleeding examples. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/severe_bleeding_unmatched_complaints.csv` | Generated synthetic NLP review/evaluation artifact: Severe bleeding unmatched complaints. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/sleepy_unseen_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Sleepy unseen candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/sunken_eyes_false_negative_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Sunken eyes false negative candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/sust_unseen_candidates.csv` | Generated synthetic NLP review/evaluation artifact: Sust unseen candidates. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/unseen_emergency_complaints.csv` | Generated synthetic NLP review/evaluation artifact: Unseen emergency complaints. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_context_audit.csv` | Generated synthetic NLP review/evaluation artifact: Weakness context audit. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_01.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 01. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_02.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 02. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_03.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 03. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_04.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 04. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_05.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 05. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_06.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 06. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_07.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 07. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_08.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 08. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_09.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 09. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_manual_review_batch_10.csv` | Generated synthetic NLP review/evaluation artifact: Weakness manual review batch 10. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_master_manual_annotations.csv` | Generated synthetic NLP review/evaluation artifact: Weakness master manual annotations. Used for offline inspection/manual annotation, not runtime. |
| `nlp/reports/weakness_vocabulary_frequency.csv` | Generated synthetic NLP review/evaluation artifact: Weakness vocabulary frequency. Used for offline inspection/manual annotation, not runtime. |
| `nlp/review_altered_sensorium_v2_candidates.py` | Offline manual-review/validation workflow: Review altered sensorium version 2 candidates; checks candidate annotations or phrase evidence. |
| `nlp/review_dehydration_phrase_candidates.py` | Offline manual-review/validation workflow: Review dehydration phrase candidates; checks candidate annotations or phrase evidence. |
| `nlp/review_impaired_arousal_candidates.py` | Offline manual-review/validation workflow: Review impaired arousal candidates; checks candidate annotations or phrase evidence. |
| `nlp/review_missed_poor_fluid_intake.py` | Offline manual-review/validation workflow: Review missed poor fluid intake; checks candidate annotations or phrase evidence. |
| `nlp/review_not_moving_candidates.py` | Offline manual-review/validation workflow: Review not moving candidates; checks candidate annotations or phrase evidence. |
| `nlp/review_poor_fluid_intake_candidates.py` | Offline manual-review/validation workflow: Review poor fluid intake candidates; checks candidate annotations or phrase evidence. |
| `nlp/review_remaining_sunken_eyes_records.py` | Offline manual-review/validation workflow: Review remaining sunken eyes records; checks candidate annotations or phrase evidence. |
| `nlp/review_sunken_eyes_candidates.py` | Offline manual-review/validation workflow: Review sunken eyes candidates; checks candidate annotations or phrase evidence. |
| `nlp/sepsis_signs_detection_experiment.py` | Offline symptom-language detection experiment/helper: Sepsis signs detection experiment; not directly mounted as an API endpoint. |
| `nlp/severe_bleeding_detection_experiment.py` | Offline symptom-language detection experiment/helper: Severe bleeding detection experiment; not directly mounted as an API endpoint. |
| `nlp/test_altered_sensorium_devanagari.py` | Offline NLP test/check: Test altered sensorium devanagari; research-only, not in the live API path. |
| `nlp/test_altered_sensorium_negation.py` | Offline NLP test/check: Test altered sensorium negation; research-only, not in the live API path. |
| `nlp/test_altered_sensorium_sleepy_candidates.py` | Offline NLP test/check: Test altered sensorium sleepy candidates; research-only, not in the live API path. |
| `nlp/test_altered_sensorium_spelling_variants.py` | Offline NLP test/check: Test altered sensorium spelling variants; research-only, not in the live API path. |
| `nlp/test_consciousness_adversarial.py` | Offline NLP test/check: Test consciousness adversarial; research-only, not in the live API path. |
| `nlp/test_consciousness_event_context.py` | Offline NLP test/check: Test consciousness event context; research-only, not in the live API path. |
| `nlp/test_current_unresponsiveness.py` | Offline NLP test/check: Test current unresponsiveness; research-only, not in the live API path. |
| `nlp/test_devanagari_vocabulary_matching.py` | Offline NLP test/check: Test devanagari vocabulary matching; research-only, not in the live API path. |
| `nlp/test_english_unconscious_vocabulary.py` | Offline NLP test/check: Test english unconscious vocabulary; research-only, not in the live API path. |
| `nlp/test_loss_of_consciousness_detector.py` | Offline NLP test/check: Test loss of consciousness detector; research-only, not in the live API path. |
| `nlp/test_loss_of_consciousness_mixed_context.py` | Offline NLP test/check: Test loss of consciousness mixed context; research-only, not in the live API path. |
| `nlp/test_loss_of_consciousness_patterns.py` | Offline NLP test/check: Test loss of consciousness patterns; research-only, not in the live API path. |
| `nlp/test_reduced_responsiveness.py` | Offline NLP test/check: Test reduced responsiveness; research-only, not in the live API path. |
| `nlp/validate_altered_sensorium_annotations.py` | Offline manual-review/validation workflow: Validate altered sensorium annotations; checks candidate annotations or phrase evidence. |
| `nlp/validate_lethargy_detector.py` | Offline manual-review/validation workflow: Validate lethargy detector; checks candidate annotations or phrase evidence. |
### `models/`

| File | What it contains / how it is used |
|---|---|
| `models/4` | Empty, zero-byte file; no executable content or known runtime use. |
| `models/audit_bp_augmentation_baseline.py` | Offline model/data/safety audit: Audit blood pressure augmentation baseline; research-only, not loaded by the live API. |
| `models/audit_bp_experiment_outputs.py` | Offline model/data/safety audit: Audit blood pressure experiment outputs; research-only, not loaded by the live API. |
| `models/audit_final_test_usage.py` | Offline model/data/safety audit: Audit final test usage; research-only, not loaded by the live API. |
| `models/audit_three_way_partition_overlap.py` | Offline model/data/safety audit: Audit three way partition overlap; research-only, not loaded by the live API. |
| `models/audit_train_development_overlap.py` | Offline model/data/safety audit: Audit train development overlap; research-only, not loaded by the live API. |
| `models/build_bp_evidence_ledger.py` | Offline model evidence/report builder: Build blood pressure evidence ledger; research-only, not loaded by the live API. |
| `models/check_training_missingness.py` | Offline model/data/safety audit: Check training missingness; research-only, not loaded by the live API. |
| `models/clinical_label_consistency_audit.py` | Offline model training/evaluation experiment: Clinical label consistency audit; research-only, not loaded by the live API. |
| `models/find_joblib_saving_scripts.py` | Offline model artifact/source inspection utility: Find joblib saving scripts; research-only, not loaded by the live API. |
| `models/find_model_training_script.py` | Offline model artifact/source inspection utility: Find model training script; research-only, not loaded by the live API. |
| `models/find_original_xgboost_trainer.py` | Offline model artifact/source inspection utility: Find original XGBoost trainer; research-only, not loaded by the live API. |
| `models/find_rf_training_script.py` | Offline model artifact/source inspection utility: Find red flag training script; research-only, not loaded by the live API. |
| `models/find_xgboost_evaluation.py` | Offline model artifact/source inspection utility: Find XGBoost evaluation; research-only, not loaded by the live API. |
| `models/gboost_bp_emergency_threshold_safety_analysis.py` | Offline XGBoost/vital-data research analysis: Gboost blood pressure emergency threshold safety analysis; does not serve live predictions. |
| `models/generate_bp_robustness_report.py` | Offline model evidence/report builder: Generate blood pressure robustness report; research-only, not loaded by the live API. |
| `models/inspect_bp_evidence_ledger.py` | Offline model artifact/source inspection utility: Inspect blood pressure evidence ledger; research-only, not loaded by the live API. |
| `models/inspect_emergency_target_columns.py` | Offline model artifact/source inspection utility: Inspect emergency target columns; research-only, not loaded by the live API. |
| `models/inspect_near_duplicate_label_differences.py` | Offline model artifact/source inspection utility: Inspect near duplicate label differences; research-only, not loaded by the live API. |
| `models/inspect_xgboost_fitted_pipeline.py` | Offline model artifact/source inspection utility: Inspect XGBoost fitted pipeline; research-only, not loaded by the live API. |
| `models/inspect_xgboost_model.py` | Offline model artifact/source inspection utility: Inspect XGBoost model; research-only, not loaded by the live API. |
| `models/inspect_xgboost_preprocessor.py` | Offline model artifact/source inspection utility: Inspect XGBoost preprocessor; research-only, not loaded by the live API. |
| `models/inspect_xgboost_transformed_dimensions.py` | Offline model artifact/source inspection utility: Inspect XGBoost transformed dimensions; research-only, not loaded by the live API. |
| `models/inspect_xgboost_transformed_feature_names.py` | Offline model artifact/source inspection utility: Inspect XGBoost transformed feature names; research-only, not loaded by the live API. |
| `models/missingness_mechanism_audit.py` | Offline XGBoost/vital-data research analysis: Missingness mechanism audit; does not serve live predictions. |
| `models/missingness_only_baseline.py` | Offline XGBoost/vital-data research analysis: Missingness only baseline; does not serve live predictions. |
| `models/near_duplicate_complaint_audit.py` | Offline XGBoost/vital-data research analysis: Near duplicate complaint audit; does not serve live predictions. |
| `models/verify_bp_robustness_report.py` | Offline model/data/safety audit: Verify blood pressure robustness report; research-only, not loaded by the live API. |
| `models/vital_sign_data_validity_audit.py` | Offline XGBoost/vital-data research analysis: Vital sign data validity audit; does not serve live predictions. |
| `models/xgboost_artificial_bp_missingness_stress_test.py` | Offline XGBoost/vital-data research analysis: XGBoost artificial blood pressure missingness stress test; does not serve live predictions. |
| `models/xgboost_bp_augmentation_calibration_audit.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure augmentation calibration audit; does not serve live predictions. |
| `models/xgboost_bp_augmentation_reliability_plots.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure augmentation reliability plots; does not serve live predictions. |
| `models/xgboost_bp_augmentation_repeated_safety_validation.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure augmentation repeated safety validation; does not serve live predictions. |
| `models/xgboost_bp_augmentation_safety_transition_audit.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure augmentation safety transition audit; does not serve live predictions. |
| `models/xgboost_bp_augmentation_training_seed_validation.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure augmentation training seed validation; does not serve live predictions. |
| `models/xgboost_bp_augmentation_transition_audit.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure augmentation transition audit; does not serve live predictions. |
| `models/xgboost_bp_confidence_abstention_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure confidence abstention analysis; does not serve live predictions. |
| `models/xgboost_bp_confidence_abstention_uncertainty.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure confidence abstention uncertainty; does not serve live predictions. |
| `models/xgboost_bp_consolidated_statistical_summary.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure consolidated statistical summary; does not serve live predictions. |
| `models/xgboost_bp_emergency_calibration_repeated_validation.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure emergency calibration repeated validation; does not serve live predictions. |
| `models/xgboost_bp_emergency_posthoc_calibration.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure emergency posthoc calibration; does not serve live predictions. |
| `models/xgboost_bp_emergency_probability_alert_audit.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure emergency probability alert audit; does not serve live predictions. |
| `models/xgboost_bp_extended_research_report.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure extended research report; does not serve live predictions. |
| `models/xgboost_bp_high_confidence_error_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure high confidence error analysis; does not serve live predictions. |
| `models/xgboost_bp_invalid_confidence_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure invalid confidence analysis; does not serve live predictions. |
| `models/xgboost_bp_invalid_confidence_statistical_test.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure invalid confidence statistical test; does not serve live predictions. |
| `models/xgboost_bp_inversion_leave_one_out.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure inversion leave one out; does not serve live predictions. |
| `models/xgboost_bp_inversion_severity_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure inversion severity analysis; does not serve live predictions. |
| `models/xgboost_bp_inversion_statistical_test.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure inversion statistical test; does not serve live predictions. |
| `models/xgboost_bp_level1_cohort_comparison.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure level1 cohort comparison; does not serve live predictions. |
| `models/xgboost_bp_level2_cohort_comparison.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure level2 cohort comparison; does not serve live predictions. |
| `models/xgboost_bp_level2_subgroup_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure level2 subgroup analysis; does not serve live predictions. |
| `models/xgboost_bp_level3_cohort_comparison.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure level3 cohort comparison; does not serve live predictions. |
| `models/xgboost_bp_level4_fisher_test.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure level4 fisher test; does not serve live predictions. |
| `models/xgboost_bp_missingness_repeated_seed_validation.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure missingness repeated seed validation; does not serve live predictions. |
| `models/xgboost_bp_missingness_safety_policy_audit.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure missingness safety policy audit; does not serve live predictions. |
| `models/xgboost_bp_missingness_uncertainty_audit.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure missingness uncertainty audit; does not serve live predictions. |
| `models/xgboost_bp_prediction_transition_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure prediction transition analysis; does not serve live predictions. |
| `models/xgboost_bp_reliability_bin_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure reliability bin analysis; does not serve live predictions. |
| `models/xgboost_bp_report_consistency_check.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure report consistency check; does not serve live predictions. |
| `models/xgboost_bp_report_input_inspection.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure report input inspection; does not serve live predictions. |
| `models/xgboost_bp_selective_risk_coverage.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure selective risk coverage; does not serve live predictions. |
| `models/xgboost_bp_training_augmentation.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure training augmentation; does not serve live predictions. |
| `models/xgboost_bp_undertriage_transition_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure undertriage transition analysis; does not serve live predictions. |
| `models/xgboost_bp_validity_confidence_intervals.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure validity confidence intervals; does not serve live predictions. |
| `models/xgboost_bp_validity_subgroup_evaluation.py` | Offline XGBoost/vital-data research analysis: XGBoost blood pressure validity subgroup evaluation; does not serve live predictions. |
| `models/xgboost_bp_validity_subgroup_evaluation.py.bak` | Backup copy of an offline model subgroup evaluation script; not imported by the application. |
| `models/xgboost_invalid_bp_level4_error_analysis.py` | Offline XGBoost/vital-data research analysis: XGBoost invalid blood pressure level4 error analysis; does not serve live predictions. |
| `models/xgboost_missing_vital_imputation_sensitivity.py` | Offline XGBoost/vital-data research analysis: XGBoost missing vital imputation sensitivity; does not serve live predictions. |
| `models/xgboost_natural_bp_missingness_evaluation.py` | Offline XGBoost/vital-data research analysis: XGBoost natural blood pressure missingness evaluation; does not serve live predictions. |
| `models/xgboost_vital_quality_class_distribution.py` | Offline XGBoost/vital-data research analysis: XGBoost vital quality class distribution; does not serve live predictions. |
| `models/xgboost_vital_sign_quality_performance.py` | Offline XGBoost/vital-data research analysis: XGBoost vital sign quality performance; does not serve live predictions. |
### `preprocessing/`

| File | What it contains / how it is used |
|---|---|
| `preprocessing/negation_temporality_analysis.py` | Offline text preprocessing experiment/analysis: Negation temporality analysis; not imported by the live engine. |
| `preprocessing/normalization_keyword_test.py` | Offline text preprocessing experiment/analysis: Normalization keyword test; not imported by the live engine. |
| `preprocessing/repeated_character_experiment.py` | Offline text preprocessing experiment/analysis: Repeated character experiment; not imported by the live engine. |
| `preprocessing/reports/fever_negation_candidates_v2.csv` | Generated offline report table: Fever negation candidates version 2. Columns include: visit_id, complaint, symptom, matched_phrase, negation_candidate, candidate_status. |
| `preprocessing/reports/fever_negation_remaining_v2.csv` | Generated offline report table: Fever negation remaining version 2. Columns include: visit_id, complaint, symptom, matched_phrase, negation_candidate, candidate_status. |
| `preprocessing/reports/negation_temporality_examples.csv` | Generated offline report table: Negation temporality examples. Columns include: visit_id, chief_complaint_original, complaint_normalized, complaint_reduced_repeats, text_changed, complaint, negation_patterns, past_patterns. |
| `preprocessing/reports/normalization_keyword_comparison.csv` | Generated offline report table: Normalization keyword comparison. Columns include: visit_id, chief_complaint_original, complaint_normalized, complaint_reduced_repeats, text_changed, matches_before, matches_after, match_difference. |
| `preprocessing/reports/normalized_complaints_preview.csv` | Generated offline report table: Normalized complaints preview. Columns include: visit_id, chief_complaint_original, complaint_normalized. |
| `preprocessing/reports/repeated_character_examples.csv` | Generated offline report table: Repeated character examples. Columns include: visit_id, complaint_normalized, character_count, word_count. |
| `preprocessing/reports/repeated_character_experiment.csv` | Generated offline report table: Repeated character experiment. Columns include: visit_id, chief_complaint_original, complaint_normalized, complaint_reduced_repeats, text_changed. |
| `preprocessing/reports/short_complaint_examples.csv` | Generated offline report table: Short complaint examples. Columns include: visit_id, complaint_normalized, word_count. |
| `preprocessing/reports/symptom_coverage_summary.csv` | Generated offline report table: Symptom coverage summary. Columns include: symptom, detected_mentions, unique_visits, possible_negations. |
| `preprocessing/reports/symptom_coverage_summary_v2.csv` | Generated offline report table: Symptom coverage summary version 2. Columns include: symptom, detected_mentions, unique_visits, possible_negations. |
| `preprocessing/reports/symptom_scope_experiment.csv` | Generated offline report table: Symptom scope experiment. Columns include: visit_id, complaint, symptom, matched_phrase, negation_candidate, candidate_status. |
| `preprocessing/reports/symptom_scope_experiment_v2.csv` | Generated offline report table: Symptom scope experiment version 2. Columns include: visit_id, complaint, symptom, matched_phrase, negation_candidate, candidate_status. |
| `preprocessing/symptom_scope_experiment.py` | Offline text preprocessing experiment/analysis: Symptom scope experiment; not imported by the live engine. |
| `preprocessing/symptom_scope_experiment_v2.p` | Empty serialized artifact; not imported by the live service. |
| `preprocessing/symptom_scope_experiment_v2.py` | Offline text preprocessing experiment/analysis: Symptom scope experiment version 2; not imported by the live engine. |
| `preprocessing/text_normalization.py` | Reusable text normalization utilities for experiments; live engine currently uses its own rule matching. |
| `preprocessing/text_quality_analysis.py` | Offline text preprocessing experiment/analysis: Text quality analysis; not imported by the live engine. |
### `evaluation/`

| File | What it contains / how it is used |
|---|---|
| `evaluation/baseline_error_analysis.py` | Offline breakdown of errors in baseline predictions. |
| `evaluation/baseline_error_reports/analysis_summary.json` | Generated offline audit/evaluation result: Analysis summary; used by research/reporting, not the prediction engine. |
| `evaluation/baseline_error_reports/department_errors.csv` | Synthetic dataset/submission table: Department errors. Columns: department_true, department_pred, error_count. |
| `evaluation/baseline_error_reports/emergency_vital_comparison.csv` | Synthetic dataset/submission table: Emergency vital comparison. Columns: vital, missed_emergency_count, missed_emergency_median, caught_emergency_count, caught_emergency_median. |
| `evaluation/baseline_error_reports/missed_emergencies.csv` | Synthetic dataset/submission table: Missed emergencies. Columns: visit_id, arrival_ts, age_years, age_months, sex, pregnant, arrival_mode, bp_systolic. |
| `evaluation/baseline_error_reports/missed_red_flag_cases.csv` | Synthetic dataset/submission table: Missed red flag cases. Columns: visit_id, missed_red_flag, true_triage_level, predicted_triage_level, chief_complaint, age_years, age_months, bp_systolic. |
| `evaluation/baseline_error_reports/red_flag_error_analysis.csv` | Synthetic dataset/submission table: Red flag error analysis. Columns: red_flag, true_positive, false_positive, false_negative, precision, recall, f1. |
| `evaluation/baseline_error_reports/unassessable_not_abstained.csv` | Synthetic dataset/submission table: Unassessable not abstained. Columns: visit_id, arrival_ts, age_years, age_months, sex, pregnant, arrival_mode, bp_systolic. |
| `evaluation/baseline_train_predictions.csv` | Synthetic dataset/submission table: Baseline train predictions. Columns: visit_id, triage_level, department, red_flags, confidence. |
| `evaluation/baseline_train_score.json` | Generated offline audit/evaluation result: Baseline train score; used by research/reporting, not the prediction engine. |
| `evaluation/live_engine_holdout_score.json` | Generated offline audit/evaluation result: Live engine holdout score; used by research/reporting, not the prediction engine. |
| `evaluation/submission_format_check.json` | Generated offline audit/evaluation result: Submission format check; used by research/reporting, not the prediction engine. |
| `evaluation/symptom_association_reports/symptom_emergency_association.csv` | Synthetic dataset/submission table: Symptom emergency association. Columns: symptom, detected_visits, emergency_visits_detected, emergency_rate_detected_pct, not_detected_visits, emergency_visits_not_detected, emergency_rate_not_detected_pct, rate_difference_percentage_points. |
| `evaluation/symptom_association_reports/symptom_negation_summary.csv` | Synthetic dataset/submission table: Symptom negation summary. Columns: symptom, detected_mentions, possible_negation_mentions. |
| `evaluation/symptom_association_reports/symptom_triage_distribution.csv` | Synthetic dataset/submission table: Symptom triage distribution. Columns: symptom, triage_level, visit_count, percentage. |
| `evaluation/symptom_emergency_association.py` | Offline analysis of symptom terms against emergency/triage labels. |
| `evaluation/wait_reduction_report.json` | Generated offline audit/evaluation result: Wait reduction report; used by research/reporting, not the prediction engine. |
### `data_audit/`

| File | What it contains / how it is used |
|---|---|
| `data_audit/dataset_audit.py` | Offline data-quality, feature, labels, red-flag and temporal audit generator. |
| `data_audit/reports/dataset_summary.json` | Generated offline audit/evaluation result: Dataset summary; used by research/reporting, not the prediction engine. |
| `data_audit/reports/labels_missingness.csv` | Generated offline report table: Labels missingness. Columns include: column, missing_count, missing_percentage. |
| `data_audit/reports/red_flag_distribution.csv` | Generated offline report table: Red flag distribution. Columns include: red_flag, count. |
| `data_audit/reports/test_missingness.csv` | Generated offline report table: Test missingness. Columns include: column, missing_count, missing_percentage. |
| `data_audit/reports/training_missingness.csv` | Generated offline report table: Training missingness. Columns include: column, missing_count, missing_percentage. |
| `data_audit/reports/triage_distribution.csv` | Generated offline report table: Triage distribution. Columns include: triage_level, count, percentage. |
### `safety/`

| File | What it contains / how it is used |
|---|---|
| `safety/estimate_wait_reduction.py` | Synthetic queue simulation comparing first-come-first-served and priority ordering. |

## Limitations and notes

- This is an academic demonstration, not clinically validated and not a replacement for qualified clinical staff.
- The active backend uses deterministic rules and keyword matching; it does not load an XGBoost or generative AI model. Confidence is not calibrated.
- Conversation prompts are automated only in English, Hindi, and Hinglish. Other listed language choices create a nurse/interpreter referral.
- Assessment-session tokens are temporary capabilities, not patient authentication; they supplement implemented OIDC role authorization and patient ownership checks.
- Browser speech depends on support and locally installed language packs; recognized transcripts require patient confirmation before submission.
- Nurse alerts are in-app notifications, not SMS, paging, or a guaranteed alarm channel.
- Research files document experiments and audits; their presence does not mean an experiment is active in production.
