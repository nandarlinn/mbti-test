"""Turn Likert answers into per-dimension features that the RDR rules reason about."""

from __future__ import annotations

# 5-point scale: Strongly agree .. Strongly disagree
SCALE = (2, 1, 0, -1, -2)

# dimension -> (first letter, second letter, MBTI tie-break letter)
DIMENSIONS = {
    "E-I": ("E", "I", "I"),
    "S-N": ("S", "N", "N"),
    "T-F": ("T", "F", "F"),
    "J-P": ("J", "P", "P"),
}


def dimension_features(questions: list[dict], answers: dict[int, int]) -> dict[str, dict]:
    """Return {dimension: case-dict} for every dimension.

    pct_first is the share (0-100) of the dimension's points that went to the first
    letter. Using a share rather than a raw sum keeps dimensions with different
    question counts comparable. All-neutral answers give 50.
    """
    feats: dict[str, dict] = {}
    for dim, (first, second, tiebreak) in DIMENSIONS.items():
        points = {first: 0, second: 0}
        answered = neutral = 0
        for q in questions:
            if q["dimension"] != dim or q["id"] not in answers:
                continue
            value = answers[q["id"]]
            answered += 1
            if value > 0:
                points[q["agree_trait"]] += value
            elif value < 0:
                points[q["disagree_trait"]] += -value
            else:
                neutral += 1
        total = points[first] + points[second]
        pct_first = round(100 * points[first] / total, 1) if total else 50.0
        feats[dim] = {
            "dimension": dim,
            "first": first,
            "second": second,
            "tiebreak": tiebreak,
            "points_first": points[first],
            "points_second": points[second],
            "pct_first": pct_first,
            "diff": round(abs(pct_first - 50) * 2, 1),
            "answered_count": answered,
            "neutral_count": neutral,
            "neutral_ratio": round(neutral / answered, 3) if answered else 1.0,
        }
    return feats
