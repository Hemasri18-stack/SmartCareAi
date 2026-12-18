
import pandas as pd
from pathlib import Path

# Step 1: Define the dataset location
DATA_DIR = Path(r"E:\zenith\data")

# Step 2: Load the training dataset
train = pd.read_csv(DATA_DIR / "train.csv")

# Step 3: Calculate missing values
print("\nMISSING VALUE ANALYSIS")

missing_count = train.isnull().sum()

missing_percentage = train.isnull().mean() * 100

# Step 4: Create a summary table
missing_summary = pd.DataFrame({
    "Missing_Count": missing_count,
    "Missing_Percentage": missing_percentage
})

# Step 5: Display only columns with missing values
missing_summary = missing_summary[
    missing_summary["Missing_Count"] > 0
].sort_values(
    by="Missing_Percentage",
    ascending=False
)

print(missing_summary.round(2))

# Step 6: Analyse pain score
print("\nPAIN SCORE ANALYSIS")

print(
    "Records with pain_score = -1:",
    (train["pain_score"] == -1).sum()
)

# ==========================================
# PHASE 1.4: MISSINGNESS VS TRIAGE ACUITY
# ==========================================

# Create indicators for missing clinical measurements

train["sbp_missing"] = train["systolic_bp"].isnull().astype(int)

train["dbp_missing"] = train["diastolic_bp"].isnull().astype(int)

train["rr_missing"] = train["respiratory_rate"].isnull().astype(int)

train["temperature_missing"] = train["temperature_c"].isnull().astype(int)

# Pain score uses -1 as its missing-value indicator
train["pain_missing"] = (train["pain_score"] == -1).astype(int)


# Calculate missingness percentage for each acuity class

missing_by_acuity = train.groupby("triage_acuity")[
    [
        "sbp_missing",
        "dbp_missing",
        "rr_missing",
        "temperature_missing",
        "pain_missing"
    ]
].mean() * 100

print("\nMISSINGNESS BY TRIAGE ACUITY (%)")

print(missing_by_acuity.round(2))

print("\nCOMPLETE MISSINGNESS TABLE")

print(
    missing_by_acuity.to_string()
)

# ==========================================
# PHASE 1.5: MISSINGNESS PATTERN ANALYSIS
# ==========================================

missing_features = [
    "sbp_missing",
    "rr_missing",
    "temperature_missing",
    "pain_missing"
]

# Combine missingness indicators into a pattern
train["missingness_pattern"] = (
    train[missing_features]
    .astype(str)
    .agg("".join, axis=1)
)

# Count each pattern for every acuity class
pattern_analysis = pd.crosstab(
    train["missingness_pattern"],
    train["triage_acuity"]
)

print("\nMISSINGNESS PATTERNS VS TRIAGE ACUITY")
print(pattern_analysis.to_string())

# Calculate the percentage distribution
pattern_percentages = pd.crosstab(
    train["missingness_pattern"],
    train["triage_acuity"],
    normalize="index"
) * 100

print("\nACUITY DISTRIBUTION WITHIN EACH PATTERN (%)")
print(pattern_percentages.round(2).to_string())

# ==========================================
# PHASE 1.6: TRAIN VS TEST PATTERN ANALYSIS
# ==========================================

import pandas as pd
from pathlib import Path

DATA_DIR = Path(r"E:\zenith\data")

# Load test dataset
test = pd.read_csv(DATA_DIR / "test.csv")

missing_features = [
    "sbp_missing",
    "rr_missing",
    "temperature_missing",
    "pain_missing"
]

# Generate missingness indicators
def create_missingness_pattern(df):

    pattern_df = pd.DataFrame(index=df.index)

    pattern_df["sbp_missing"] = (
        df["systolic_bp"].isnull().astype(int)
    )

    pattern_df["rr_missing"] = (
        df["respiratory_rate"].isnull().astype(int)
    )

    pattern_df["temperature_missing"] = (
        df["temperature_c"].isnull().astype(int)
    )

    pattern_df["pain_missing"] = (
        df["pain_score"].eq(-1).astype(int)
    )

    return pattern_df.astype(str).agg("".join, axis=1)


# Generate patterns separately
train_patterns = create_missingness_pattern(train)
test_patterns = create_missingness_pattern(test)

# Compare pattern percentages
comparison = pd.DataFrame({
    "Train_Percentage": (
        train_patterns.value_counts(normalize=True) * 100
    ),
    "Test_Percentage": (
        test_patterns.value_counts(normalize=True) * 100
    )
}).fillna(0)

print("\nTRAIN VS TEST MISSINGNESS PATTERNS (%)")

print(comparison.sort_index().round(2).to_string())
