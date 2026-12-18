
from pathlib import Path
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(
    r"E:\smartcare\H1_OPD_Triage_Assistant\FULL_CODE\nlp"
)

REPORT_DIR = BASE_DIR / "reports"

# Overall results recorded from the completed experiments.
# These are development-set phrase coverage results.
EXPERIMENTS = [
    {
        "red_flag": "RF_CHILD_DANGER_SIGNS",
        "experiment": "Child danger signs",
        "records": 94,
        "matched": 77,
        "summary_file": "child_danger_detection_summary.csv",
    },
    {
        "red_flag": "RF_DENGUE_WARNING",
        "experiment": "Dengue warning",
        "records": 49,
        "matched": 48,
        "summary_file": "dengue_detection_summary.csv",
    },
    {
        "red_flag": "RF_SEPSIS_SIGNS",
        "experiment": "Sepsis signs",
        "records": 37,
        "matched": 34,
        "summary_file": "sepsis_detection_summary.csv",
    },
    {
        "red_flag": "RF_SEVERE_BLEEDING",
        "experiment": "Severe bleeding",
        "records": 35,
        "matched": 34,
        "summary_file": "severe_bleeding_detection_summary.csv",
    },
]


# ============================================================
# 2. LOAD CONCEPT-LEVEL SUMMARIES
# ============================================================

concept_tables = []

for experiment in EXPERIMENTS:

    file_path = REPORT_DIR / experiment["summary_file"]

    if not file_path.exists():
        print(f"WARNING: Missing file: {file_path}")
        continue

    df = pd.read_csv(file_path)

    df.insert(0, "red_flag", experiment["red_flag"])
    df.insert(1, "experiment", experiment["experiment"])

    concept_tables.append(df)

if not concept_tables:
    raise FileNotFoundError(
        "No concept-level summary files were found."
    )

concept_summary = pd.concat(
    concept_tables,
    ignore_index=True
)

concept_output = (
    REPORT_DIR / "consolidated_nlp_concept_summary.csv"
)

concept_summary.to_csv(concept_output, index=False)


# ============================================================
# 3. BUILD OVERALL EXPERIMENT SUMMARY
# ============================================================

overall_rows = []

for experiment in EXPERIMENTS:

    records = experiment["records"]
    matched = experiment["matched"]

    coverage = (matched / records) * 100

    overall_rows.append({
        "red_flag": experiment["red_flag"],
        "experiment": experiment["experiment"],
        "positive_examples": records,
        "examples_with_at_least_one_concept": matched,
        "examples_without_concept": records - matched,
        "development_phrase_coverage_percent": round(
            coverage, 2
        ),
        "evaluation_type": "Selected positive-label development examples",
    })

overall_summary = pd.DataFrame(overall_rows)

overall_output = (
    REPORT_DIR / "consolidated_nlp_overall_summary.csv"
)

overall_summary.to_csv(overall_output, index=False)


# ============================================================
# 4. ALTERED SENSORIUM COMPARISON
# ============================================================

comparison_path = (
    REPORT_DIR / "altered_sensorium_v1_v2_comparison.csv"
)

comparison_output = (
    REPORT_DIR / "consolidated_altered_sensorium_comparison.csv"
)

altered_summary = {}

if comparison_path.exists():

    comparison = pd.read_csv(comparison_path)

    required_columns = [
        "v1_correct",
        "v2_correct",
    ]

    if all(col in comparison.columns for col in required_columns):

        total = len(comparison)

        v1_correct = int(
            comparison["v1_correct"].fillna(False).astype(bool).sum()
        )

        v2_correct = int(
            comparison["v2_correct"].fillna(False).astype(bool).sum()
        )

        altered_summary = {
            "positive_examples": total,
            "v1_correct": v1_correct,
            "v2_correct": v2_correct,
            "v1_coverage_percent": round(
                v1_correct / total * 100, 2
            ) if total else 0,
            "v2_coverage_percent": round(
                v2_correct / total * 100, 2
            ) if total else 0,
        }

        pd.DataFrame([altered_summary]).to_csv(
            comparison_output,
            index=False
        )


# ============================================================
# 5. ALTERED SENSORIUM SPELLING NORMALISATION
# ============================================================

spelling_path = (
    REPORT_DIR /
    "altered_sensorium_spelling_normalization_comparison.csv"
)

spelling_recovered_path = (
    REPORT_DIR /
    "altered_sensorium_spelling_recovered.csv"
)

spelling_summary = {}

