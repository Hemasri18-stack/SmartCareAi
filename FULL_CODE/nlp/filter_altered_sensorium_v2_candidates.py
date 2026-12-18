
from pathlib import Path
import pandas as pd
import re


BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"

INPUT_FILE = REPORT_DIR / "altered_sensorium_v2_candidates.csv"

OUTPUT_FILE = (
    REPORT_DIR / "altered_sensorium_v2_filtered_candidates.csv"
)


# Expressions that may directly describe altered sensorium.
# These are review cues, not a validated medical vocabulary.

DIRECT_EVIDENCE = [
    "gyan nei",
    "hosh nahi",
    "behosh",
    "shuddh nahi",
    "spruha ledu",
    "mattuga undi",
    "mayakkamaa irukku",
    "mayakkamaa irukkaanga",
    "neend",
    "sust",
    "drowsy",
    "sleepy",
    "fully awake",
    "fully awwake",
    "not responding",
    "unresponsive",
    "opening eyes",
    "bahki",
    "bahkee",
    "ajeeb baatein",
    "ulta seedha",
    "irrelevant",
    "confused",
    "pehchaan nahi",
    "recognising",
    "not recognising",
    "yaad nahi",
]

# These indicate clinical context but are not sufficient
# on their own to establish altered sensorium.

CONTEXT_ONLY = [
    "fever",
    "bukhar",
    "jvaram",
    "fits",
    "seizure",
    "jerking",
    "insecticide",
    "poison",
    "head injury",
    "sir mein chot",
    "vomiting",
    "ulti",
]


def classify_candidate(phrase):

    text = str(phrase).casefold()

    direct_matches = [
        term for term in DIRECT_EVIDENCE
        if term in text
    ]

    context_matches = [
        term for term in CONTEXT_ONLY
        if term in text
    ]

    if direct_matches:
        return (
            "POTENTIAL_DIRECT_EVIDENCE",
            "; ".join(direct_matches)
        )

    if context_matches:
        return (
            "CONTEXT_ONLY",
            "; ".join(context_matches)
        )

    return (
        "LINGUISTIC_REVIEW_REQUIRED",
        ""
    )


print("Loading candidate expressions...")

df = pd.read_csv(
    INPUT_FILE,
    encoding="utf-8-sig"
)

print("Candidates:", len(df))


results = df["candidate_phrase"].apply(
    classify_candidate
)

df["quality_category"] = [
    result[0] for result in results
]

df["matched_evidence_terms"] = [
    result[1] for result in results
]


df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


print("\n========== CANDIDATE QUALITY FILTER ==========")

print(
    df["quality_category"]
    .value_counts()
    .to_string()
)

print("\nDetailed candidate results:")

print(
    df[
        [
            "candidate_phrase",
            "clinical_concept",
            "quality_category",
            "matched_evidence_terms"
        ]
    ].to_string(index=False)
)

print("\nSaved:")
print(OUTPUT_FILE)

print(
    "\nIMPORTANT: This is a heuristic screening step. "
    "It does not establish clinical validity."
)
