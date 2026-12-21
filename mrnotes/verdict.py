"""영화별 평가 계산 규칙."""

MIN_REVIEWS = 3
POSITIVE_THRESHOLD = 0.7
NEGATIVE_THRESHOLD = 0.3


def movie_verdict(labels: list[str]) -> dict:
    raise NotImplementedError