if spelling_path.exists():

    spelling = pd.read_csv(spelling_path)

    total = len(spelling)

    original_correct = int(
        spelling["original_correct"].fillna(False).sum()
    )

    corrected_correct = int(
        spelling["corrected_correct"].fillna(False).sum()
    )

    spelling_summary = {
        "positive_examples": total,
        "v2_correct": original_correct,
        "v2_spelling_corrected": corrected_correct,
        "v2_coverage_percent": round(
            original_correct / total * 100, 2
        ) if total else 0,
        "spelling_corrected_coverage_percent": round(
            corrected_correct / total * 100, 2
        ) if total else 0,
        "additional_correct_matches": (
            corrected_correct - original_correct
        ),
    }

    pd.DataFrame([spelling_summary]).to_csv(
        REPORT_DIR /
        "consolidated_altered_sensorium_spelling_summary.csv",
        index=False
    )


# ============================================================
# 6. CHECK INDEPENDENT SENSORIUM AUDIT
# ============================================================

unseen_path = (
    REPORT_DIR / "altered_sensorium_unseen_audit_summary.csv"
)

independent_audit_rows = 0

if unseen_path.exists():

    unseen = pd.read_csv(unseen_path)
    independent_audit_rows = len(unseen)


# ============================================================
# 7. GENERATE HUMAN-READABLE REPORT
# ============================================================

report_lines = [
    "SMARTCARE AI",
    "CONSOLIDATED NLP EXPERIMENT REPORT",
    "=" * 65,
    "",
    "1. DEVELOPMENT-SET EXPERIMENT RESULTS",
    "-" * 65,
]

for _, row in overall_summary.iterrows():

    report_lines.extend([
        f"Experiment: {row['experiment']}",
        f"Red flag: {row['red_flag']}",
        f"Positive examples: {row['positive_examples']}",
        (
            "Examples with at least one detected concept: "
            f"{row['examples_with_at_least_one_concept']}"
        ),
        (
            "Examples without a detected concept: "
            f"{row['examples_without_concept']}"
        ),
        (
            "Phrase coverage: "
            f"{row['development_phrase_coverage_percent']}%"
        ),
        "",
    ])


report_lines.extend([
    "2. ALTERED SENSORIUM VOCABULARY DEVELOPMENT",
    "-" * 65,
])

if altered_summary:

    report_lines.extend([
        f"Positive examples: {altered_summary['positive_examples']}",
        f"Vocabulary v1: {altered_summary['v1_correct']}/65",
        f"Vocabulary v2: {altered_summary['v2_correct']}/65",
        "",
    ])

if spelling_summary:

    report_lines.extend([
        (
            "V2 + spelling normalisation: "
            f"{spelling_summary['v2_spelling_corrected']}/"
            f"{spelling_summary['positive_examples']}"
        ),
        (
            "Spelling-corrected development coverage: "
            f"{spelling_summary['spelling_corrected_coverage_percent']}%"
        ),
        (
            "Additional correct matches: "
            f"{spelling_summary['additional_correct_matches']}"
        ),
        "",
    ])


report_lines.extend([
    "3. INDEPENDENT VALIDATION STATUS",
    "-" * 65,
    (
        "Rows in unseen audit summary: "
        f"{independent_audit_rows}"
    ),
    (
        "No independent performance estimate is established "
        "by the available audit summary."
    ),
    "",
    "4. METHODOLOGICAL LIMITATIONS",
    "-" * 65,
    "- Experiments used selected positive-label examples.",
    "- Phrase coverage is not predictive accuracy.",
    "- False-positive rates have not been established.",
    "- Independent generalisation remains unverified.",
    "- Negation, temporality and context require further evaluation.",
    "- Spelling normalisation does not solve all multilingual variation.",
    "",
    "5. OVERALL CONCLUSION",
    "-" * 65,
    (
        "The experiments demonstrate initial multilingual "
        "symptom-phrase extraction coverage."
    ),
    (
        "The results are development findings, not evidence "
        "of clinical reliability or independent model performance."
    ),
])

report_path = (
    REPORT_DIR / "consolidated_nlp_evaluation_report.txt"
)

report_path.write_text(
    "\n".join(report_lines),
    encoding="utf-8"
)


# ============================================================
# 8. DISPLAY RESULTS
# ============================================================

print("\n========== ALTERED SENSORIUM SPELLING RESULTS ==========\n")

if spelling_summary:
    print(pd.DataFrame([spelling_summary]).to_string(index=False))

print("\n========== CONSOLIDATION COMPLETED ==========\n")

print("Updated report:", report_path)
print(
    "Spelling summary:",
    REPORT_DIR /
    "consolidated_altered_sensorium_spelling_summary.csv"
)
