import pymongo

from app.models.base import TimestampedDocument


class Prediction(TimestampedDocument):
    user_id: str
    image_url: str
    predicted_class_label: str
    predicted_landmark_name: str
    confidence: float
    top_k_predictions: list[dict] = []  # [{"class_label": ..., "confidence": ...}]
    landmark_id: str | None = None
    inference_time_ms: float | None = None
    model_version: str | None = None

    class Settings:
        name = "predictions"
        indexes = [
            [("user_id", pymongo.ASCENDING)],
            [("created_at", pymongo.DESCENDING)],
        ]
