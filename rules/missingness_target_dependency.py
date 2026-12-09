
import pandas as pd
import numpy as np
from pathlib import Path

# --------------------------------------------------
# 1. Dataset configuration
# --------------------------------------------------

DATASETS = {
    "Train": Path(
        r"E:\zenith\data\final_experiment\final_train.csv"
    ),
    "Policy_Development": Path(
        r"E:\zenith\data\final_experiment\policy_development.csv"
    ),
    "Final_Test": Path(
        r"E:\zenith\data\final_experiment\final_test.csv"
    )
}

OUTPUT_DIR = Path(
    r"E:\zenith\models\final_test_results\missingness_dependency"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CRITICAL_FEATURES = [
    "systolic_bp",
    "diastolic_bp",
    "heart_rate",
    "respiratory_rate",
    "temperature_c",
    "spo2",
    "gcs_total"
]

TARGET = "triage_acuity"

all_summary = []
all_feature_summary = []
all_class_distribution = []

# --------------------------------------------------
# 2. Analyse each dataset split
# --------------------------------------------------

for split_name, file_path in DATASETS.items():

    print("\n" + "=" * 65)
    print("ANALYSING:", split_name)
    print("=" * 65)

    df = pd.read_csv(file_path)

    required = CRITICAL_FEATURES + [TARGET]

    missing_columns = [
        col for col in required
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{split_name}: Missing columns {missing_columns}"
        )

    # Identify missingness
    df["missing_measurement_count"] = (
        df[CRITICAL_FEATURES].isna().sum(axis=1)
    )

    df["missingness_status"] = np.where(
        df["missing_measurement_count"] == 0,
        "Complete",
        "Incomplete"
    )

    # --------------------------------------------------
    # 3. Overall missingness by split
    # --------------------------------------------------

    total = len(df)

    incomplete = (
        df["missingness_status"] == "Incomplete"
    ).sum()

    incomplete_percentage = (
        incomplete / total
    ) * 100

    print("Total patients:", total)
    print("Incomplete patients:", incomplete)
    print(
        "Incomplete percentage:",
        round(incomplete_percentage, 2)
    )

    all_summary.append({
        "Split": split_name,
        "Total_Patients": total,
        "Incomplete_Patients": incomplete,
        "Incomplete_Percentage": incomplete_percentage
    })

    # --------------------------------------------------
    # 4. Missingness status by ESI class
    # --------------------------------------------------

    contingency = pd.crosstab(
        df[TARGET],
        df["missingness_status"]
    ).reindex(
        index=[1, 2, 3, 4, 5],
        columns=["Complete", "Incomplete"],
        fill_value=0
    )

    print("\nMissingness counts by ESI:")
    print(contingency)

    percentages = contingency.div(
        contingency.sum(axis=1),
        axis=0
    ) * 100

    print("\nIncomplete percentage within each ESI:")
    print(percentages["Incomplete"].round(2))

    for acuity in [1, 2, 3, 4, 5]:

        all_class_distribution.append({
            "Split": split_name,
            "ESI": acuity,
            "Complete_Count": contingency.loc[
                acuity, "Complete"
            ],
            "Incomplete_Count": contingency.loc[
                acuity, "Incomplete"
            ],
            "Incomplete_Percentage": percentages.loc[
                acuity, "Incomplete"
            ]
        })

    # --------------------------------------------------
    # 5. Feature-specific missingness by ESI
    # --------------------------------------------------

    feature_missingness = (
        df.groupby(TARGET)[CRITICAL_FEATURES]
        .apply(lambda group: group.isna().mean() * 100)
    )

    print("\nFeature missingness percentage by ESI:")
    print(feature_missingness.round(2))

    for acuity in [1, 2, 3, 4, 5]:

        for feature in CRITICAL_FEATURES:

            all_feature_summary.append({
                "Split": split_name,
                "ESI": acuity,
                "Feature": feature,
                "Missing_Percentage":
                    feature_missingness.loc[
                        acuity, feature
                    ]
            })

# --------------------------------------------------
# 6. Save results
# --------------------------------------------------

summary_df = pd.DataFrame(all_summary)

class_df = pd.DataFrame(all_class_distribution)

feature_df = pd.DataFrame(all_feature_summary)

summary_df.to_csv(
    OUTPUT_DIR / "overall_missingness_by_split.csv",
    index=False
)

class_df.to_csv(
    OUTPUT_DIR / "missingness_by_esi_and_split.csv",
    index=False
)

feature_df.to_csv(
    OUTPUT_DIR / "feature_missingness_by_esi.csv",
    index=False
)

print("\n" + "=" * 65)
print("OVERALL MISSINGNESS COMPARISON")
print("=" * 65)

print(summary_df.round(2).to_string(index=False))

print("\nAnalysis completed successfully.")
print("Results saved to:", OUTPUT_DIR)
