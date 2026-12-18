# MedQ Telugu NLP Evaluation and Development

**Run date:** 2026-12-18  
**Result:** Safety fallback verified; a small development corpus and evaluator were added. Runtime gains are limited to identifying a few existing provisional Romanised Telugu markers for nurse review. No Telugu phrase is newly accepted as a clinically validated triage finding. Native Telugu symptom recognition remains unmeasured because no native-script clinical examples are available in the workspace.

## Executive summary

MedQ's production symptom pipeline is a deterministic phrase and safety-rule engine in `backend/triage_engine.py`. It uses Unicode NFKC normalization, case folding, punctuation removal, whitespace collapsing, phrase matching, limited English-focused negation/temporal checks, and deterministic vital-sign and red-flag escalation. It does not use an ML NLP model, translator, transliteration engine, or general language detector.

The prior fail-safe remains intact. Native Telugu script and unsupported declared languages are routed to `ABSTAIN`/nurse review when no existing Level 1/2 finding applies. Existing emergency flags and critical vital overrides continue to take precedence. I extended only the fallback's Romanised Telugu uncertainty markers with terms already present in the repository's provisional annotations (`mattuga`, `appat nunchi`, `pillavaadiki`, and `jvaram`). These markers identify uncertainty and cause human review; they do not add new clinical concepts or change acuity.

The added corpus contains 163 rows. It includes regression fixtures, provisional annotation examples, unlabelled spelling candidates, mixed phrase probes, and a native Telugu placeholder. It has **zero scored native Telugu rows**. All reported scores are fixture diagnostics, not estimates of clinical language performance.

## Step 1: Safety fallback verification

The current backend tests and production build were run before the evaluation work began: **92 backend tests passed** and **the frontend build passed**. After extending the fallback markers and adding tests, verification completed with **95 backend tests passed** and **the frontend build passed**.

| Safety property | Evidence/result |
|---|---|
| Native Telugu detection | Telugu Unicode block detection routes ordinary complaints for review. Original text is retained in `language_processing.original_text`. |
| Unsupported language | Declared unsupported languages and selected unsupported scripts route to review. |
| Existing Level 1/2 findings | Preserved before the fallback. API tests verify Romanised Telugu `spruha ledu`, mixed Telugu-English chest pain/breathing red flags, and critical-vital cases remain emergency. |
| Critical vital overrides | Verified with Telugu/unsupported language and SpO₂ 84; Level 1 is preserved. Existing tests also cover invalid and missing measurements. |
| Mixed Telugu-English emergency indicator | Verified: English emergency phrases remain in `red_flags` and trigger the emergency alert despite the Telugu declaration. |
| Nurse alert persistence and visibility | `/predict` API tests verify review/emergency alerts are stored and returned by the active alert list. The unlinked alert retains the original complaint and assessment ID. |
| Idempotency | Repeating the same Telugu fallback request with the same UUID `Idempotency-Key` returns the same alert and leaves one active alert. Existing transaction and conflict tests remain passing. |
| Unlinked handling | Telugu fallback without a patient record produces a persistent alert with `association_status=unlinked`; it does not create a patient. |
| OIDC | No authentication or authorization code changed. Tests use the existing synthetic test setup; no live identity provider was configured. |

The tests exercise FastAPI endpoints using the test client. They do not constitute a real browser or live OIDC journey.

## Existing NLP resources and runtime use

### Resources that the API actually uses

- `backend/triage_engine.py` contains `RF_KEYWORDS`, specific red-flag phrase groups, vital thresholds, `_normalize_text`, `_has_current_phrase`, and `extract_red_flags`. `main.py` calls `assess_payload` from `/predict` and the patient-registration path.
- Runtime contains a few Romanised Telugu terms, including `spruha ledu`, `spruha tappindi`, `evarini gurthu pattatledu`, `paamu` variants, `jwaram` variants, and `kadupu noppi`. These appear in individual emergency or safety rules. Their presence is not broad Telugu support.
- Runtime does not transliterate Telugu script, tokenize Telugu morphology, infer Romanised language reliably, or use edit-distance/fuzzy spelling correction.

### Resources that are not runtime vocabularies

