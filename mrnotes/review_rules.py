"""리뷰와 영화 제목 검증 규칙."""
import re
import unicodedata

MAX_REVIEW_CHARS = 500
MAX_TITLE_CHARS = 100
_SPACES = re.compile(r"\s+")


class InvalidInput(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def _squash(text: str) -> str:
    return _SPACES.sub(" ", unicodedata.normalize("NFC", text)).strip()


def normalize_title(title: str) -> str:
    title = _squash(title or "")
    if not title:
        raise InvalidInput("empty_title")
    if len(title) > MAX_TITLE_CHARS:
        raise InvalidInput("title_too_long")
    return title


def check_review(text: str, existing: list[str]) -> str:
    """검증을 통과한 리뷰(앞뒤 공백 제거)를 돌려준다. 실패하면 InvalidInput."""
    text = unicodedata.normalize("NFC", text or "").strip()
    if not text:
        raise InvalidInput("empty")
    if len(text) > MAX_REVIEW_CHARS:
        raise InvalidInput("too_long")
    key = _squash(text).casefold()
    if any(_squash(e).casefold() == key for e in existing):
        raise InvalidInput("duplicate")
    return text
