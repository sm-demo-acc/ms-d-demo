"""Manual evaluation metrics (accuracy, precision/recall/F1, confusion matrix).

Computed with plain pandas — no sklearn — so every number is auditable.
Predictions below the confidence threshold are expected to arrive already
relabeled as "Unklassifiziert" by `classifier.apply_threshold`.
"""

from __future__ import annotations

import pandas as pd


def accuracy(y_true: list[str], y_pred: list[str]) -> float:
    """Fraction of predictions that match the ground truth."""
    if not y_true:
        return 0.0
    correct = sum(t == p for t, p in zip(y_true, y_pred))
    return correct / len(y_true)


def confusion_matrix(
    y_true: list[str], y_pred: list[str], labels: list[str]
) -> pd.DataFrame:
    """Confusion matrix as a DataFrame: rows = true labels, columns =
    predicted labels. `labels` fixes the row order; predicted-only labels
    (e.g. "Unklassifiziert") are appended as extra columns."""
    pred_labels = labels + sorted(set(y_pred) - set(labels))
    matrix = pd.DataFrame(0, index=labels, columns=pred_labels, dtype=int)
    for t, p in zip(y_true, y_pred):
        matrix.loc[t, p] += 1
    matrix.index.name = "Wahr"
    matrix.columns.name = "Vorhergesagt"
    return matrix


def per_category_metrics(
    y_true: list[str], y_pred: list[str], labels: list[str]
) -> pd.DataFrame:
    """Precision, recall and F1 per category plus support (true count).

    precision = TP / (TP + FP), recall = TP / (TP + FN); a zero denominator
    yields 0.0 rather than NaN so the table stays readable.
    """
    rows = []
    for label in labels:
        tp = sum(t == label and p == label for t, p in zip(y_true, y_pred))
        fp = sum(t != label and p == label for t, p in zip(y_true, y_pred))
        fn = sum(t == label and p != label for t, p in zip(y_true, y_pred))
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
        rows.append(
            {
                "Kategorie": label,
                "Precision": round(precision, 3),
                "Recall": round(recall, 3),
                "F1": round(f1, 3),
                "Anzahl (wahr)": tp + fn,
            }
        )
    return pd.DataFrame(rows).set_index("Kategorie")
