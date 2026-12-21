import json

from mrnotes.llm import LLMClient

REVIEWS = [
    {"id": 1, "text": "배우들 연기가 정말 최고였다", "label": "긍정", "positive": 0.97},
    {"id": 2, "text": "중반부가 너무 지루하고 길다", "label": "부정", "positive": 0.10},
]
GOOD = json.dumps({
    "pros": [{"point": "연기", "review_id": 1, "quote": "연기가 정말 최고"}],
    "cons": [{"point": "지루함", "review_id": 2, "quote": "너무 지루하고"}],
}, ensure_ascii=False)


class FakeTransport:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, messages):
        self.calls.append(messages)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def test_valid_reply_is_used():
    t = FakeTransport(GOOD)
    s = LLMClient("key", t).summarize("영화", REVIEWS)
    assert s["source"] == "llm" and len(t.calls) == 1
    assert s["pros"][0]["review_id"] == 1


def test_reply_in_code_fence_is_accepted():
    s = LLMClient("key", FakeTransport("```json\n" + GOOD + "\n```")).summarize("영화", REVIEWS)
    assert s["source"] == "llm"


def test_non_json_reply_is_retried_exactly_once():
    t = FakeTransport("죄송하지만 요약할 수 없습니다", GOOD)
    c = LLMClient("key", t)
    s = c.summarize("영화", REVIEWS)
    assert s["source"] == "llm" and len(t.calls) == 2
    assert c.stats["retries"] == 1


def test_two_bad_replies_fall_back():
    t = FakeTransport("nope", "still nope", GOOD)
    c = LLMClient("key", t)
    s = c.summarize("영화", REVIEWS)
    assert s["source"] == "fallback" and s["fallback_reason"] == "bad_reply"
    assert len(t.calls) == 2
    assert c.stats["fallbacks"] == 1 and c.stats["failures"] == 1


def test_wrong_shape_counts_as_bad_reply():
    t = FakeTransport('{"summary": "좋음"}', '{"summary": "좋음"}')
    assert LLMClient("key", t).summarize("영화", REVIEWS)["source"] == "fallback"


def test_timeout_falls_back_without_crashing():
    c = LLMClient("key", FakeTransport(TimeoutError("slow")))
    s = c.summarize("영화", REVIEWS)
    assert s["source"] == "fallback" and s["fallback_reason"] == "llm_error"


def test_no_key_falls_back_without_calling():
    t = FakeTransport(GOOD)
    c = LLMClient(None, t)
    s = c.summarize("영화", REVIEWS)
    assert s["source"] == "fallback" and s["fallback_reason"] == "no_key"
    assert t.calls == [] and c.configured is False


def test_discarded_items_are_counted_in_stats():
    bad_item = json.dumps({"pros": [{"point": "x", "review_id": 9, "quote": "q"}], "cons": []})
    c = LLMClient("key", FakeTransport(bad_item))
    s = c.summarize("영화", REVIEWS)
    assert s["discarded"] == {"no_evidence": 1}
    assert c.stats["discarded"] == 1


def test_prompt_contains_review_ids_but_not_the_key():
    t = FakeTransport(GOOD)
    LLMClient("secret-key-123", t).summarize("영화", REVIEWS)
    sent = json.dumps(t.calls[0], ensure_ascii=False)
    assert '"id": 1' in sent or "[1]" in sent
    assert "secret-key-123" not in sent


def test_unhashable_review_id_from_llm_does_not_crash():
    reply = json.dumps({"pros": [{"point": "x", "review_id": [1], "quote": "최고"}], "cons": []})
    s = LLMClient("key", FakeTransport(reply)).summarize("영화", REVIEWS)
    assert s["source"] == "llm" and s["discarded"] == {"invalid_item": 1}


def test_no_reviews_falls_back_without_calling():
    t = FakeTransport(GOOD)
    s = LLMClient("key", t).summarize("영화", [])
    assert s["source"] == "fallback" and t.calls == []
