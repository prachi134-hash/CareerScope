"""Compare scoring weights against your own hand-made labels.

labels.csv columns: resume_file, jd_file, label
(label: strong, partial or poor)
Files live in evaluation/data/. Resumes can be .pdf or .txt,
job descriptions .txt.
"""
import csv
from pathlib import Path

import pandas as pd

from app.services.matcher import jd_components
from app.services.resume_parser import extract_text

HERE = Path(__file__).parent
LABELS = {"poor": 0, "partial": 1, "strong": 2}


def read_text(name):
    path = HERE / "data" / name
    if path.suffix.lower() == ".pdf":
        with open(path, "rb") as f:
            return extract_text(f)
    return path.read_text(encoding="utf-8")


def main():
    rows = []
    with open(HERE / "labels.csv", newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            overlap, similarity, raw, *_ = jd_components(
                read_text(r["resume_file"]),
                read_text(r["jd_file"])
            )
            rows.append({
                "label": LABELS[r["label"].strip().lower()],
                "overlap": overlap,
                "similarity": similarity,
                "raw": raw,
            })

    df = pd.DataFrame(rows)
    print(f"{len(df)} labeled pairs\n")

    print("Weight on skill overlap -> Spearman rank correlation with your labels (1.0 = perfect order)")
    for w in (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0):
        score = w * df["overlap"] + (1 - w) * df["similarity"]
        print(f"  {w:.1f}   {score.corr(df['label'], method='spearman'):.3f}")

    print("\nMean raw cosine similarity by label (0 poor, 1 partial, 2 strong):")
    print(df.groupby("label")["raw"].mean().round(3).to_string())


if __name__ == "__main__":
    main()
