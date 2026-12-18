import pandas as pd
from pathlib import Path

BASE = Path("FULL_CODE/nlp/reports")

INPUT = BASE / "altered_sensorium_candidate_manual_review.csv"

df = pd.read_csv(INPUT)

indicators = (
    df["matched_indicators"]
    .fillna("")
    .str.split(";")
)

df["indicator_list"] = indicators

def classify(row):

    found = set(row["indicator_list"])

    high_noise = {"chakkar", "chakkarrr", "neend", "नींद"}

    remaining = found - high_noise

    if found and not remaining:
        return "HIGH_NOISE_ONLY"

    if found.intersection(high_noise) and remaining:
        return "MIXED_INDICATORS"

    return "OTHER_INDICATORS"

df["noise_group"] = df.apply(classify, axis=1)

print("\n========== CANDIDATE NOISE ANALYSIS ==========")

print("\nGroup distribution:")
print(df["noise_group"].value_counts().to_string())

print("\nPercentage distribution:")
print(
    (df["noise_group"].value_counts(normalize=True) * 100)
    .round(2)
    .to_string()
)

print("\nExamples of high-noise-only records:")

print(
    df.loc[
        df["noise_group"] == "HIGH_NOISE_ONLY",
        ["visit_id", "chief_complaint", "matched_indicators"]
    ].head(15).to_string(index=False)
)

print("\nExamples of mixed-indicator records:")

print(
    df.loc[
        df["noise_group"] == "MIXED_INDICATORS",
        ["visit_id", "chief_complaint", "matched_indicators"]
    ].head(15).to_string(index=False)
)