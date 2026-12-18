# MedQ Multilingual NLP, Dataset and Safety Integration Audit

**Status:** Audit and limited fail-safe improvement completed. Full Telugu NLP, HC-01 model training, and live browser/provider verification remain blocked by missing validated language data, an identifiable HC-01 dataset specification, and a configured OIDC provider.  
**Scope note:** The initial attachment ended during Phase 7 at “English symptom”. The user subsequently supplied the remaining nine Phase 7 workflow cases; those cases are included in the verification results below.

## Executive summary

The live `/predict` path is a deterministic rule engine with a large phrase lexicon, negation/context checks, and vital-sign overrides. It does not load any trained model artifact or run a standalone NLP model. The frontend sends the original complaint text and selected language to the API; native Telugu is not translated or matched by the current rule lexicon. A small number of Romanised Telugu phrases are present in existing rules, but there is no reliable language detection or broad Telugu vocabulary.

I added a conservative backend fail-safe. Native Telugu script, selected unsupported languages, and several Romanised Telugu markers that already occur in the rule lexicon now return `ABSTAIN` and generate a persistent nurse-review alert unless an existing deterministic Level 1/2 finding already requires emergency escalation. The returned assessment separates original text, normalized text, declared language, detected script, extracted red-flag concepts, and uncertainty. This is human handoff behavior, not Telugu language support.

No HC-01 dataset could be identified by name or specification. The repository contains data described by its audit script and primer as H1 data, alongside a separate `final_experiment` dataset and artifacts/scripts that reference `E:\zenith`. They were not treated as the requested HC-01 dataset and were not used to train a model. There are no checked-in trained model binaries in the workspace. Dataset-driven triage is therefore not implemented in the inference API.

## Input-to-alert trace

1. **Frontend intake:** `Triage` in `application/src/App.jsx` keeps `chief_complaint` as entered and includes it plus the selected `language` in the `/predict` payload. The UI language selector includes Telugu. `ConversationalTriage.jsx` offers English, Hindi, Hinglish, Bengali, Tamil, Telugu, Marathi, and other/interpreter; only English, Hindi, and Hinglish start automated questions.
2. **API:** `services/api.js` posts the payload through Axios to `/predict`, adds the active OIDC access token when configured, and supplies a UUID `Idempotency-Key`. Authentication remains fail closed. Backend tests use temporary SQLite databases and mocked/synthetic identity only.
3. **NLP and rules:** `main.py` calls `assess_payload(payload)`. `triage_engine.py` applies NFKC normalization, case folding, punctuation/whitespace normalization, phrase matching, English-focused negation and temporal context rules, red-flag logic, then vital-sign/acuity rules. Unicode normalization retains Telugu code points; it does not transliterate or translate them. The prior engine had no Telugu-script terms, so a Telugu complaint could fall through to a routine level.
4. **Safety and alerts:** Existing red flags and critical vital rules run before the new unsupported-language fallback. A lower-acuity unsupported-language result becomes `ABSTAIN`; `prediction_alert_details` assigns `review`, `record_prediction_alert` persists it, and the response includes it. Emergency-level findings remain emergency. The alert keeps the original complaint, reason, language, linked/unlinked state, and associated assessment ID.
5. **Frontend response:** `Triage` displays ABSTAIN as requiring nurse review, includes the assessment ID for unlinked results, and calls the alert refresh path. The queue retrieves active alerts for authorized staff. No live OIDC login or actual browser journey was run.

## Language support audit

