"""Forgetting-risk model (scikit-learn).

Until a student has enough real history, the model is trained on synthetic
data generated from the Ebbinghaus forgetting curve  R = exp(-t / S),
where stability S grows with quiz score, revisions and study time, and
shrinks with topic difficulty. The classifier learns P(forgotten).
"""
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier

FEATURES = ["days_since", "quiz_score", "revisions", "minutes", "difficulty"]
_model = None


def _synthetic(n=5000, seed=42):
    rng = np.random.default_rng(seed)
    days = rng.integers(0, 30, n)
    score = rng.uniform(0.2, 1.0, n)
    revs = rng.integers(0, 8, n)
    mins = rng.integers(10, 300, n)
    diff = rng.integers(1, 4, n)
    stability = 6 * (0.5 + score) * (1 + 0.6 * revs) * (1 + mins / 150) / (0.6 + 0.4 * diff)
    p_forget = 1 - np.exp(-(days + 1) / stability)
    y = (rng.random(n) < p_forget).astype(int)
    return np.column_stack([days, score, revs, mins, diff]), y


def get_model():
    global _model
    if _model is None:
        X, y = _synthetic()
        _model = GradientBoostingClassifier(n_estimators=120, max_depth=3, random_state=0).fit(X, y)
    return _model


def predict_risk(rows):
    """rows: list of dicts with FEATURES keys -> array of forgetting probabilities (0-1)."""
    X = np.array([[r[f] for f in FEATURES] for r in rows], dtype=float)
    return get_model().predict_proba(X)[:, 1]


def risk_label(p):
    return "High" if p >= 0.70 else "Medium" if p >= 0.40 else "Low"
