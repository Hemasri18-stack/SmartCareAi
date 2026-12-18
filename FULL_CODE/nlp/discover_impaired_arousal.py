import re
import unicodedata


def normalize_text(text):

    text = unicodedata.normalize("NFKC", str(text))
    text = text.casefold()
    text = re.sub(r"\s+", " ", text)

    return text.strip()


DISCOVERY_PHRASES = [

    "patient is difficult to arouse",
    "patient is hard to wake up",
    "patient is difficult to wake",
    "patient cannot be awakened easily",
    "patient wakes up only after repeated stimulation",
    "patient is difficult to awaken",
    "patient is not waking up properly",
    "patient wakes up when called",
    "patient was difficult to arouse yesterday",
    "patient was difficult to arouse but is alert now",

]


print("\nIMPAIRED AROUSAL VOCABULARY DISCOVERY")
print("=" * 75)


for index, complaint in enumerate(DISCOVERY_PHRASES, start=1):

    normalized = normalize_text(complaint)

    print(f"\nDiscovery {index}")
    print("Complaint:", complaint)
    print("Normalized:", normalized)