| Input type | Existing runtime behavior | Current safety behavior / evidence |
|---|---|---|
| English | Phrase/rule matching with normalization and limited context handling. | Existing backend red-flag tests cover 30 code categories with positive/negative fixtures; this is not broad clinical NLP validation. |
| Hindi (Devanagari) | Some phrases and contextual terms are present. No tokenizer or general Hindi model. | Limited synthetic fixture coverage; no language-wise precision/recall study. |
| Hinglish/Romanized Hindi | Numerous selected phrases are present; normalization does not correct arbitrary spelling or transliterate. | Existing tests exercise selected phrases and context cases. |
| Native Telugu | Previously not matched by vocabulary; no translation/transliteration. | Now explicitly routed to human review unless a deterministic emergency finding already applies. Original text is preserved. |
| Romanized Telugu | A small existing set of terms appears in the rules; coverage is not systematic and there is no reliable language detector. | Declared Telugu and selected known markers route to review unless an emergency signal applies. Unknown spellings may still evade the marker detector; this does not qualify as support. |
| Telugu-English / Hindi-English code-switching | No general code-switch detection; text is passed whole into the phrase rules. | Selected language can trigger fail-safe routing. If the declared language is absent or wrong, interpretation remains uncertain. |
| Other scripts/languages | Automated conversation already refuses several unsupported languages and creates a review session. The structured triage endpoint previously allowed keyword fallthrough. | Structured triage now routes declared unsupported languages and selected unsupported scripts to review. It is not a complete language detector. |

### Normalization and context limits

- `_normalize_text` uses Unicode NFKC, `casefold`, punctuation removal, and whitespace collapse. It preserves the original string separately in the new `language_processing.original_text` field.
- Runtime has no transliteration engine, morphological analyzer, typo correction, fuzzy matching, or general token-level concept extractor. Some offline preprocessing experiments are not imported by the API.
- Negation/context matching is a phrase-rule mechanism. The negation regex is primarily English; it does not provide broad multilingual scope resolution. Existing regression tests include selected Hindi/Hinglish phrases and historical/current examples.
- The same detected red-flag concepts are collected as a set and returned in sorted order, avoiding duplicate code counts. No symptom-count-based model is used.
- Confidence remains `null`; no confidence score is invented. The new `language_processing` block reports `interpretation_status`, `uncertainty_reason`, and `confidence: null`.

### NLP evaluation results and limits

No medically reviewed Telugu/romanized Telugu dataset is present. I did not create or score invented translations, and did not call an external translation service. The repo's existing tests provide 30 positive/negative red-flag fixture pairs and emergency escalation assertions, plus selected context cases; they are synthetic tests, not a representative multilingual evaluation set. Exact-match coverage, normalized-match coverage, extraction precision/recall, false-positive/negative rates, negation accuracy, and temporal accuracy by language were **not measured**. Telugu script and Romanised Telugu performance must be reported as **unmeasured**, not zero error or validated support.

Concepts without broad, reviewed Telugu support include the full set of HC-01/H1 red flags and ordinary symptom vocabulary. In particular, the handful of Romanized strings in `triage_engine.py` do not establish support for respiratory distress, bleeding, poisoning intent, self-harm context, chest pain, and other concepts across spelling variants or code-switching.

## HC-01 dataset and model audit

No file, manifest, README, or code reference identified a verified HC-01 dataset. Present datasets include:

| File | Observed dimensions / structure | Assessment |
|---|---|---|
| `data/intake_train.csv` | 21,455 rows × 15 features | H1 audit script calls these “official H1 datasets”; not identified as HC-01. |
| `data/train_labels.csv` | 21,455 rows × 6 columns (`visit_id`, triage, department, emergency, red flags, assessable) | IDs align one-to-one with intake train; no duplicate IDs. 20,669 red-flag cells are blank. Primer describes how labels were generated but the blank-field encoding is not explicitly specified as a missing-value sentinel. Do not blindly recode blanks as negative. |
| `data/intake_test.csv` | 8,872 rows × 15 features, no labels in this file | No ID overlap with intake train in the inspected files. Its intended use and label availability were not established as HC-01. |
| `data/red_flag_codes.csv` | 30 code/definition rows | Reference definitions for the H1-labelled project, not proof of HC-01 provenance. |
| `data/final_experiment/final_train.csv` and `final_test.csv` | 48,000 × 67 and 16,000 × 67 | Separate experimental data. Not used. Several fields include labels, post-assessment/outcome fields, and derived NEWS2/physiology fields that need leakage review before training. |

