from typing import Optional

from beanie import PydanticObjectId

from app.models.review import Review

SORT_MAP = {
    "recent": "-created_at",
    "rating_high": "-rating",
    "rating_low": "+rating",
}


class ReviewRepository:
    @staticmethod
    async def get_by_id(review_id: str) -> Optional[Review]:
        return await Review.get(PydanticObjectId(review_id))

    @staticmethod
    async def create(review: Review) -> Review:
        return await review.insert()

    @staticmethod
    async def list_for_target(target_type: str, target_id: str, sort_by: str = "recent") -> list[Review]:
        query = Review.find(Review.target_type == target_type, Review.target_id == target_id, Review.is_hidden == False)  # noqa: E712
        reviews = await query.to_list()
        if sort_by == "most_liked":
            reviews.sort(key=lambda r: len(r.liked_by_user_ids), reverse=True)
        else:
            reviews = await query.sort(SORT_MAP.get(sort_by, "-created_at")).to_list()
        return reviews

    @staticmethod
    async def get_average_rating(target_type: str, target_id: str) -> tuple[float, int]:
        reviews = await Review.find(Review.target_type == target_type, Review.target_id == target_id, Review.is_hidden == False).to_list()  # noqa: E712
        if not reviews:
            return 0.0, 0
        avg = sum(r.rating for r in reviews) / len(reviews)
        return round(avg, 2), len(reviews)

    @staticmethod
    async def delete(review: Review) -> None:
        await review.delete()
