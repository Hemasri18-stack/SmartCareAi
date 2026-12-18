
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


SEARCH_TERMS = [

    "sleep",
    "sleepy",
    "sleeping",
    "asleep",
    "wake",
    "waking",
    "awake",
    "awaken",
    "arouse",
    "conscious",
    "unconscious",
    "hosh",
    "behosh",
    "sust",
    "सुस्त",
    "सो",
    "जाग",
    "नींद",
    "nind",
    "neend",
    "aankh",
    "eyes",
    "opening eyes",
    "respond",
    "response",
    "voice",
    "shout",
    "stimulation",
    "dull",
    "lethargic",

]


def main():

    df = pd.read_csv(INPUT_FILE)

    df["normalized"] = (
        df["chief_complaint"]
        .fillna("")
        .map(normalize_text)
    )

    print("\nBROAD IMPAIRED AROUSAL VOCABULARY INVESTIGATION")
    print("=" * 75)

    print("Total records:", len(df))

    for term in SEARCH_TERMS:

        pattern = re.compile(
            r"(?<!\w)" + re.escape(term) + r"(?!\w)"
        )

        mask = df["normalized"].map(
            lambda text: bool(pattern.search(text))
        )

        matches = df.loc[mask]

        print(f"\nTerm: {term}")
        print("Frequency:", len(matches))

        if len(matches):

            for _, row in matches.head(5).iterrows():

                print(
                    " -",
                    row["visit_id"],
                    ":",
                    row["chief_complaint"]
                )


if __name__ == "__main__":
    main()
