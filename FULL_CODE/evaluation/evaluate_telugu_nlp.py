"""Build and evaluate a fixture corpus against MedQ's current rule extractor.

All included source labels are development annotations or existing regression
fixtures, not clinical validation. Native Telugu examples are intentionally
left pending because no reviewed source text is available in this repository.
"""

from __future__ import annotations

import ast
import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT / "FULL_CODE" / "backend"
NLP_DIR = ROOT / "FULL_CODE" / "nlp"
OUT_DIR = ROOT / "FULL_CODE" / "evaluation"
CORPUS_PATH = OUT_DIR / "medq_telugu_nlp_evaluation_corpus.csv"
RESULTS_PATH = OUT_DIR / "medq_telugu_nlp_evaluation_metrics.json"

sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR))
from triage_engine import (  # noqa: E402
    TELUGU_ROMAN_MARKERS,
    RF_KEYWORDS,
    _normalize_text,
    extract_red_flags,
)

from test_triage_red_flags import RedFlagRuleTests  # noqa: E402


FIELDS = [
    "case_id", "language_group", "script", "text", "target_code",
    "expected_present", "temporality", "polarity", "source",
    "annotation_status", "metric_eligible", "context_json", "evidence_phrase",
]

HINDI_ROMAN_MARKERS = (
    "behosh", "bukhar", "khoon", "saanp", "seene", "saans", "ulti",
    "bachche", "bahut", "nahi", "nahi ",
)


def normalize(text: str) -> str:
    return _normalize_text(text)


def classify_language(text: str) -> tuple[str, str]:
    if any("\u0c00" <= char <= "\u0c7f" for char in text):
        return "native_telugu", "Telugu"
    if any("\u0900" <= char <= "\u097f" for char in text):
        return "hindi_script", "Devanagari"
    normalized = normalize(text)
    has_telugu = any(marker in normalized for marker in TELUGU_ROMAN_MARKERS)
    has_hindi = any(marker in normalized for marker in HINDI_ROMAN_MARKERS)
    has_english = bool(re.search(r"\b(?:chest|breathing|pain|fever|blood|weakness|vomiting)\b", normalized))
    if has_telugu and has_english:
        return "telugu_english_mixed", "Latin"
    if has_telugu:
        return "romanised_telugu", "Latin"
    if has_hindi:
        return "hindi_english_mixed" if has_english else "romanised_hindi", "Latin"
    return "english", "Latin" if text.strip() else "Undetermined"


def source_annotations() -> dict[str, tuple[str, str, str, str]]:
    source = NLP_DIR / "annotate_altered_sensorium.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    assignment = next(
        node for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "ANNOTATIONS" for target in node.targets)
    )
    return ast.literal_eval(assignment.value)


def append_fixture_rows(rows: list[dict[str, Any]]) -> None:
    for code, (positive, negative) in RedFlagRuleTests.CASES.items():
        for polarity, case in (("positive", positive), ("negative", negative)):
            text = case["chief_complaint"]
            language_group, script = classify_language(text)
            age = case.get("age_years", case.get("age_months", 0) / 12)
            rows.append({
                "case_id": f"rule_{code}_{polarity}",
                "language_group": language_group,
                "script": script,
                "text": text,
                "target_code": code,
                "expected_present": "1" if polarity == "positive" else "0",
                "temporality": "current_or_contextual" if polarity == "positive" else "negative_or_nonqualifying",
                "polarity": polarity,
                "source": "FULL_CODE/backend/test_triage_red_flags.py::CASES",
                "annotation_status": "existing_synthetic_regression_fixture_not_clinically_validated",
                "metric_eligible": "1",
                "context_json": json.dumps({**case, "age_years": age}, ensure_ascii=False, sort_keys=True),
                "evidence_phrase": "",
            })


def append_manual_annotation_rows(rows: list[dict[str, Any]]) -> None:
    examples_path = NLP_DIR / "reports" / "altered_sensorium_all_examples.csv"
    with examples_path.open(encoding="utf-8-sig", newline="") as handle:
        by_id = {row["visit_id"]: row for row in csv.DictReader(handle)}

    for visit_id, (evidence, concept, temporality, notes) in source_annotations().items():
        source_row = by_id.get(visit_id, {})
        text = source_row.get("chief_complaint", "")
        language_group, script = classify_language(text)
        if "Telugu" in notes:
            language_group = "romanised_telugu"
        expected = "0" if concept == "no_evidence" else "" if concept == "uncertain" else "1"
        rows.append({
            "case_id": f"annotation_{visit_id}",
            "language_group": language_group,
            "script": script,
            "text": text,
            "target_code": "RF_ALTERED_SENSORIUM",
            "expected_present": expected,
            "temporality": temporality,
            "polarity": "negative" if expected == "0" else "positive" if expected == "1" else "ambiguous",
            "source": "FULL_CODE/nlp/annotate_altered_sensorium.py::ANNOTATIONS",
            "annotation_status": "provisional_manual_annotation_unverified",
            "metric_eligible": "1" if expected in {"0", "1"} and text else "0",
            "context_json": json.dumps({"age_years": 40}, sort_keys=True),
            "evidence_phrase": evidence,
        })


