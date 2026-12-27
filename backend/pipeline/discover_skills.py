
import re
import json
from collections import Counter

import pandas as pd


# --------------------------------------------------
# 1. FILE PATHS AND SETTINGS
# --------------------------------------------------

CSV_PATH = "data/postings.csv"
SKILLS_PATH = "data/skills.json"
OUTPUT_PATH = "data/discovered_candidates.csv"

MIN_FREQUENCY = 20


# --------------------------------------------------
# 2. WORDS TO IGNORE
# --------------------------------------------------

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if",
    "is", "are", "was", "were", "be", "been",
    "being", "to", "of", "in", "on", "at", "by",
    "for", "from", "with", "as", "this", "that",
    "these", "those", "it", "its", "we", "our",
    "you", "your", "they", "their", "he", "she",
    "will", "would", "can", "could", "should",
    "may", "might", "must", "have", "has", "had",
    "do", "does", "did", "not", "no", "yes",
    "all", "any", "some", "more", "most", "other",
    "such", "than", "then", "there", "here",
    "who", "what", "when", "where", "which",
    "while", "about", "into", "through", "within",
    "also", "very", "both", "each", "own"
}


JOB_NOISE = {
    "experience", "team", "work", "working",
    "job", "position", "company", "opportunity",
    "responsibilities", "requirements", "required",
    "qualifications", "ability", "skills",
    "management", "support", "business",
    "services", "service", "development",
    "customer", "communication", "environment",
    "information", "knowledge", "training",
    "years", "degree", "employee", "employees",
    "candidate", "candidates", "role", "career",
    "benefits", "employment", "organization",
    "organizations", "department", "professional"
}


# --------------------------------------------------
# 3. LOAD EXISTING SKILLS
# --------------------------------------------------

def load_skills():

    with open(SKILLS_PATH, "r", encoding="utf-8") as file:
        skills = json.load(file)

    known_terms = set()

    for canonical, aliases in skills.items():

        known_terms.add(canonical.lower())

        for alias in aliases:
            known_terms.add(alias.lower())

    return known_terms


# --------------------------------------------------
# 4. CLEAN DESCRIPTION
# --------------------------------------------------

def clean_description(text):

    if pd.isna(text):
        return ""

    text = str(text).lower()

    text = re.sub(r"<[^>]+>", " ", text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# --------------------------------------------------
# 5. DISCOVER CANDIDATE TERMS
# --------------------------------------------------

def discover_candidates():

    print("Loading job descriptions...")

    df = pd.read_csv(
        CSV_PATH,
        usecols=["description"]
    )

    print("Total job descriptions:", len(df))

    known_terms = load_skills()

    term_counts = Counter()

    for description in df["description"]:

        description = clean_description(description)

        # Extract words while retaining common
        # technical punctuation such as +, # and .
        words = re.findall(
            r"[a-z][a-z0-9+#./-]*",
            description
        )

        # Keep only meaningful words
        filtered_words = [
            word for word in words
            if word not in STOPWORDS
            and word not in JOB_NOISE
            and len(word) > 1
        ]

        # Generate individual words and phrases
        candidates = set(filtered_words)

        for n in (2, 3):

            for i in range(len(filtered_words) - n + 1):

                phrase = " ".join(
                    filtered_words[i:i+n]
                )

                candidates.add(phrase)

        # Count a term once per job description
        for term in candidates:

            if term not in known_terms:
                term_counts[term] += 1

    # Filter frequent candidates
    results = [
        (term, count)
        for term, count in term_counts.items()
        if count >= MIN_FREQUENCY
    ]

    results.sort(
        key=lambda item: item[1],
        reverse=True
    )

    # Save results for manual inspection
    result_df = pd.DataFrame(
        results,
        columns=["candidate_term", "job_count"]
    )

    result_df.to_csv(
        OUTPUT_PATH,
        index=False
    )

    print("\nTOP 100 CANDIDATE TERMS")
    print("-" * 55)

    for term, count in results[:100]:
        print(f"{term:<35} {count}")

    print("\nTotal candidate terms:", len(results))
    print("Results saved to:", OUTPUT_PATH)


# --------------------------------------------------
# 6. MAIN
# --------------------------------------------------

if __name__ == "__main__":
    discover_candidates()
