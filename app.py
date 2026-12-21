"""리뷰노트 웹 앱: 영화별 리뷰 감성 분석 + LLM 장단점 요약."""
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from mrnotes.llm import LLMClient, openai_transport
from mrnotes.review_rules import InvalidInput, check_review, normalize_title
from mrnotes.sentiment import SentimentModel
from mrnotes.store import Store
from mrnotes.verdict import movie_verdict

STATIC_DIR = Path(__file__).resolve().parent / "static"


class ReviewIn(BaseModel):
    title: str
    text: str


class TitleIn(BaseModel):
    title: str


def llm_from_env() -> LLMClient:
    key = os.getenv("FACTCHAT_API_KEY")
    base = os.getenv("FACTCHAT_BASE_URL")
    model = os.getenv("FACTCHAT_MODEL")
    if not (key and base and model):
        return LLMClient(api_key=None)
    return LLMClient(api_key=key, transport=openai_transport(base, key, model))


def create_app(db_path=None, classifier=None, llm=None) -> FastAPI:
    store = Store(db_path or os.getenv("DB_PATH", "data/reviewnote.db"))
    classifier = classifier or SentimentModel()
    llm = llm or llm_from_env()
    app = FastAPI(title="리뷰노트", version=os.getenv("APP_VERSION", "dev"))

    def find_reviews(title: str):
        try:
            title = normalize_title(title)
        except InvalidInput as e:
            raise HTTPException(400, e.reason)
        reviews = store.reviews(title)
        if reviews is None:
            raise HTTPException(404, "movie_not_found")
        return title, reviews

    @app.get("/")
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/health")
    def health():
        db_ok, model_ok = store.ping(), classifier.ready
        return {
            "status": "ok" if db_ok and model_ok else "degraded",
            "db": db_ok,
            "model": model_ok,
            "llm_configured": llm.configured,
            "version": os.getenv("APP_VERSION", "dev"),
            "commit": os.getenv("GIT_SHA", "local"),
        }

    @app.post("/api/reviews", status_code=201)
    def add_review(body: ReviewIn):
        try:
            title = normalize_title(body.title)
            text = check_review(body.text, store.review_texts(title))
        except InvalidInput as e:
            raise HTTPException(400, e.reason)
        if not classifier.ready:
            raise HTTPException(503, "model_not_ready")
        label, positive = classifier.predict(text)
        return store.add_review(title, text, label, positive)

    @app.get("/api/movies")
    def movies():
        return [{"title": m["title"], **movie_verdict(m["labels"])} for m in store.movies()]

    @app.get("/api/movie")
    def movie(title: str):
        title, reviews = find_reviews(title)
        return {"title": title, "reviews": reviews,
                "verdict": movie_verdict([r["label"] for r in reviews])}

    @app.post("/api/summary")
    def summary(body: TitleIn):
        title, reviews = find_reviews(body.title)
        return llm.summarize(title, reviews)

    @app.get("/api/stats")
    def stats():
        return {**llm.stats, "llm_configured": llm.configured}

    return app


app = create_app()