def append_context_rows(rows: list[dict[str, Any]]) -> None:
    examples = [
        ("negated_chest_pain", "No chest pain", "RF_CHEST_PAIN_CARDIAC", 0, "negated", "English"),
        ("resolved_historical_chest_pain", "I had chest pain last night but it stopped", "RF_CHEST_PAIN_CARDIAC", 0, "historical_resolved", "English"),
        ("historical_then_current_chest_pain", "I had chest pain last night but it stopped, now chest pain again", "RF_CHEST_PAIN_CARDIAC", 1, "current_after_history", "English"),
        ("negated_poisoning", "I never swallowed poison", "RF_POISONING", 0, "negated", "English"),
        ("roman_telugu_unresponsive", "spruha ledu", "RF_ALTERED_SENSORIUM", 1, "current", "romanised_telugu"),
        ("roman_telugu_recognition_loss", "evarini gurthu pattatledu", "RF_ALTERED_SENSORIUM", 1, "current", "romanised_telugu"),
        ("roman_telugu_fever", "naaku jwaram", "RF_ALTERED_SENSORIUM", 0, "current_non_target_concept", "romanised_telugu"),
    ]
    for case_id, text, code, expected, temporal, language in examples:
        rows.append({
            "case_id": f"context_{case_id}",
            "language_group": language.casefold(),
            "script": "Latin",
            "text": text,
            "target_code": code,
            "expected_present": str(expected),
            "temporality": temporal,
            "polarity": "positive" if expected else "negative",
            "source": "existing backend regression case or fallback test",
            "annotation_status": "existing_synthetic_regression_fixture_not_clinically_validated",
            "metric_eligible": "1",
            "context_json": json.dumps({"age_years": 40}, sort_keys=True),
            "evidence_phrase": "",
        })


def append_unreviewed_and_pending_rows(rows: list[dict[str, Any]]) -> None:
    # Compositions use existing phrases and are robustness probes, not translations.
    for case_id, text, codes in (
        ("mix_existing_telugu_english_1", "spruha ledu; shortness of breath", "RF_ALTERED_SENSORIUM|RF_RESP_DISTRESS"),
        ("mix_existing_telugu_english_2", "paamu karichindi; chest pain", "RF_SNAKEBITE|RF_CHEST_PAIN_CARDIAC"),
    ):
        rows.append({
            "case_id": case_id,
            "language_group": "telugu_english_mixed",
            "script": "Latin",
            "text": text,
            "target_code": codes,
            "expected_present": "",
            "temporality": "current",
            "polarity": "positive",
            "source": "composed from existing runtime phrases for robustness probing",
            "annotation_status": "manually_composed_unverified_not_scored",
            "metric_eligible": "0",
            "context_json": json.dumps({"age_years": 40}, sort_keys=True),
            "evidence_phrase": "",
        })
    spelling_path = ROOT / "FULL_CODE" / "preprocessing" / "reports" / "repeated_character_examples.csv"
    with spelling_path.open(encoding="utf-8-sig", newline="") as handle:
        spelling_examples = list(csv.DictReader(handle))
    telugu_candidate_fragments = ("jwar", "jvar", "spruha", "paamu", "kadup", "noppi", "mattug", "evarini")
    selected = [
        row for row in spelling_examples
        if any(fragment in row.get("complaint_normalized", "").casefold() for fragment in telugu_candidate_fragments)
    ][:25]
    for index, item in enumerate(selected, start=1):
        rows.append({
            "case_id": f"unlabelled_spelling_candidate_{index:02d}",
            "language_group": "romanised_telugu_candidate_unverified",
            "script": "Latin",
            "text": item.get("complaint_normalized", ""),
            "target_code": "",
            "expected_present": "",
            "temporality": "unannotated",
            "polarity": "unannotated",
            "source": "FULL_CODE/preprocessing/reports/repeated_character_examples.csv",
            "annotation_status": "unlabelled_typographical_candidate_not_scored",
            "metric_eligible": "0",
            "context_json": "{}",
            "evidence_phrase": "",
        })
    rows.append({
        "case_id": "native_telugu_symptom_examples_pending",
        "language_group": "native_telugu",
        "script": "Telugu",
        "text": "",
        "target_code": "all_supported_symptom_categories",
        "expected_present": "",
        "temporality": "pending_clinician_annotation",
        "polarity": "pending_clinician_annotation",
        "source": "no native Telugu symptom example found in repository",
        "annotation_status": "blocked_no_medically_reviewed_or_source_example",
        "metric_eligible": "0",
        "context_json": "{}",
        "evidence_phrase": "",
    })


