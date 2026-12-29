from pydantic import BaseModel


class PredictionSummary(BaseModel):
    id: str
    image_url: str
    predicted_class_label: str
    predicted_landmark_name: str
    confidence: float
    landmark_id: str | None = None
    created_at: str

    @staticmethod
    def from_document(doc) -> "PredictionSummary":
        return PredictionSummary(
            id=str(doc.id),
            image_url=doc.image_url,
            predicted_class_label=doc.predicted_class_label,
            predicted_landmark_name=doc.predicted_landmark_name,
            confidence=doc.confidence,
            landmark_id=doc.landmark_id,
            created_at=doc.created_at.isoformat(),
        )
