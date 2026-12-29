from app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from app.models.review import Review
from app.models.user import User
from app.repositories.review_repository import ReviewRepository
from app.schemas.review_schema import ReviewCreateRequest

AUTO_HIDE_REPORT_THRESHOLD = 5


async def _sync_target_rating(review: Review) -> None:
    # Hotels store their guest rating denormalized so the Hotels page can sort "best rated" in one query.
    if review.target_type == "hotel":
        from app.services.hotel_service import HotelService

        await HotelService.refresh_guest_rating(review.target_id)


class ReviewService:
    @staticmethod
    async def create_review(user: User, payload: ReviewCreateRequest) -> Review:
        review = Review(user_id=str(user.id), **payload.model_dump())
        created = await ReviewRepository.create(review)
        await _sync_target_rating(created)
        return created

    @staticmethod
    async def list_for_target(target_type: str, target_id: str, sort_by: str) -> tuple[list[Review], float, int]:
        reviews = await ReviewRepository.list_for_target(target_type, target_id, sort_by)
        avg_rating, count = await ReviewRepository.get_average_rating(target_type, target_id)
        return reviews, avg_rating, count

    @staticmethod
    async def _get_review(review_id: str) -> Review:
        review = await ReviewRepository.get_by_id(review_id)
        if review is None:
            raise NotFoundException("Review not found")
        return review

    @staticmethod
    async def like_review(review_id: str, user: User) -> Review:
        review = await ReviewService._get_review(review_id)
        user_id = str(user.id)
        if user_id in review.liked_by_user_ids:
            review.liked_by_user_ids.remove(user_id)  # toggle off
        else:
            review.liked_by_user_ids.append(user_id)
        await review.save()
        return review

    @staticmethod
    async def report_review(review_id: str, user: User) -> Review:
        review = await ReviewService._get_review(review_id)
        user_id = str(user.id)
        if user_id in review.reported_by_user_ids:
            raise BadRequestException("You have already reported this review")
        review.reported_by_user_ids.append(user_id)
        if len(review.reported_by_user_ids) >= AUTO_HIDE_REPORT_THRESHOLD:
            review.is_hidden = True
        await review.save()
        await _sync_target_rating(review)
        return review

    @staticmethod
    async def delete_review(review_id: str, user: User) -> None:
        review = await ReviewService._get_review(review_id)
        if review.user_id != str(user.id) and user.role.value != "admin":
            raise ForbiddenException("You can only delete your own reviews")
        await ReviewRepository.delete(review)
        await _sync_target_rating(review)
