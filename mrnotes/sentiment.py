"""HW2에서 학습한 감성 분석 모델(models/sentiment.joblib)을 감싼다."""
from pathlib import Path

import joblib

DEFAULT_MODEL = Path(__file__).resolve().parent.parent / "models" / "sentiment.joblib"


class SentimentModel:
    def __init__(self, path=DEFAULT_MODEL):
        self.path = Path(path)
        self._model = None

    @property
    def ready(self) -> bool:
        return self.path.exists()

    def predict(self, text: str):
        if self._model is None:
            self._model = joblib.load(self.path)
        positive = float(self._model.predict_proba([text])[0][1])
        return ("긍정" if positive >= 0.5 else "부정"), round(positive, 4)
