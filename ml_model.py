"""Forgetting-risk model (scikit-learn).

The model is trained on data/forgetting_data.csv. These records are synthetic,
generated from the Ebbinghaus forgetting curve R = exp(-t / S), not collected
from real students.
"""
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier

FEATURES = ["days_since", "quiz_score", "revisions", "minutes", "difficulty"]
DATA = Path(__file__).with_name("data") / "forgetting_data.csv"
_model = None


def load_data():
    """Read the training records (synthetic, see module docstring) from the CSV."""
    d = np.loadtxt(DATA, delimiter=",", skiprows=1)
    return d[:, :-1], d[:, -1].astype(int)


def get_model():
    global _model
    if _model is None:
        X, y = load_data()
        _model = GradientBoostingClassifier(n_estimators=120, max_depth=3, random_state=0).fit(X, y)
    return _model


def predict_risk(rows):
    """rows: list of dicts with FEATURES keys -> array of forgetting probabilities (0-1)."""
    X = np.array([[r[f] for f in FEATURES] for r in rows], dtype=float)
    return get_model().predict_proba(X)[:, 1]


def risk_label(p):
    return "High" if p >= 0.70 else "Medium" if p >= 0.40 else "Low"
