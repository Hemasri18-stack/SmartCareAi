
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_annotation_candidates.csv"
)

OUTPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_manual_annotation_template.csv"
)


CONCEPTS = [
    "SUNKEN_EYES",
    "POOR_FLUID_INTAKE",
    "POOR_FEEDING",
    "REDUCED_URINE_OUTPUT",
    "DELAYED_SKIN_RECOIL",
]


def main():

    df = pd.read_csv(INPUT_FILE)

    # Standardise the concept column name if it contains
    # an invisible character from the earlier script.
    for column in list(df.columns):

        cleaned = (
            column
            .replace("\u200b", "")
            .strip()
        )

        if cleaned != column:
            df.rename(
                columns={column: cleaned},
                inplace=True
            )

    # Create independent manual annotation columns.
    for concept in CONCEPTS:

        annotation_column = concept + "_manual"

        if annotation_column not in df.columns:
            df[annotation_column] = ""

    df["reviewer_notes"] = ""

    df.to_csv(OUTPUT_FILE, index=False)

    print("\nMANUAL ANNOTATION TEMPLATE")
    print("=" * 75)

    print("Total records:", len(df))

    print("\nAnnotation columns:")

    for concept in CONCEPTS:
        print(concept + "_manual")

    print("\nAllowed annotation values:")
    print("EXPLICIT")
    print("AMBIGUOUS")
    print("NOT_PRESENT")
    print("NOT_ASSESSABLE")

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