The 21,455 H1 labels have triage counts: Level 1 = 89, Level 2 = 766, Level 3 = 3,959, Level 4 = 9,677, Level 5 = 6,964; 855 `true_emergency` records; 413 marked unassessable. These describe H1 files only and are not HC-01 performance results. `arrival_ts` parses for all inspected H1 training rows, spanning 2026-08-03 through 2026-08-29. The H1 primer says labels were generated from synthetic hidden states and explicitly says it is a teaching rubric, not a clinical guideline.

No model files with `.joblib`, `.pkl`, `.onnx`, `.pt`, `.h5`, or `.sav` extensions were found. The active API imports `assess_payload` from `triage_engine.py`; it emits deterministic rules and `confidence: null`. Dataset-driven models are not integrated. Because HC-01 provenance, label semantics, and feature definitions are unavailable, no model or split was created. No Zenithed/`E:\zenith` data or model artifacts were used.

Consequently, no model accuracy, macro F1, per-class recall, confusion matrix, emergency false-negative count, under/over-triage, department performance, red-flag precision/recall, or rare-class support is claimed for HC-01.

## Red flags, safety, and nurse handoff

The H1 reference file lists 30 red-flag codes. The existing red-flag test table covers each code with positive and negative fixtures and checks that detected flags reach Level 1/2. Existing coverage includes severe breathing difficulty, altered sensorium, bleeding, poisoning, self-harm, seizures, pregnancy-related concerns, trauma, and additional conditions. This establishes regression behavior for those fixtures only.

Findings and limitations:

- `assess_payload` applies deterministic emergency overrides and any detected red flag becomes Level 1/2. `prediction_alert_details` persists levels 1/2 or red-flag cases as emergency alerts; ABSTAIN and uncertain data generate review alerts.
- The structured assessment alert preserves the original complaint (up to the alert input limit), language, assessment ID, urgency, reason, timestamp, acknowledgement timestamp, and patient link. The saved patient assessment additionally retains the assessment payload, vitals, red flags, and assessment output when linked.
- An unlinked alert does not store the full vital-sign set, invalid/missing measurement details, triage recommendation, and all red-flag fields as dedicated alert columns. General immutable create/escalate/acknowledge/resolution audit events and resolution reasons are not implemented. Acknowledgement sets a timestamp and removes the alert from the active list; it is not described as clinical clearance.
- Linking an alert to an existing patient is audited with actor subject, role, source, old/new patient IDs, and time. Active urgency is preserved at the highest severity when merging/updating.
- Alert visibility is an in-app authorized nurse/staff queue; it is not paging, SMS, or guaranteed real-time delivery. No live nurse acknowledgement/escalation/resolution journey was executed.
- The poisoning rules detect selected exposures and escalate. Self-harm intent is not reliably distinguished from historical discussion across languages. One existing rule infers `RF_SUICIDAL` after poisoning plus a household argument; that inference should be clinically reviewed because an argument alone does not establish intent. The system does not provide the requested supportive, tailored self-harm or poisoning dialogue.
- No independently learned red-flag model exists. For HC-01 labels that cannot be established, the current deterministic policy remains the only runtime mechanism; it must not be presented as learned behavior.

## Changes made

- `FULL_CODE/backend/triage_engine.py`: Added conservative language-review detection for unsupported declared languages, native Telugu script, selected other unsupported scripts, and a short set of Romanised Telugu markers already present in the lexicon. Preserved deterministic Level 1/2 findings. Lower-acuity interpretations fail to ABSTAIN for nurse/interpreter review. Added structured `language_processing` response metadata: original text, declared language, detected script, normalized text, extracted red-flag concepts, null confidence, interpretation status, and uncertainty reason.
- `FULL_CODE/backend/test_triage_engine.py`: Added tests for native Telugu fail-safe, critical-vital precedence, and selected Romanised Telugu marker routing.
- `FULL_CODE/backend/test_nurse_alerts.py`: Added API-path coverage for Telugu fallback, preservation of a recognized Romanised Telugu emergency indicator, mixed Telugu-English red-flag detection, unsupported declared languages, English negation, same-key retry idempotency, original complaint preservation, and persistent unlinked review alerts.
- `FULL_CODE/backend/test_conversational_sessions.py`: Added a language-context test confirming Telugu session requests remain `nurse_review` and a retry cannot silently change the language under the same request ID.

