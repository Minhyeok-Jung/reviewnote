"""리뷰와 영화 제목 검증 규칙."""

MAX_REVIEW_CHARS = 500


class InvalidInput(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def normalize_title(title: str) -> str:
    raise NotImplementedError


def check_review(text: str, existing: list[str]) -> str:
    raise NotImplementedError
