import pytest

from mrnotes.summary_rules import MAX_ITEMS, MalformedSummary, fallback_summary, validate_summary

REVIEWS = [
    {"id": 1, "text": "배우들 연기가 정말 최고였다", "label": "긍정", "positive": 0.97},
    {"id": 2, "text": "음악이 좋고 영상미가 아름답다", "label": "긍정", "positive": 0.90},
    {"id": 3, "text": "중반부가 너무 지루하고 길다", "label": "부정", "positive": 0.10},
]


def item(rid, quote, point="요점"):
    return {"point": point, "review_id": rid, "quote": quote}


def test_valid_items_are_kept():
    s = validate_summary({"pros": [item(1, "연기가 정말 최고")], "cons": [item(3, "너무 지루하고")]}, REVIEWS)
    assert [p["review_id"] for p in s["pros"]] == [1]
    assert [c["review_id"] for c in s["cons"]] == [3]
    assert s["discarded_total"] == 0


def test_item_without_review_id_is_discarded_as_no_evidence():
    s = validate_summary({"pros": [{"point": "좋음", "quote": "최고"}], "cons": []}, REVIEWS)
    assert s["pros"] == [] and s["discarded"] == {"no_evidence": 1}


def test_item_citing_review_we_did_not_send_is_discarded():
    s = validate_summary({"pros": [item(99, "최고")], "cons": []}, REVIEWS)
    assert s["discarded"] == {"no_evidence": 1}


def test_quote_not_in_cited_review_is_discarded():
    s = validate_summary({"pros": [item(1, "스토리가 탄탄하다")], "cons": []}, REVIEWS)
    assert s["discarded"] == {"quote_mismatch": 1}


def test_pro_citing_negative_review_is_discarded_as_wrong_side():
    s = validate_summary({"pros": [item(3, "지루하고")], "cons": [item(1, "최고였다")]}, REVIEWS)
    assert s["pros"] == [] and s["cons"] == []
    assert s["discarded"] == {"wrong_side": 2}


def test_at_most_three_items_per_side():
    pros = [item(1, "최고", f"p{i}") for i in range(5)]
    s = validate_summary({"pros": pros, "cons": []}, REVIEWS)
    assert len(s["pros"]) == MAX_ITEMS
    assert s["discarded"] == {"too_many": 2}


def test_missing_lists_is_malformed():
    with pytest.raises(MalformedSummary):
        validate_summary({"summary": "좋은 영화"}, REVIEWS)
    with pytest.raises(MalformedSummary):
        validate_summary(["not", "a", "dict"], REVIEWS)


def test_fallback_uses_most_confident_reviews():
    s = fallback_summary(REVIEWS)
    assert s["source"] == "fallback"
    assert [p["review_id"] for p in s["pros"]] == [1, 2]
    assert [c["review_id"] for c in s["cons"]] == [3]
    assert s["pros"][0]["quote"] in REVIEWS[0]["text"]


def test_fallback_with_no_reviews_is_empty():
    s = fallback_summary([])
    assert s["pros"] == [] and s["cons"] == []


# --- 서브에이전트 리뷰에서 나온 결함 ---

def test_non_int_review_id_is_invalid_not_crash():
    for bad in ([1], {"a": 1}, True, 1.0, "1"):
        s = validate_summary({"pros": [item(bad, "연기가 정말 최고")], "cons": []}, REVIEWS)
        assert s["pros"] == [] and s["discarded"] == {"invalid_item": 1}, bad


def test_repeated_item_is_discarded_as_duplicate():
    s = validate_summary({"pros": [item(1, "연기가 정말 최고")] * 3, "cons": []}, REVIEWS)
    assert len(s["pros"]) == 1 and s["discarded"] == {"duplicate": 2}
