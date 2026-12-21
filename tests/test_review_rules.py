import pytest

from mrnotes.review_rules import MAX_REVIEW_CHARS, InvalidInput, check_review, normalize_title


def reason_of(fn, *args):
    with pytest.raises(InvalidInput) as e:
        fn(*args)
    return e.value.reason


def test_blank_review_is_rejected_as_empty():
    assert reason_of(check_review, "   \n ", []) == "empty"


def test_review_over_limit_is_rejected_as_too_long():
    assert reason_of(check_review, "가" * (MAX_REVIEW_CHARS + 1), []) == "too_long"


def test_review_at_limit_is_accepted():
    assert check_review("가" * MAX_REVIEW_CHARS, []) == "가" * MAX_REVIEW_CHARS


def test_same_review_with_spacing_or_case_difference_is_duplicate():
    assert reason_of(check_review, "  정말   GOOD 영화 ", ["정말 good 영화"]) == "duplicate"


def test_review_is_trimmed():
    assert check_review("  재밌다  ", []) == "재밌다"


def test_title_whitespace_is_normalized():
    assert normalize_title("  기생충   (2019) ") == "기생충 (2019)"


def test_blank_title_is_rejected():
    assert reason_of(normalize_title, "   ") == "empty_title"


# --- 서브에이전트 리뷰에서 나온 결함 ---

def test_nfd_hangul_title_matches_nfc_title():
    import unicodedata
    assert normalize_title(unicodedata.normalize("NFD", "기생충")) == "기생충"


def test_nfd_review_is_detected_as_duplicate():
    import unicodedata
    assert reason_of(check_review, unicodedata.normalize("NFD", "재밌다"), ["재밌다"]) == "duplicate"


def test_title_over_limit_is_rejected():
    from mrnotes.review_rules import MAX_TITLE_CHARS
    assert reason_of(normalize_title, "가" * (MAX_TITLE_CHARS + 1)) == "title_too_long"
