from pydantic import BaseModel


class LandmarkSummary(BaseModel):
    id: str
    class_label: str
    name: str
    state: str
    city: str
    unesco_status: bool
    popularity_score: float
    thumbnail_url: str | None = None

    @staticmethod
    def from_document(doc) -> "LandmarkSummary":
        return LandmarkSummary(
            id=str(doc.id),
            class_label=doc.class_label,
            name=doc.name,
            state=doc.state,
            city=doc.city,
            unesco_status=doc.unesco_status,
            popularity_score=doc.popularity_score,
            thumbnail_url=doc.gallery_image_urls[0] if doc.gallery_image_urls else None,
        )
