import pandas as pd
from pathlib import Path

BASE = Path("FULL_CODE/nlp/reports")

INPUT = BASE / "altered_sensorium_focused_review.csv"

OUTPUT = BASE / "altered_sensorium_focused_review_annotated.csv"

df = pd.read_csv(INPUT, dtype=str).fillna("")
annotations = {

    "OPD-8VY3QJDE": (
        "Relevant candidate",
        "loss_of_consciousness",
        "kuch der hosh nhi tha",
        "Positive",
        "Explicit history of temporary loss of consciousness after head injury."
    ),

    "OPD-32R1HI5Y": (
        "Ambiguous",
        "lethargy_or_reduced_activity",
        "bilkul sust padi hai",
        "Positive",
        "Sust may indicate lethargy or general weakness; requires clinical review."
    ),

    "OPD-T9S5CXNT": (
        "Ambiguous",
        "lethargy_or_reduced_activity",
        "बिल्कुल सुस्त पड़ा है",
        "Positive",
        "Colloquial description of reduced activity; alertness is not established."
    ),

    "OPD-7ZKJ74U9": (
        "Ambiguous",
        "lethargy_or_reduced_activity",
        "bilkul sust padi hai",
        "Positive",
        "Possible lethargy; requires contextual clinical review."
    ),

    "OPD-2N1LKNUR": (
        "Relevant candidate",
        "drowsiness",
        "dull and sleepy",
        "Positive",
        "Explicit sleepiness reported."
    ),

    "OPD-13O9T8UF": (
        "Ambiguous",
        "lethargy_or_reduced_activity",
        "bilkul sust padi hai",
        "Positive",
        "Possible lethargy; alertness cannot be determined from text alone."
    ),

    "OPD-GYBFKBFS": (
        "Ambiguous",
        "lethargy_or_reduced_activity",
        "bilkul sust padi hai",
        "Positive",
        "Possible lethargy; requires clinical review."
    ),

    "OPD-F4L03BEM": (
        "Ambiguous",
        "lethargy_or_reduced_activity",
        "BILKUL SUST PADI HAIN",
        "Positive",
        "Reduced activity and poor feeding; impaired consciousness is not established."
    ),

    "OPD-TQUJ65QN": (
        "Ambiguous",
        "lethargy_or_reduced_activity",
        "bilkul sust pada hai",
        "Positive",
        "Possible lethargy with poor intake and reduced urine output."
    ),

    "OPD-2F3LGBJT": (
        "Relevant candidate",
        "drowsiness",
        "dull and sleepy",
        "Positive",
        "Explicit sleepiness reported."
    ),

    "OPD-XHDCOLM5": (
        "Relevant candidate",
        "drowsiness",
        "very dull and sleepy",
        "Positive",
        "Explicit sleepiness reported."
    ),

    "OPD-2CYM6YL1": (
        "Relevant candidate",
        "loss_of_consciousness",
        "बेहोश हो गए थे",
        "Positive",
        "Reported unconsciousness following an injection, with hives and breathing difficulty."
    ),

    "OPD-BWFJORZA": (
        "Relevant candidate",
        "drowsiness",
        "v dull and sleepy",
        "Positive",
        "Explicit sleepiness reported."
    )
}

required_columns = [
    "visit_id",
    "review_decision",
    "clinical_concept",
    "evidence_phrase",
    "negation_status",
    "review_notes"
]

missing = set(required_columns) - set(df.columns)

if missing:
    raise ValueError(f"Missing columns: {missing}")

if df["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs found.")

if set(df["visit_id"]) != set(annotations):
    raise ValueError("Input visit IDs do not match annotation records.")

for index, row in df.iterrows():

    values = annotations[row["visit_id"]]

    (
        decision,
        concept,
        evidence,
        negation,
        notes
    ) = values

    df.at[index, "review_decision"] = decision
    df.at[index, "clinical_concept"] = concept
    df.at[index, "evidence_phrase"] = evidence
    df.at[index, "negation_status"] = negation
    df.at[index, "review_notes"] = notes

    df.at[index, "manual_review_status"] = "PROVISIONAL_REVIEW"

df.to_csv(OUTPUT, index=False, encoding="utf-8-sig")

print("========== ANNOTATION SUMMARY ==========")
print("Total records:", len(df))

print("\nReview decisions:")
print(df["review_decision"].value_counts().to_string())

print("\nClinical concepts:")
print(df["clinical_concept"].value_counts().to_string())

print("\nSaved:", OUTPUT)

print("\nIMPORTANT:")
print("Annotations are provisional NLP-development labels.")
print("They are not clinician-confirmed diagnoses.")