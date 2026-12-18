
import re
from collections import Counter
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# 1. File paths
# --------------------------------------------------

CURRENT_DIR = Path(__file__).resolve().parent

INPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "additional_lethargy_vocabulary_candidates.csv"
)

OUTPUT_FILE = (
    CURRENT_DIR
    / "reports"
    / "weakness_vocabulary_frequency.csv"
)


# --------------------------------------------------
# 2. Load weakness records
# --------------------------------------------------

df = pd.read_csv(INPUT_FILE)

weak_records = df[
    df["matched_terms"].str.contains(
        r"\bWEAK\b",
        na=False,
        regex=True
    )
].copy()

print("\nWEAKNESS VOCABULARY ANALYSIS")
print("=" * 75)

print("Total weakness complaints:", len(weak_records))


# --------------------------------------------------
# 3. Tokenize complaint text
# --------------------------------------------------

def tokenize(text):

    text = str(text).casefold()

    # Preserve English and Unicode-language words.
    return re.findall(r"[^\W_]+", text, flags=re.UNICODE)


unigram_counts = Counter()
bigram_counts = Counter()
trigram_counts = Counter()


# --------------------------------------------------
# 4. Extract n-grams
# --------------------------------------------------

for complaint in weak_records["chief_complaint"].fillna(""):

    tokens = tokenize(complaint)

    unigram_counts.update(tokens)

    bigram_counts.update(
        zip(tokens, tokens[1:])
    )

    trigram_counts.update(
        zip(tokens, tokens[1:], tokens[2:])
    )


# --------------------------------------------------
# 5. Build frequency report
# --------------------------------------------------

results = []

for word, count in unigram_counts.most_common(100):

    results.append({
        "type": "UNIGRAM",
        "expression": word,
        "frequency": count
    })


for phrase, count in bigram_counts.most_common(100):

    results.append({
        "type": "BIGRAM",
        "expression": " ".join(phrase),
        "frequency": count
    })


for phrase, count in trigram_counts.most_common(100):

    results.append({
        "type": "TRIGRAM",
        "expression": " ".join(phrase),
        "frequency": count
    })


result_df = pd.DataFrame(results)

result_df.to_csv(
    OUTPUT_FILE,
    index=False
)


# --------------------------------------------------
# 6. Display frequent vocabulary
# --------------------------------------------------

print("\nTOP 40 WORDS")
print("-" * 75)

for word, count in unigram_counts.most_common(40):

    print(f"{word:30s} {count}")


print("\nTOP 40 TWO-WORD PHRASES")
print("-" * 75)

for phrase, count in bigram_counts.most_common(40):

    print(f"{' '.join(phrase):40s} {count}")


print("\nTOP 40 THREE-WORD PHRASES")
print("-" * 75)

for phrase, count in trigram_counts.most_common(40):

    print(f"{' '.join(phrase):50s} {count}")


# --------------------------------------------------
# 7. Save report
# --------------------------------------------------

print("\nFrequency report saved to:")
print(OUTPUT_FILE)
