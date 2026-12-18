
from pathlib import Path
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

INPUT_FILE = (
    REPORT_DIR /
    "altered_sensorium_v2_annotation_suggestions.csv"
)

OUTPUT_FILE = (
    REPORT_DIR /
    "altered_sensorium_v2_review_decisions.csv"
)


# ============================================================
# 2. PHRASE-LEVEL REVIEW DECISIONS
# ============================================================

# IMPORTANT:
# Each decision uses (visit_id, candidate_phrase).
# This prevents one phrase's annotation from being
# incorrectly assigned to another phrase in the same visit.

DECISIONS = {

    (
        "OPD-1XJ7PJSX",
        "होश नहीं है"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "होश नहीं है",
        "concept": "unresponsive",
        "notes": (
            "Recognisable Hindi expression. "
            "Context suggests current absence of consciousness."
        )
    },

    (
        "OPD-5GHREUKW",
        "nt fully awwake after fits"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "not fully awake after fits",
        "concept": "reduced_response",
        "notes": (
            "Corrected spelling variation. "
            "Describes reduced responsiveness after a seizure."
        )
    },

    (
        "OPD-6ZKP9NN8",
        "बहकी बहकी बातें कर रही है"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "बहकी बहकी बातें कर रही है",
        "concept": "confusion",
        "notes": (
            "Hindi expression describing incoherent speech."
        )
    },

    (
        "OPD-A9BOAHUF",
        "बहकी बहकी बातें कर रही है"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "बहकी बहकी बातें कर रही है",
        "concept": "confusion",
        "notes": (
            "Hindi expression describing incoherent speech."
        )
    },

    (
        "OPD-CD5ANDAO",
        "बहकी बातें कर रहा है"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "बहकी बातें कर रहा है",
        "concept": "confusion",
        "notes": (
            "Hindi expression describing incoherent speech "
            "following head injury."
        )
    },

    (
        "OPD-NY81T8CC",
        "unresponsive"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "unresponsive",
        "concept": "unresponsive",
        "notes": (
            "Direct English clinical expression."
        )
    },

    (
        "OPD-NY81T8CC",
        "nt opening eys"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "not opening eyes",
        "concept": "unresponsive",
        "notes": (
            "Corrected spelling variation. "
            "Related evidence for the same clinical concept."
        )
    },

    (
        "OPD-QOTFHYPJ",
        "unresponsive"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "unresponsive",
        "concept": "unresponsive",
        "notes": (
            "Direct English clinical expression."
        )
    },

    (
        "OPD-QOTFHYPJ",
        "not opning eyes"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "not opening eyes",
        "concept": "unresponsive",
        "notes": (
            "Corrected spelling variation. "
            "Related evidence for the same clinical concept."
        )
    },

    (
        "OPD-YTGQPFJT",
        "not fuully awake after fiits"
    ): {
        "decision": "APPROVE_CANDIDATE",
        "canonical": "not fully awake after fits",
        "concept": "reduced_response",
        "notes": (
            "Corrected spelling variation. "
            "Describes reduced responsiveness after a seizure."
        )
    }
}


# ============================================================
# 3. LOAD INPUT DATA
# ============================================================

print("Loading annotation suggestions...")

df = pd.read_csv(
    INPUT_FILE,
    encoding="utf-8-sig"
)

print("Total candidate records:", len(df))


# ============================================================
# 4. INITIALISE REVIEW COLUMNS
# ============================================================

result = df.copy()

result["review_decision_suggestion"] = "NEEDS_REVIEW"

result["review_canonical_phrase"] = ""

result["review_concept"] = ""

result["review_notes_suggestion"] = ""


# ============================================================
# 5. APPLY PHRASE-LEVEL DECISIONS
# ============================================================

matched_candidates = 0

for index, row in result.iterrows():

    visit_id = str(row["visit_id"]).strip()

    candidate_phrase = str(
        row["candidate_phrase"]
    ).strip()

    # Composite key: visit ID + exact candidate phrase
    key = (
        visit_id,
        candidate_phrase
    )

    if key in DECISIONS:

        item = DECISIONS[key]

        result.at[
            index,
            "review_decision_suggestion"
        ] = item["decision"]

        result.at[
            index,
            "review_canonical_phrase"
        ] = item["canonical"]

        result.at[
            index,
            "review_concept"
        ] = item["concept"]

        result.at[
            index,
            "review_notes_suggestion"
        ] = item["notes"]

        matched_candidates += 1


# ============================================================
# 6. VALIDATION
# ============================================================

approved_count = (
    result["review_decision_suggestion"]
    == "APPROVE_CANDIDATE"
).sum()

pending_count = (
    result["review_decision_suggestion"]
    == "NEEDS_REVIEW"
).sum()

# Check that every approved row has a canonical phrase
invalid_approved = result[
    (
        result["review_decision_suggestion"]
        == "APPROVE_CANDIDATE"
    )
    &
    (
        result["review_canonical_phrase"]
        .astype(str)
        .str.strip()
        == ""
    )
]

# Check that no unexpected or duplicate source rows
# were silently assigned to the same composite key.
duplicate_source_keys = result.duplicated(
    subset=["visit_id", "candidate_phrase"],
    keep=False
)

if len(invalid_approved) > 0:
    raise ValueError(
        "Approved candidates have missing canonical phrases."
    )

if duplicate_source_keys.any():
    print(
        "\nWARNING: Duplicate visit_id and candidate_phrase "
        "combinations found. Inspect source data."
    )


# ============================================================
# 7. SAVE OUTPUT
# ============================================================

result.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


# ============================================================
# 8. SUMMARY
# ============================================================

print("\n========== REVIEW PREPARATION ==========")

print("Total records:", len(result))

print("Matched phrase-level decisions:", matched_candidates)

print("\nSuggested decisions:")

print(
    result["review_decision_suggestion"]
    .value_counts()
    .to_string()
)

print("\nApproved candidate concepts:")

print(
    result.loc[
        result["review_decision_suggestion"]
        == "APPROVE_CANDIDATE",
        "review_concept"
    ]
    .value_counts()
    .to_string()
)

print("\nUnreviewed candidates:")

print(
    result.loc[
        result["review_decision_suggestion"]
        == "NEEDS_REVIEW",
        [
            "visit_id",
            "candidate_phrase",
            "proposed_concept"
        ]
    ].to_string(index=False)
)

print("\nValidation:")

print("Approved candidates:", approved_count)

print("Candidates requiring review:", pending_count)

print("Invalid approved records:", len(invalid_approved))

print("\nSaved:")
print(OUTPUT_FILE)

print(
    "\nIMPORTANT: These are provisional annotation "
    "suggestions, not independently validated clinical labels."
)
