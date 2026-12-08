"""Train the plaintext model used in the case study (done once, by the AI service, on its own data).

Problem: flag secondary-school students who may need academic support (final grade G3 < 10 of 20),
using information available after the first term.
Data: UCI Student Performance, mathematics course (Cortez, 2008), CC BY 4.0. See data/README.md.

Run:  python case_study/model.py      → writes case_study/model.json and case_study/data/test_students.csv
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

HERE = Path(__file__).parent
FEATURES = {
    "G1": "first-term grade (0–20)",
    "failures": "past class failures (0–3)",
    "absences": "school absences",
    "studytime": "weekly study time (1–4)",
    "goout": "going out with friends (1–5)",
    "higher": "wants higher education (yes = 1)",
    "schoolsup": "extra school support (yes = 1)",
    "freetime": "free time after school (1–5)",
}


def load():
    d = pd.read_csv(HERE / "data" / "student-mat.csv")
    X = d[list(FEATURES)].copy()
    for c in X.columns:
        if not pd.api.types.is_numeric_dtype(X[c]):
            X[c] = (X[c] == "yes").astype(int)
    y = (d["G3"] < 10).astype(int)
    return X.astype(float), y, d


def main():
    X, y, raw = load()
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    mean, std = Xtr.mean(), Xtr.std()
    model = LogisticRegression(max_iter=1000).fit((Xtr - mean) / std, ytr)
    pred = model.predict((Xte - mean) / std)
    out = {
        "features": FEATURES,
        "mean": mean.round(6).tolist(),
        "std": std.round(6).tolist(),
        "coef": np.round(model.coef_[0], 6).tolist(),
        "intercept": round(float(model.intercept_[0]), 6),
        "threshold": 0.5,
        "metrics": {
            "test_students": int(len(yte)),
            "accuracy": round(float(accuracy_score(yte, pred)), 4),
            "precision": round(float(precision_score(yte, pred)), 4),
            "recall": round(float(recall_score(yte, pred)), 4),
            "at_risk_share": round(float(y.mean()), 4),
        },
        "data": "UCI Student Performance (mathematics), Cortez 2008, CC BY 4.0, doi:10.24432/C5TG7T",
    }
    (HERE / "model.json").write_text(json.dumps(out, indent=2))
    test = Xte.copy()
    test.insert(0, "student_id", Xte.index)
    test["at_risk_actual"] = yte.values
    test["G3"] = raw.loc[Xte.index, "G3"].values
    test.to_csv(HERE / "data" / "test_students.csv", index=False)
    print(json.dumps(out["metrics"], indent=2))


if __name__ == "__main__":
    main()