This change does not translate text or add Telugu clinical concepts. It can miss romanized or code-switched Telugu that uses none of the selected markers; provider-selected language should be supplied accurately. Existing OIDC and role checks were not changed.

## Verification executed

- `python3 -m unittest discover -s . -p 'test_*.py'` from `FULL_CODE/backend`: **92 tests passed**. This includes all nine supplied Phase 7 cases, the new unit/API fallback checks, and existing synthetic workflow, red-flag, alert, and OIDC tests. Tests use synthetic data and mocked authentication where relevant.
- `npm run build` from `FULL_CODE/application`: **passed**. No frontend code changed in this phase.
- Dataset inspection used read-only Pandas loading of H1 intake/label/test, red-flag code, department, and separate experiment CSVs. It did not modify datasets or train models.
- No production database was accessed. No model artifacts were written. No real browser or identity provider was available/configured, so actual browser-to-backend OIDC/CORS and live authorization were not verified.

### Phase 7 workflow cases

| Case | Verification result |
|---|---|
| Native Telugu, no recognized emergency finding | Pass: `/predict` returns ABSTAIN and a review alert. |
| Telugu plus existing critical emergency finding | Pass: recognized Romanised `spruha ledu` remains RF_ALTERED_SENSORIUM/Level 2; a critical-vital precedence case also remains Level 1. |
| Telugu-English mixture with recognized red flags | Pass: English chest-pain and respiratory red flags remain present and create an emergency alert. |
| Unsupported declared language with ordinary complaint | Pass: ABSTAIN and review alert. |
| Unsupported declared language with a Level 1/2 vital finding | Pass: emergency level and alert remain. |
| English complaint with negated emergency terms | Pass: tested chest-pain and breathing negations produce no flags or alert. |
| Telugu fallback retried with same `Idempotency-Key` | Pass: same alert ID is returned and only one alert remains. |
| Telugu fallback without a registered patient | Pass: alert persists with `association_status=unlinked`, no patient ID, and original complaint. |
| Language change during conversation | Pass for safe preservation/routing: UI locks language after messages begin; backend preserves unsupported `te` as nurse review and rejects a changed-language retry for the same request ID with 409. No browser interaction was run. |

## Remaining blocked work

- Obtain an identifiable, licensed, verified HC-01 dataset and its data dictionary, label/missingness semantics, red-flag definitions, temporal split guidance, and provenance before training or measuring performance.
- Obtain medically reviewed Telugu script and Romanised Telugu phrases, including code-switching and spelling variants, with annotations for concept, polarity, subject, time, ambiguity, and language. Then build an evaluation set and report language-wise extraction metrics. Until that exists, native Telugu and uncertain romanized input route to human review.
- Review and validate multilingual suicide/self-harm, poisoning, and other emergency intent/context logic with qualified clinical reviewers; avoid inferring self-harm intent from context alone. Add supportively worded escalation UI and make urgent cases interrupt questions.
- Expand alerts to preserve vital signs, missing/invalid measurements, structured red flags, triage recommendation, and immutable lifecycle audit (create, update/escalate, acknowledge, resolve with reason), and verify alert behavior end to end.
- Configure a real OIDC provider and browser environment to execute the complete role and workflow matrix. Existing backend synthetic tests do not establish live login or browser integration.
- The user supplied Phase 7 cases are verified by backend tests. A live browser interaction is still needed to verify the rendered UI language lock and end-to-end request behavior.