def f1_counts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "tn": 0, "fp": 0, "fn": 0, "n": 0})
    for row in rows:
        if row["metric_eligible"] != "1" or row["expected_present"] not in {"0", "1"}:
            continue
        context = json.loads(row["context_json"] or "{}")
        age = context.get("age_years", 40)
        temperature = context.get("temp_c")
        pregnancy = context.get("pregnant") == "Y"
        found = row["target_code"] in extract_red_flags(row["text"], age, temperature, pregnancy, context)
        expected = row["expected_present"] == "1"
        group = groups[row["language_group"]]
        group["n"] += 1
        if expected and found:
            group["tp"] += 1
        elif not expected and not found:
            group["tn"] += 1
        elif not expected and found:
            group["fp"] += 1
        else:
            group["fn"] += 1

    result = {}
    for language, count in sorted(groups.items()):
        tp, tn, fp, fn = (count[key] for key in ("tp", "tn", "fp", "fn"))
        result[language] = {
            **count,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "false_positive_rate": fp / (fp + tn) if fp + tn else None,
            "false_negative_rate": fn / (fn + tp) if fn + tp else None,
            "fixture_accuracy": (tp + tn) / count["n"] if count["n"] else None,
        }
    return result


def span_coverage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    totals: dict[str, dict[str, int]] = defaultdict(lambda: {"n": 0, "exact": 0, "normalized": 0})
    for row in rows:
        if not row["case_id"].startswith("annotation_") or not row["evidence_phrase"]:
            continue
        group = totals[row["language_group"]]
        group["n"] += 1
        if row["evidence_phrase"].casefold() in row["text"].casefold():
            group["exact"] += 1
        if normalize(row["evidence_phrase"]) in normalize(row["text"]):
            group["normalized"] += 1
    return {
        language: {
            **counts,
            "exact_match_coverage": counts["exact"] / counts["n"] if counts["n"] else None,
            "normalized_match_coverage": counts["normalized"] / counts["n"] if counts["n"] else None,
        }
        for language, counts in sorted(totals.items())
    }


def lexicon_coverage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    totals: dict[str, dict[str, int]] = defaultdict(lambda: {"n": 0, "exact": 0, "normalized": 0})
    for row in rows:
        if not row["case_id"].startswith("annotation_") or row["expected_present"] != "1":
            continue
        text = row["text"]
        normalized_text = normalize(text)
        keywords = RF_KEYWORDS.get(row["target_code"], [])
        group = totals[row["language_group"]]
        group["n"] += 1
        if any(phrase.casefold() in text.casefold() for phrase in keywords):
            group["exact"] += 1
        if any(normalize(phrase) in normalized_text for phrase in keywords):
            group["normalized"] += 1
    return {
        language: {
            **counts,
            "exact_match_coverage": counts["exact"] / counts["n"] if counts["n"] else None,
            "normalized_match_coverage": counts["normalized"] / counts["n"] if counts["n"] else None,
        }
        for language, counts in sorted(totals.items())
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    append_fixture_rows(rows)
    append_manual_annotation_rows(rows)
    append_context_rows(rows)
    append_unreviewed_and_pending_rows(rows)
    with CORPUS_PATH.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    regression_rows = [row for row in rows if not row["case_id"].startswith("annotation_")]
    annotation_rows = [row for row in rows if row["case_id"].startswith("annotation_")]
    metrics = {
        "corpus_rows": len(rows),
        "scored_rows": sum(row["metric_eligible"] == "1" for row in rows),
        "native_telugu_scored_rows": sum(row["language_group"] == "native_telugu" and row["metric_eligible"] == "1" for row in rows),
        "regression_fixture_metrics": f1_counts(regression_rows),
        "provisional_annotation_diagnostic_not_performance_metrics": f1_counts(annotation_rows),
        "base_lexicon_coverage_on_provisional_annotation_rows": lexicon_coverage(rows),
        "evidence_span_coverage": span_coverage(rows),
        "limitations": [
            "Developer regression fixtures and provisional annotations are not clinically validated.",
            "Romanized language group labels are source-based/heuristic and not a validated language detector.",
            "No native Telugu symptom text was available; those cases are pending and excluded from metrics.",
            "Fixture precision/recall measure this selected corpus only, not general language performance.",
        ],
    }
    RESULTS_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
