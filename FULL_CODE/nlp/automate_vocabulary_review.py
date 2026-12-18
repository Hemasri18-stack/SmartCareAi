
from pathlib import Path
import pandas as pd


# --------------------------------------------------
# 1. FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_vocabulary_review.csv"
)

OUTPUT_FILE = (
    BASE_DIR / "reports" /
    "altered_sensorium_vocabulary_review_autofilled.csv"
)


# --------------------------------------------------
# 2. APPROVED VOCABULARY CANDIDATES
# --------------------------------------------------

APPROVE = "APPROVE"
UNCERTAIN = "UNCERTAIN"

review_rules = {

    # CONFUSION
    "ajeeb baatein kar rahi hai":
        ("confusion", APPROVE, None),

    "talking irrelevant":
        ("confusion", APPROVE, None),

    "ajeeb baatein kar rahe hai":
        ("confusion", APPROVE, None),

    "behki behki baatein kar raha h":
        ("confusion", APPROVE, None),

    "confused h ulta seedha bol raha hai":
        ("confusion", APPROVE, None),

    "confused hai ulta seedha bol rahe hai":
        ("confusion", APPROVE, None),

    "confused since morning":
        ("confusion", APPROVE, None),

    # DISORIENTATION
    "kisi ko pehchaan nahi raha":
        ("disorientation", APPROVE, None),

    "evarini gurthu pattatledu":
        ("disorientation", APPROVE, None),

    "evarini gurthu pattatledu spruha tappindi":
        ("disorientation", UNCERTAIN, None),

    "kisi ko pehchaan nahi rahi":
        ("disorientation", APPROVE, None),

    "not recognising family members":
        ("disorientation", APPROVE, None),

    # DROWSINESS
    "tarpor theke ghumiye achhe":
        ("drowsiness", APPROVE, None),

    "sleepy since the fit":
        ("drowsiness", APPROVE, None),

    "drowsy after that":
        ("drowsiness", APPROVE, None),

    "appat nunchi mattuga undi":
        ("drowsiness", UNCERTAIN, None),

    "appuram adhukku apram mayakkamaa irukku":
        ("drowsiness", UNCERTAIN, None),

    "jhatke aale hote tevhapasun sust aahe":
        ("drowsiness", APPROVE, None),

    "tab se neend mein hai":
        ("drowsiness", APPROVE, None),

    "tab se neend min hai":
        ("drowsiness", APPROVE, "tab se neend mein hai"),

    "tab se sust pada hai":
        ("drowsiness", APPROVE, None),

    "tab se sust padi hai":
        ("drowsiness", APPROVE, None),

    "uske baad se sust hai":
        ("drowsiness", APPROVE, None),

    # MEMORY DISTURBANCE
    "ab kuch yaad nahi":
        ("memory_disturbance", APPROVE, None),

    # REDUCED RESPONSE
    "neend mein hai bulane par halka jawab":
        ("reduced_response", APPROVE, None),

    "drowsy but answers when called":
        ("reduced_response", APPROVE, None),

    "not fully awake after fits":
        ("reduced_response", APPROVE, None),

    "not fuully awake after fiits":
        ("reduced_response", APPROVE,
         "not fully awake after fits"),

    "nt fully awwake after fits":
        ("reduced_response", APPROVE,
         "not fully awake after fits"),

    # UNCERTAIN REGIONAL EXPRESSION
    "mayakkamaa irukkaanga pesala":
        ("uncertain", UNCERTAIN, None),

    # UNRESPONSIVE
    "not responding":
        ("unresponsive", APPROVE, None),

    "aankh nahi khol rahe behosh":
        ("unresponsive", APPROVE, None),

    "aankh nai khol raha behosh":
        ("unresponsive", APPROVE, None),

    "behosh hai jawab nahi de rahe":
        ("unresponsive", APPROVE, None),

    "gyan nei":
        ("unresponsive", UNCERTAIN, None),

    "hosh mein nahi hai":
        ("unresponsive", APPROVE, None),

    "hosh nahi hai kuch bol nahi rahi":
        ("unresponsive", APPROVE, None),

    "shuddh nahi":
        ("unresponsive", UNCERTAIN, None),

    "spruha ledu":
        ("unresponsive", UNCERTAIN, None),

    "unresponsive not opening eyes":
        ("unresponsive", APPROVE, None),

    "unresponsive not opning eyes":
        ("unresponsive", APPROVE,
         "unresponsive not opening eyes"),

    "unresponsive nt opening eys":
        ("unresponsive", APPROVE,
         "unresponsive not opening eyes"),
}


