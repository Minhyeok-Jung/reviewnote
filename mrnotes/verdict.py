"""영화별 평가 계산 규칙."""

MIN_REVIEWS = 3
POSITIVE_THRESHOLD = 0.7
NEGATIVE_THRESHOLD = 0.3


def movie_verdict(labels: list[str]) -> dict:
    total = len(labels)
    positive = sum(1 for label in labels if label == "긍정")
    ratio = positive / total if total else 0.0
    if total < MIN_REVIEWS:
        verdict = "평가 부족"
    elif ratio >= POSITIVE_THRESHOLD:
        verdict = "호평"
    elif ratio <= NEGATIVE_THRESHOLD:
        verdict = "혹평"
    else:
        verdict = "호불호"
    return {
        "verdict": verdict,
        "total": total,
        "positive": positive,
        "negative": total - positive,
        "positive_ratio": round(ratio, 3),
    }
