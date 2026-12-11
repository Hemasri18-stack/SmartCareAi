
from pathlib import Path
import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INTAKE_PATH = ROOT / "data" / "intake_train.csv"
LABEL_PATH = ROOT / "data" / "train_labels.csv"
OFFICIAL_FLAGS_PATH = ROOT / "data" / "red_flag_codes.csv"

OUTPUT_DIR = ROOT / "FULL_CODE" / "nlp" / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. LOAD DATA
# ============================================================

print("\nLoading training dataset...")

intake = pd.read_csv(INTAKE_PATH)
labels = pd.read_csv(LABEL_PATH)
official_flags = pd.read_csv(OFFICIAL_FLAGS_PATH)

df = intake.merge(
    labels,
    on="visit_id",
    how="inner",
    validate="one_to_one"
)

print("Total records:", len(df))
print("Official red-flag categories:", len(official_flags))


# ============================================================
# 3. PARSE RED-FLAG LABELS
# ============================================================

def parse_flags(value):

    if pd.isna(value):
        return []

    return [
        item.strip()
        for item in str(value).split(";")
        if item.strip()
    ]


df["parsed_flags"] = df["red_flags"].apply(parse_flags)


# ============================================================
# 4. COUNT RED-FLAG FREQUENCIES
# ============================================================

flag_records = []

for _, flag_row in official_flags.iterrows():

    code = flag_row["code"]

    matching = df[
        df["parsed_flags"].apply(
            lambda flags: code in flags
        )
    ]

    flag_records.append({
        "red_flag": code,
        "definition": flag_row["definition"],
        "patient_count": len(matching),
        "emergency_count": int(
            (matching["true_emergency"] == 1).sum()
        )
    })

frequency_df = pd.DataFrame(flag_records)

frequency_df = frequency_df.sort_values(
    "patient_count",
    ascending=False
)

frequency_df.to_csv(
    OUTPUT_DIR / "red_flag_frequency.csv",
    index=False
)


# ============================================================
# 5. EXTRACT REAL COMPLAINT EXAMPLES
# ============================================================

example_records = []

for code in official_flags["code"]:

    matching = df[
        df["parsed_flags"].apply(
            lambda flags: code in flags
        )
    ]

    # Deterministic sampling for reproducibility.
    examples = matching.sample(
        n=min(8, len(matching)),
        random_state=42
    )

    for _, row in examples.iterrows():

        example_records.append({

            "red_flag": code,

            "visit_id": row["visit_id"],

            "chief_complaint": row["chief_complaint"],

            "age_years": row["age_years"],

            "age_months": row["age_months"],

            "known_conditions": row["known_conditions"],

            "current_medications": row["current_medications"],

            "triage_level": row["triage_level"],

            "true_emergency": row["true_emergency"],

            "other_red_flags": ";".join(
                flag
                for flag in row["parsed_flags"]
                if flag != code
            )
        })


examples_df = pd.DataFrame(example_records)

examples_df.to_csv(
    OUTPUT_DIR / "red_flag_complaint_examples.csv",
    index=False
)


# ============================================================
# 6. MULTIPLE RED-FLAG ANALYSIS
# ============================================================

df["number_of_red_flags"] = (
    df["parsed_flags"].apply(len)
)

multiple_flag_summary = (
    df["number_of_red_flags"]
    .value_counts()
    .sort_index()
    .rename_axis("number_of_flags")
    .reset_index(name="patient_count")
)

multiple_flag_summary.to_csv(
    OUTPUT_DIR / "multiple_red_flag_summary.csv",
    index=False
)


# ============================================================
# 7. DISPLAY RESULTS
# ============================================================

print("\n" + "=" * 65)
print("OFFICIAL RED-FLAG DATASET PROFILE")
print("=" * 65)

print(frequency_df[
    ["red_flag", "patient_count", "emergency_count"]
].to_string(index=False))

print("\nMULTIPLE RED-FLAG DISTRIBUTION")

print(multiple_flag_summary.to_string(index=False))

print("\nTotal complaint examples extracted:",
      len(examples_df))

print("\nReports saved to:")
print(OUTPUT_DIR)
