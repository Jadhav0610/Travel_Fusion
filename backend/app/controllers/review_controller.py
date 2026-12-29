from app.models.user import User
from app.schemas.review_schema import ReviewCreateRequest
from app.services.review_service import ReviewService
from app.utils.response import success_response


class ReviewController:
    @staticmethod
    async def create_review(current_user: User, payload: ReviewCreateRequest) -> dict:
        review = await ReviewService.create_review(current_user, payload)
        return success_response(review.model_dump(mode="json"), message="Review posted")

    @staticmethod
    async def list_for_target(target_type: str, target_id: str, sort_by: str) -> dict:
        reviews, avg_rating, count = await ReviewService.list_for_target(target_type, target_id, sort_by)
        return success_response({
            "reviews": [r.model_dump(mode="json") for r in reviews],
            "average_rating": avg_rating,
            "total_reviews": count,
        })

    @staticmethod
    async def like_review(review_id: str, current_user: User) -> dict:
        review = await ReviewService.like_review(review_id, current_user)
        return success_response(review.model_dump(mode="json"))

    @staticmethod
    async def report_review(review_id: str, current_user: User) -> dict:
        review = await ReviewService.report_review(review_id, current_user)
        return success_response(review.model_dump(mode="json"), message="Review reported")

    @staticmethod
    async def delete_review(review_id: str, current_user: User) -> dict:
        await ReviewService.delete_review(review_id, current_user)
        return success_response(message="Review deleted")