# --------------------------------------------------
# 3. REVIEW NOTES
# --------------------------------------------------

def get_note(concept, decision, correction):

    if decision == UNCERTAIN:
        return (
            "Requires additional language or contextual "
            "verification. Exclude from active vocabulary "
            "until reviewed."
        )

    if correction:
        return (
            "Approved with spelling correction. "
            "Original source phrase is preserved separately."
        )

    notes = {
        "confusion":
            "Candidate expression for confusion or "
            "incoherent speech; requires contextual interpretation.",

        "disorientation":
            "Expression indicates possible failure to "
            "recognise familiar people.",

        "drowsiness":
            "Candidate expression for drowsiness or "
            "reduced alertness; context must be considered.",

        "memory_disturbance":
            "Possible memory disturbance; requires "
            "contextual assessment.",

        "reduced_response":
            "Expression indicates reduced responsiveness "
            "rather than necessarily complete unresponsiveness.",

        "unresponsive":
            "Expression indicates possible unresponsiveness; "
            "contextual assessment required."
    }

    return notes.get(concept, "Requires contextual review.")


# --------------------------------------------------
# 4. LOAD AND VALIDATE
# --------------------------------------------------

print("Loading vocabulary review file...")

df = pd.read_csv(INPUT_FILE, encoding="utf-8-sig")

required_columns = [
    "normalized_phrase",
    "clinical_concept",
    "approved_phrase",
    "approved_concept",
    "review_decision",
    "review_notes",
    "writing_scripts"
]

missing_columns = [
    col for col in required_columns if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

print("Total vocabulary entries:", len(df))


# --------------------------------------------------
# 5. AUTOMATIC REVIEW
# --------------------------------------------------

approved_count = 0
uncertain_count = 0
preserved_count = 0
encoding_count = 0

for index, row in df.iterrows():

    phrase = str(row["normalized_phrase"]).strip()

    existing_decision = str(
        row["review_decision"]
    ).strip().upper()

    script = str(row["writing_scripts"]).strip().lower()

    # Preserve existing manual decisions, except
    # Devanagari entries requiring encoding verification.
    if script == "devanagari":

        df.at[index, "approved_phrase"] = ""

        df.at[index, "approved_concept"] = str(
            row["clinical_concept"]
        )

        df.at[index, "review_decision"] = UNCERTAIN

        df.at[index, "review_notes"] = (
            "Devanagari encoding requires verification. "
            "Do not integrate until original Unicode text "
            "has been recovered and checked."
        )

        uncertain_count += 1
        encoding_count += 1
        continue

    if existing_decision not in ("", "NAN", "PENDING"):
        preserved_count += 1
        continue

    rule = review_rules.get(phrase)

    if rule is None:
        continue

    concept, decision, correction = rule

    df.at[index, "approved_concept"] = concept
    df.at[index, "review_decision"] = decision

    if decision == APPROVE:

        df.at[index, "approved_phrase"] = (
            correction if correction else phrase
        )

        approved_count += 1

    else:

        df.at[index, "approved_phrase"] = ""
        uncertain_count += 1

    df.at[index, "review_notes"] = get_note(
        concept, decision, correction
    )


# --------------------------------------------------
# 6. SAVE NEW FILE
# --------------------------------------------------

df.to_csv(
    OUTPUT_FILE,
    index=False,
    encoding="utf-8-sig"
)


# --------------------------------------------------
# 7. SUMMARY
# --------------------------------------------------

print("\n========== REVIEW SUMMARY ==========")

print("Total entries:", len(df))
print("Newly approved:", approved_count)
print("Marked uncertain:", uncertain_count)
print("Existing decisions preserved:", preserved_count)
print("Devanagari entries requiring encoding review:",
      encoding_count)

print(
    "Still pending:",
    (df["review_decision"].astype(str).str.upper()
     == "PENDING").sum()
)

print("\nSaved output:")
print(OUTPUT_FILE)

print("\nOriginal review file was not modified.")