- `nlp/annotate_altered_sensorium.py` has 69 provisional manual altered-sensorium annotations. Four notes identify Romanised Telugu examples, including `spruha ledu`, `spruha tappindi`/recognition-loss context, and `mattuga undi`. The file calls these provisional linguistic annotations; they are not approved medical translations.
- `nlp/create_altered_sensorium_v2_annotation_dataset.py` labels Telugu phrases “Telugu - verify”. `build_altered_sensorium_vocabulary.py` generates candidates/review inputs. `create_altered_sensorium_vocabulary.py` only imports rows explicitly marked `APPROVE` from a review artifact; no approved runtime Telugu vocabulary artifact was found.
- Preprocessing normalizers and NLP spelling/annotation scripts under `FULL_CODE/preprocessing` and `FULL_CODE/nlp` are offline experiments. They are not imported by the API. Some explore repeated-character reduction, but there is no verified multilingual false-positive evaluation that would justify enabling it in live matching.
- No dedicated Telugu transliteration utility or validated automatic language detector was found.

### Normalization, negation, and time

The live normalizer applies NFKC, case folding, punctuation-to-space conversion, and whitespace collapse. It preserves Telugu code points but does not map them to Latin text or vice versa. The normalizer does not correct Romanised typos or repeated letters. Negation and temporal scope use hand-written phrase rules, mainly for English, with selected Hindi/Hinglish terms. They are not a general multilingual semantic parser.

The `/predict` path keeps language identification/fallback, phrase-based red-flag extraction, and triage decisions in separate functions and reports `original_text`, `declared_language`, `detected_script`, `normalized_text`, extracted red-flag concepts, uncertainty, and null confidence. A language-processing miss must not be interpreted as a negative symptom; uncertain inputs retain the nurse-review route.

## Evaluation corpus

The reproducible builder/evaluator is [evaluate_telugu_nlp.py](./evaluate_telugu_nlp.py). Its generated rows are in [medq_telugu_nlp_evaluation_corpus.csv](./medq_telugu_nlp_evaluation_corpus.csv); metrics are in [medq_telugu_nlp_evaluation_metrics.json](./medq_telugu_nlp_evaluation_metrics.json).

| Corpus source/type | Rows | Scored? |
|---|---:|---|
| Existing test red-flag positive/negative fixtures covering 30 codes | 60 | Yes, as regression fixtures only |
| Provisional altered-sensorium annotation source | 69 | 68; one ambiguous item excluded |
| Explicit negation, temporal, and Romanised Telugu context cases | 7 | Yes, as regression fixtures only |
| Mixed Telugu-English compositions made from existing runtime phrases | 2 | No; unverified robustness probes |
| Repeated-character complaint examples selected as likely Romanised Telugu candidates | 24 | No; no concept labels |
| Native Telugu symptom placeholder | 1 | No; no source utterance or reviewed translation available |
| **Total** | **163** | **135 scored** |

The four Telugu examples in the provisional annotation source are manually authored labels marked for verification. The 24 spelling candidates are unlabelled examples from an existing synthetic preprocessing report. The two mixed-script-language probes are compositions of already existing phrases and are explicitly not translations. No external translation service or new Telugu translation was used.

The corpus has no medically reviewed native Telugu symptom statement, so native Telugu exact-match, concept precision/recall, false-positive/negative rates, negation accuracy, and temporal accuracy are **N/A**. The placeholder row records that gap without inventing a phrase.

## Current NLP evaluation

The evaluator reports separate kinds of evidence to avoid treating test fixtures as clinical validation:

1. **Regression fixtures:** targeted red-flag extraction against the expected result in existing tests. These fixtures were authored to test the current implementation, so scores indicate regression consistency only.
2. **Provisional annotation diagnostic:** existing manual altered-sensorium annotations marked “verify”. These diagnose misses but are too small and unverified to be performance estimates.
3. **Base lexicon exact/normalized coverage:** whether a phrase from `RF_KEYWORDS[target_code]` occurs literally in the complaint, then whether it occurs after the live NFKC/casefold/punctuation/whitespace normalization. This is dictionary coverage, not semantic extraction accuracy.

### Regression fixture metrics

| Group | n | TP | TN | FP | FN | Precision | Recall | FPR | FNR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| English fixtures | 64 | 31 | 33 | 0 | 0 | 100% | 100% | 0% | 0% |
| Romanised Telugu fixtures | 3 | 2 | 1 | 0 | 0 | 100% | 100% | 0% | 0% |

These are a small, deliberately asserted developer test set; do not generalize these scores. Hindi and code-switch fixtures are present in the broader corpus/provisional diagnostic, but no independent labeled Hindi or mixed-language test set is available.

### Provisional annotation diagnostics

