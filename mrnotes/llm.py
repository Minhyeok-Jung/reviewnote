"""LLM 요약 클라이언트. 네트워크 함수(transport)는 주입받는다."""


class LLMClient:
    def __init__(self, api_key=None, transport=None):
        raise NotImplementedError

    def summarize(self, title: str, reviews: list[dict]) -> dict:
        raise NotImplementedError
