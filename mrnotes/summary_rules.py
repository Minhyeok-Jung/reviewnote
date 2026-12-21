"""LLM 요약 결과 검증과 규칙 기반 대체 요약."""
from collections import Counter

MAX_ITEMS = 3
QUOTE_CHARS = 40
SIDE_LABEL = {"pros": "긍정", "cons": "부정"}


class MalformedSummary(ValueError):
    """요약 전체 형식이 틀림 (pros/cons 목록이 없음 등)."""


def _key(entry) -> tuple:
    return entry["review_id"], str(entry["quote"]).strip(), str(entry["point"]).strip()


def _check_item(entry, side: str, by_id: dict):
    """문제가 없으면 None, 있으면 버리는 이유를 돌려준다."""
    if not isinstance(entry, dict) or not str(entry.get("point", "")).strip():
        return "invalid_item"
    rid = entry.get("review_id")
    if rid is None:
        return "no_evidence"
    if type(rid) is not int:  # bool·float·list 등은 근거 id로 인정하지 않는다
        return "invalid_item"
    review = by_id.get(rid)
    if review is None:
        return "no_evidence"
    quote = str(entry.get("quote", "")).strip()
    if not quote or quote not in review["text"]:
        return "quote_mismatch"
    if review["label"] != SIDE_LABEL[side]:
        return "wrong_side"
    return None


def validate_summary(raw, reviews: list[dict]) -> dict:
    if not isinstance(raw, dict) or not all(isinstance(raw.get(k), list) for k in SIDE_LABEL):
        raise MalformedSummary("pros/cons lists are required")
    by_id = {r["id"]: r for r in reviews}
    discarded = Counter()
    result = {"source": "llm"}
    for side in SIDE_LABEL:
        kept, seen = [], set()
        for entry in raw[side]:
            reason = _check_item(entry, side, by_id)
            if reason is None and _key(entry) in seen:
                reason = "duplicate"
            elif reason is None and len(kept) >= MAX_ITEMS:
                reason = "too_many"
            if reason:
                discarded[reason] += 1
                continue
            seen.add(_key(entry))
            kept.append({"point": str(entry["point"]).strip(),
                         "review_id": entry["review_id"],
                         "quote": str(entry["quote"]).strip()})
        result[side] = kept
    result["discarded"] = dict(discarded)
    result["discarded_total"] = sum(discarded.values())
    return result


def _quote(text: str) -> str:
    return text if len(text) <= QUOTE_CHARS else text[:QUOTE_CHARS]


def fallback_summary(reviews: list[dict]) -> dict:
    pos = sorted((r for r in reviews if r["label"] == "긍정"), key=lambda r: -r["positive"])
    neg = sorted((r for r in reviews if r["label"] == "부정"), key=lambda r: r["positive"])

    def items(rs, point):
        return [{"point": point, "review_id": r["id"], "quote": _quote(r["text"])} for r in rs[:MAX_ITEMS]]

    return {
        "source": "fallback",
        "pros": items(pos, "긍정 확신도가 높은 리뷰"),
        "cons": items(neg, "부정 확신도가 높은 리뷰"),
        "discarded": {},
        "discarded_total": 0,
    }