| Group | n | Matched positive annotations | Missed positive annotations | Diagnostic recall |
|---|---:|---:|---:|---:|
| Romanised Telugu | 4 | 3 | 1 | 75% |
| Devanagari/Hindi | 4 | 3 | 1 | 75% |
| Romanised Hindi | 20 | 16 | 4 | 80% |
| Hindi-English mixed | 3 | 3 | 0 | 100% |

The Romanised Telugu miss is the provisional `mattuga undi` drowsiness example. It did not become a recognized red flag; with the new marker it is routed for nurse review even when the language field is missing or incorrectly says English. There are no meaningful false-positive-rate estimates from these positive-heavy annotations. These are development diagnostics only, not validated performance metrics.

### Exact and normalized lexicon coverage

| Group | Positive annotated rows | Exact base-lexicon phrase match | Match after NFKC/casefold/punctuation normalization |
|---|---:|---:|---:|
| Romanised Telugu | 4 | 3/4 (75%) | 3/4 (75%) |
| Devanagari/Hindi | 4 | 1/4 (25%) | 3/4 (75%) |
| Romanised Hindi | 20 | 16/20 (80%) | 16/20 (80%) |
| Hindi-English mixed | 3 | 3/3 (100%) | 3/3 (100%) |
| English | 34 | 18/34 (53%) | 18/34 (53%) |
| Native Telugu | 0 | N/A | N/A |

These numbers compare only the base `RF_KEYWORDS` phrase list with provisional annotation complaints. The runtime has additional conditional phrase lists, so these are not total engine coverage. The small denominator and provisional labels limit interpretation.

### Negation and temporality

The seven selected context fixtures include two negated emergency phrases, one negative poisoning statement, a resolved historical chest-pain case, a historical event followed by a current symptom, and two Romanised Telugu emergency statements. All seven targeted assertions pass in this corpus. This does not establish multilingual negation or temporal accuracy generally; there are no reviewed Telugu negation/history examples.

## Incremental changes

- Centralized the fallback's Romanised Telugu markers in `triage_engine.TELUGU_ROMAN_MARKERS` and reused the same constant in the evaluator; no duplicate runtime dictionary or parallel production pipeline was added.
- Added `mattuga`, `appat nunchi`, `pillavaadiki`, and `jvaram` as conservative uncertainty markers, based on existing provisional source phrases. They cause human review only. They do not set red flags, trigger an acuity level, or claim a translation.
- Added tests for missing language declaration and an incorrect English declaration with a provisional Telugu phrase. Both safely route to review.
- Added a corpus builder/evaluator and generated CSV/JSON artifacts. No external translator, trained model, or new medical vocabulary was added.
- Original patient text continues through the API and is stored with any alert. Existing emergency findings and vital overrides are unchanged.

## Integration and regression tests

- `python3 -m unittest discover -s . -p 'test_*.py'` from `FULL_CODE/backend`: **95 tests passed**. Tests include native Telugu fallback, selected Romanised Telugu emergency terms, mixed Telugu-English red flags, unsupported/missing/incorrect language declarations, English negation, historical/current context, missing/invalid vitals, idempotent retries, unlinked alert persistence, and conversation-language immutability. Authentication remains synthetic/mocked in tests.
- `python3 FULL_CODE/evaluation/evaluate_telugu_nlp.py`: completed; generated the 163-row corpus and metrics JSON described above.
- `npm run build` from `FULL_CODE/application`: **passed**.
- No browser automation or live OIDC provider was used. The work did not access or modify the production database, separate Zenith data/models, or existing model artifacts.

## Remaining unsupported concepts and safety limits

- Native Telugu symptom phrases remain unsupported. Any native Telugu statement is escalated for human review unless an existing deterministic Level 1/2 condition is found from other recognized evidence.
- Romanised Telugu support is sparse. `spruha ledu`, `evarini gurthu pattatledu`, selected snakebite/fever terms, and a few other phrases exist in rules, while `mattuga undi` is only an uncertainty marker. Common variation, typos, morphology, code-switching, and many symptom categories remain unrecognized.
- The language marker set is a conservative fallback signal, not a language detector. Romanised Telugu without these markers may still be misidentified if the declared language is absent or wrong.
- Current NLP output is deterministic and uncalibrated. It is not a diagnosis or admission decision. Emergency review must remain available regardless of language confidence.
- Medically reviewed native Telugu and Romanised Telugu examples, annotation guidance, independent reviewers, and a representative held-out corpus are required before adding Telugu phrases to acuity or red-flag decisions.

No broader ML training was performed. This phase stops at Telugu NLP evaluation and development, as requested.
