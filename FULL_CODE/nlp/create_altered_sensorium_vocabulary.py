
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_vocabulary_review_autofilled.csv"
)

OUTPUT_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_vocabulary_v1.csv"
)


# --------------------------------------------------
# 2. LOAD REVIEWED DATA
# --------------------------------------------------

df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")

required = [
    "normalized_phrase",
    "approved_phrase",
    "approved_concept",
    "review_decision"
]

missing = [c for c in required if c not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")


# --------------------------------------------------
# 3. SELECT APPROVED EXPRESSIONS ONLY
# --------------------------------------------------

approved = df[
    df["review_decision"].astype(str).str.upper().eq("APPROVE")
].copy()

approved = approved[
    approved["approved_phrase"].notna()
    & approved["approved_concept"].notna()
].copy()

approved["approved_phrase"] = (
    approved["approved_phrase"].astype(str).str.strip()
)

approved["approved_concept"] = (
    approved["approved_concept"].astype(str).str.strip()
)

approved = approved[
    (approved["approved_phrase"] != "")
    & (approved["approved_concept"] != "")
].copy()


# --------------------------------------------------
# 4. CHECK DUPLICATES
# --------------------------------------------------

duplicate_mask = approved.duplicated(
    subset=["approved_phrase", "approved_concept"],
    keep=False
)

if duplicate_mask.any():
    print("WARNING: Duplicate approved expressions found:")
    print(
        approved.loc[
            duplicate_mask,
            ["approved_phrase", "approved_concept"]
        ].to_string(index=False)
    )

    approved = approved.drop_duplicates(
        subset=["approved_phrase", "approved_concept"]
    )


# --------------------------------------------------
# 5. CREATE FINAL VOCABULARY
# --------------------------------------------------

vocabulary = approved[
    [
        "approved_phrase",
        "approved_concept"
    ]
].rename(
    columns={
        "approved_phrase": "phrase",
        "approved_concept": "clinical_concept"
    }
)

vocabulary = vocabulary.sort_values(
    ["clinical_concept", "phrase"]
).reset_index(drop=True)


# --------------------------------------------------
# 6. VALIDATE
# --------------------------------------------------

print("\n========== VOCABULARY VALIDATION ==========")

print("Approved source rows:", len(approved))
print("Final unique entries:", len(vocabulary))

print("\nEntries per clinical concept:")
print(
    vocabulary["clinical_concept"]
    .value_counts()
    .sort_index()
    .to_string()
)

print("\nChecking missing values:")

print(vocabulary.isnull().sum().to_string())

if vocabulary.empty:
    raise ValueError("Vocabulary is empty.")

if vocabulary.isnull().any().any():
    raise ValueError("Vocabulary contains missing values.")


# --------------------------------------------------
# 7. SAVE VERSION 1
# --------------------------------------------------

vocabulary.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)

print("\nVocabulary saved successfully:")
print(OUTPUT_FILE)

print("\nFinal vocabulary preview:")
print(vocabulary.to_string(index=False))
