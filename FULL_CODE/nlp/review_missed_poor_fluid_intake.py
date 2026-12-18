
import pandas as pd


INPUT_FILE = (
    r"FULL_CODE\nlp\reports"
    r"\dehydration_manual_annotation_template.csv"
)

TARGET_IDS = [
    "OPD-7Z923XDM",
    "OPD-OIE5SHQM",
    "OPD-7ZKJ74U9",
]


def main():

    df = pd.read_csv(INPUT_FILE)

    print("\nMISSED POOR FLUID INTAKE: CONTEXT REVIEW")
    print("=" * 85)

    for visit_id in TARGET_IDS:

        record = df[df["visit_id"] == visit_id]

        if record.empty:
            print("\nRecord not found:", visit_id)
            continue

        row = record.iloc[0]

        print("\nVISIT ID:", visit_id)
        print("-" * 85)

        print("Complaint:", row["chief_complaint"])

        print("Existing poor fluid intake match:",
              row["POOR_FLUID_INTAKE"])

        print("Existing poor feeding match:",
              row["POOR_FEEDING"])

        print("Poor fluid intake manual annotation:",
              row.get("POOR_FLUID_INTAKE_manual", ""))

        print("Poor feeding manual annotation:",
              row.get("POOR_FEEDING_manual", ""))


if __name__ == "__main__":
    main()
