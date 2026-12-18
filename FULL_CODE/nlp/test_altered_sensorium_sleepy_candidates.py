
import pandas as pd
import re


ANNOTATION_PATH = (
    "FULL_CODE/nlp/reports/"
    "altered_sensorium_focused_review_annotated.csv"
)


# ============================================================
# 1. LOAD ANNOTATIONS
# ============================================================

df = pd.read_csv(ANNOTATION_PATH)

candidates = df[
    (df["review_decision"] == "Relevant candidate")
    & (df["clinical_concept"] == "drowsiness")
].copy()


# ============================================================
# 2. DEFINE EXPERIMENTAL INDICATORS
# ============================================================

indicators = [
    r"\bsleepy\b",
    r"\bdrowsy\b",
    r"\bdull and sleepy\b",
    r"\bvery dull\b",
]


# ============================================================
# 3. SEARCH CANDIDATE COMPLAINTS
# ============================================================

print("\nDROWSINESS PHRASE INVESTIGATION")
print("=" * 70)

for _, row in candidates.iterrows():

    complaint = str(row["chief_complaint"]).lower()

    matched = []

    for pattern in indicators:

        if re.search(pattern, complaint):
            matched.append(pattern)

    print("\nVisit ID:", row["visit_id"])

    print("Complaint:", complaint)

    print("Matched indicators:", matched)


# ============================================================
# 4. SUMMARY
# ============================================================

print("\nSUMMARY")
print("=" * 70)

print("Drowsiness candidates:", len(candidates))

print(
    "Candidates containing sleepy:",
    candidates["chief_complaint"]
    .fillna("")
    .str.contains(r"\bsleepy\b", case=False, regex=True)
    .sum()
)
