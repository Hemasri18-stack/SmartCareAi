
import re
import unicodedata
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\altered_sensorium_unseen_audit.csv"
)


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


CONCEPT_PATTERNS = {

    "SUN​​KEN_EYES": [
        r"\beyes sunken\b",
        r"\baankhen dhans",
        r"\baankh(?:en)? andar dhans",
        r"आँख.{0,15}धँस",
        r"kann.{0,20}vizhund",
    ],

    "POOR_FLUID_INTAKE": [
        r"\bpaani nahi pee",
        r"\bpani nahi pee",
        r"\bnot drinking water\b",
        r"\bthanni kudikkala\b",
    ],

    "POOR_FEEDING": [
        r"\bdoodh nahi pee",
        r"\bnot taking feeds?\b",
        r"\bfeed nhi le",
        r"\bmaa ka doodh nahi pee",
    ],

    "REDUCED_URINE_OUTPUT": [
        r"\bpeshab bahut kam\b",
        r"\bpeshab bhot kam\b",
        r"\bvery little urine\b",
        r"\bpassing vry little urine\b",
    ],

    "DELAYED_SKIN_RECOIL": [
        r"\bskin goes back very slowly\b",
        r"\bslowly when pinched\b",
    ],

    "VOMITING": [
        r"\bulti\b",
        r"\bvomit",
        r"उल्टी",
    ],

    "DIARRHOEA": [
        r"\bdast\b",
        r"\bloose motion",
        r"\bdiarr",
        r"\bwatery stool",
        r"दस्त",
    ],
}


def main():

    df = pd.read_csv(INPUT_FILE)

    df["normalized"] = (
        df["chief_complaint"]
        .fillna("")
        .map(normalize_text)
    )

    target = df[
        (df["red_flags"].fillna("").astype(str)
         == "RF_CHILD_DANGER_SIGNS;RF_SEVERE_DEHYDRATION")
        & (df["triage_level"].astype(str) == "2")
        & (df["true_emergency"].astype(str) == "1")
    ].copy()

    print("\nDEHYDRATION CONCEPT AUDIT")
    print("=" * 80)

    print("High-risk records:", len(target))

    for concept, patterns in CONCEPT_PATTERNS.items():

        matched = target["normalized"].apply(
            lambda text: any(
                re.search(pattern, text)
                for pattern in patterns
            )
        )

        print(
            f"\n{concept}: {matched.sum()} / {len(target)}"
        )

        for complaint in target.loc[
            matched, "chief_complaint"
        ]:
            print("  -", complaint)

    print("\nCONCEPT OVERLAP")
    print("-" * 80)

    concept_matrix = pd.DataFrame(index=target.index)

    for concept, patterns in CONCEPT_PATTERNS.items():

        concept_matrix[concept] = target["normalized"].apply(
            lambda text: any(
                re.search(pattern, text)
                for pattern in patterns
            )
        )

    print(
        concept_matrix.sum(axis=1)
        .value_counts()
        .sort_index()
        .to_string()
    )


if __name__ == "__main__":
    main()
