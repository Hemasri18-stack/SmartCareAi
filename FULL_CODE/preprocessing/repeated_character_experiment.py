
import re
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "FULL_CODE" / "preprocessing"
    / "reports" / "normalized_complaints_preview.csv"
)

OUTPUT_PATH = (
    ROOT / "FULL_CODE" / "preprocessing"
    / "reports" / "repeated_character_experiment.csv"
)


def reduce_repeated_characters(text):

    if pd.isna(text):
        return ""

    text = str(text)

    # Reduce 3 or more consecutive identical characters
    # to a maximum of 2.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    return text


df = pd.read_csv(INPUT_PATH)

df["complaint_reduced_repeats"] = (
    df["complaint_normalized"]
    .apply(reduce_repeated_characters)
)

df["text_changed"] = (
    df["complaint_normalized"]
    != df["complaint_reduced_repeats"]
)

print("\nREPEATED-CHARACTER EXPERIMENT")
print("=" * 60)

print("Total records:", len(df))
print("Changed complaints:", df["text_changed"].sum())

print("\nEXAMPLES")
print("=" * 80)

examples = df.loc[
    df["text_changed"],
    [
        "complaint_normalized",
        "complaint_reduced_repeats"
    ]
].head(25)

print(examples.to_string(index=False))

df.to_csv(OUTPUT_PATH, index=False)

print("\nSaved:", OUTPUT_PATH)
