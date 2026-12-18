
import re

patterns = {

    "positive": [
        "patient became unconscious",
        "patient was unconscious",
        "patient is unconscious",
        "patient lost consciousness",
        "patient went unconscious",
        "patient fell unconscious",
        "patient fainted",
        "patient passed out",
    ],

    "negative": [
        "patient was not unconscious",
        "patient never became unconscious",
        "patient did not lose consciousness",
        "patient has not fainted",
        "patient denies fainting",
    ],

    "historical": [
        "patient had an episode of unconsciousness yesterday",
        "history of fainting last year",
    ]
}


print("\nLOSS OF CONSCIOUSNESS PATTERN INVESTIGATION")
print("=" * 75)


for category, sentences in patterns.items():

    print(f"\nCATEGORY: {category.upper()}")
    print("-" * 75)

    for sentence in sentences:

        print(sentence)


print("\nTOTAL TEST CASES:",
      sum(len(v) for v in patterns.values()))

print("\nPATTERN INVENTORY COMPLETED")
