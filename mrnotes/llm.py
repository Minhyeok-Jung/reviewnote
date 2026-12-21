"""LLM 요약 클라이언트. 네트워크 함수(transport)는 주입받는다."""
import json
import re
import urllib.request

from mrnotes.summary_rules import MalformedSummary, fallback_summary, validate_summary

SYSTEM_PROMPT = (
    "너는 영화 리뷰 요약기다. 주어진 리뷰만 근거로 장점(pros)과 단점(cons)을 각각 최대 3개 뽑아라. "
    "각 항목은 point(한 줄 요약), review_id(근거 리뷰 번호), quote(그 리뷰 본문에서 그대로 복사한 구절)를 가진다. "
    "장점은 긍정 리뷰에서만, 단점은 부정 리뷰에서만 고른다. "
    '반드시 JSON 하나만 출력: {"pros": [...], "cons": [...]}'
)
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


def build_messages(title: str, reviews: list[dict]) -> list[dict]:
    lines = [f'[{r["id"]}] ({r["label"]}) {r["text"]}' for r in reviews]
    user = f"영화: {title}\n리뷰:\n" + "\n".join(lines)
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def openai_transport(base_url: str, api_key: str, model: str, timeout: float = 20):
    """OpenAI 호환 /chat/completions 를 부르는 transport 를 만든다."""
    url = base_url.rstrip("/") + "/chat/completions"

    def call(messages):
        body = json.dumps({"model": model, "messages": messages, "temperature": 0}).encode()
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return json.load(res)["choices"][0]["message"]["content"]

    return call


class LLMClient:
    def __init__(self, api_key=None, transport=None):
        self._api_key = api_key
        self._transport = transport
        self.stats = {"calls": 0, "failures": 0, "retries": 0, "fallbacks": 0, "discarded": 0}

    @property
    def configured(self) -> bool:
        return bool(self._api_key and self._transport)

    def _fallback(self, reviews, reason):
        self.stats["fallbacks"] += 1
        return {**fallback_summary(reviews), "fallback_reason": reason}

    def summarize(self, title: str, reviews: list[dict]) -> dict:
        if not self.configured:
            return self._fallback(reviews, "no_key")
        if not reviews:
            return self._fallback(reviews, "no_reviews")
        messages = build_messages(title, reviews)
        for attempt in range(2):
            self.stats["calls"] += 1
            try:
                reply = self._transport(messages)
            except Exception:  # 타임아웃, 네트워크 오류 등. 키가 담길 수 있어 내용은 남기지 않는다.
                self.stats["failures"] += 1
                return self._fallback(reviews, "llm_error")
            try:
                result = validate_summary(json.loads(_FENCE.sub("", str(reply).strip())), reviews)
            except (json.JSONDecodeError, MalformedSummary):
                if attempt == 0:
                    self.stats["retries"] += 1
                    continue
                self.stats["failures"] += 1
                return self._fallback(reviews, "bad_reply")
            self.stats["discarded"] += result["discarded_total"]
            return result
