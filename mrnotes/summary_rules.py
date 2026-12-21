"""LLM 요약 결과 검증과 규칙 기반 대체 요약."""

MAX_ITEMS = 3
QUOTE_CHARS = 40


class MalformedSummary(ValueError):
    """요약 전체 형식이 틀림 (pros/cons 목록이 없음 등)."""


def validate_summary(raw, reviews: list[dict]) -> dict:
    raise NotImplementedError


def fallback_summary(reviews: list[dict]) -> dict:
    raise NotImplementedError
