from fastapi.testclient import TestClient

from app import create_app
from mrnotes.llm import LLMClient


class FakeClassifier:
    """테스트용 분류기: '최고'나 '좋'이 있으면 긍정."""
    ready = True

    def predict(self, text):
        positive = 0.9 if ("최고" in text or "좋" in text) else 0.1
        return ("긍정" if positive >= 0.5 else "부정"), positive


def make_client(tmp_path, llm=None):
    app = create_app(db_path=tmp_path / "test.db", classifier=FakeClassifier(),
                     llm=llm or LLMClient(api_key=None))
    return TestClient(app)


def add(client, title, text):
    return client.post("/api/reviews", json={"title": title, "text": text})


def test_health_reports_db_model_and_llm(tmp_path):
    h = make_client(tmp_path).get("/health").json()
    assert h["status"] == "ok" and h["db"] is True and h["model"] is True
    assert h["llm_configured"] is False
    assert "version" in h and "commit" in h


def test_add_review_returns_sentiment(tmp_path):
    r = add(make_client(tmp_path), " 기생충 ", "연기가 최고")
    assert r.status_code == 201
    assert r.json()["label"] == "긍정" and r.json()["title"] == "기생충"


def test_invalid_review_returns_reason(tmp_path):
    c = make_client(tmp_path)
    add(c, "기생충", "연기가 최고")
    r = add(c, "기생충", "연기가   최고 ")
    assert r.status_code == 400 and r.json()["detail"] == "duplicate"
    assert add(c, "기생충", "   ").json()["detail"] == "empty"
    assert add(c, "  ", "좋다").json()["detail"] == "empty_title"


def test_movie_page_has_reviews_and_verdict(tmp_path):
    c = make_client(tmp_path)
    for t in ["최고", "좋다", "음악 좋음", "지루함"]:
        add(c, "기생충", t)
    m = c.get("/api/movie", params={"title": "기생충"}).json()
    assert len(m["reviews"]) == 4
    assert m["verdict"]["verdict"] == "호평"


def test_unknown_movie_is_404(tmp_path):
    assert make_client(tmp_path).get("/api/movie", params={"title": "없는영화"}).status_code == 404


def test_movie_list(tmp_path):
    c = make_client(tmp_path)
    add(c, "A", "최고")
    add(c, "B", "별로")
    titles = [m["title"] for m in c.get("/api/movies").json()]
    assert sorted(titles) == ["A", "B"]


def test_summary_without_key_uses_fallback(tmp_path):
    c = make_client(tmp_path)
    add(c, "기생충", "연기가 최고")
    add(c, "기생충", "너무 지루함")
    s = c.post("/api/summary", json={"title": "기생충"}).json()
    assert s["source"] == "fallback" and s["fallback_reason"] == "no_key"
    assert c.get("/api/stats").json()["fallbacks"] == 1


def test_data_survives_app_restart(tmp_path):
    add(make_client(tmp_path), "기생충", "연기가 최고")
    again = make_client(tmp_path)  # 같은 DB 파일로 새로 시작 = 재배포
    assert len(again.get("/api/movie", params={"title": "기생충"}).json()["reviews"]) == 1


def test_index_page(tmp_path):
    r = make_client(tmp_path).get("/")
    assert r.status_code == 200 and "리뷰노트" in r.text
