
from pathlib import Path
import pandas as pd


# =====================================================
# 1. PATHS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

V1_FILE = (
    REPORT_DIR /
    "altered_sensorium_vocabulary_v1.csv"
)

REVIEW_FILE = (
    REPORT_DIR /
    "altered_sensorium_v2_review_decisions.csv"
)

OUTPUT_FILE = (
    REPORT_DIR /
    "altered_sensorium_vocabulary_v2.csv"
)


# =====================================================
# 2. LOAD VOCABULARIES
# =====================================================

print("Loading vocabulary v1...")

v1 = pd.read_csv(
    V1_FILE,
    encoding="utf-8-sig"
)

print("Vocabulary v1 expressions:", len(v1))


print("\nLoading phrase-level review decisions...")

review = pd.read_csv(
    REVIEW_FILE,
    encoding="utf-8-sig"
)


# =====================================================
# 3. SELECT PROVISIONAL CANDIDATES
# =====================================================

approved = review[
    review["review_decision_suggestion"]
    == "APPROVE_CANDIDATE"
].copy()

approved = approved[
    approved["review_canonical_phrase"].notna()
    &
    approved["review_concept"].notna()
]

approved = approved[
    approved["review_canonical_phrase"].astype(str).str.strip().ne("")
    &
    approved["review_concept"].astype(str).str.strip().ne("")
]

v2_candidates = approved[
    [
        "review_canonical_phrase",
        "review_concept"
    ]
].rename(
    columns={
        "review_canonical_phrase": "phrase",
        "review_concept": "clinical_concept"
    }
)

print("\nSelected candidate records:", len(v2_candidates))


# =====================================================
# 4. COMBINE V1 AND NEW CANDIDATES
# =====================================================

combined = pd.concat(
    [v1, v2_candidates],
    ignore_index=True
)

before_deduplication = len(combined)

combined["phrase"] = (
    combined["phrase"]
    .astype(str)
    .str.strip()
)

combined["clinical_concept"] = (
    combined["clinical_concept"]
    .astype(str)
    .str.strip()
)

combined = combined.drop_duplicates(
    subset=["phrase", "clinical_concept"]
).reset_index(drop=True)


# =====================================================
# 5. VALIDATION
# =====================================================

if combined["phrase"].isna().any():
    raise ValueError("Missing vocabulary expressions found.")

if combined["clinical_concept"].isna().any():
    raise ValueError("Missing clinical concepts found.")

if combined.duplicated(
    subset=["phrase", "clinical_concept"]
).any():
    raise ValueError("Duplicate vocabulary entries remain.")


# =====================================================
# 6. SAVE VOCABULARY V2
# =====================================================

combined.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


# =====================================================
# 7. SUMMARY
# =====================================================

print("\n========== VOCABULARY V2 SUMMARY ==========")

print("V1 expressions:", len(v1))

print("Selected candidate records:", len(v2_candidates))

print("Combined rows before deduplication:", before_deduplication)

print("Vocabulary v2 unique expressions:", len(combined))

print(
    "New unique entries:",
    len(combined) - len(v1)
)

print("\nConcept distribution:")

print(
    combined["clinical_concept"]
    .value_counts()
    .to_string()
)

print("\nNew vocabulary expressions:")

new_entries = v2_candidates.merge(
    v1,
    on=["phrase", "clinical_concept"],
    how="left",
    indicator=True
)

new_entries = new_entries[
    new_entries["_merge"] == "left_only"
]

print(
    new_entries[
        ["phrase", "clinical_concept"]
    ].to_string(index=False)
)

print("\nSaved:")
print(OUTPUT_FILE)

print(
    "\nIMPORTANT: Vocabulary v2 is a development "
    "candidate. It has not yet undergone independent validation."
)
