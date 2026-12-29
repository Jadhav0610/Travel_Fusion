from pydantic import BaseModel, Field


class ReviewCreateRequest(BaseModel):
    target_type: str = Field(pattern="^(landmark|hotel|tourist_place)$")
    target_id: str
    rating: float = Field(ge=1, le=5)
    title: str | None = None
    comment: str = Field(min_length=1, max_length=2000)
    image_urls: list[str] = Field(default_factory=list)


class ReviewSortOption(BaseModel):
    sort_by: str = "recent"  # recent | rating_high | rating_low | most_liked
