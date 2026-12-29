from fastapi import APIRouter, Depends

from app.authentication.dependencies import get_current_user
from app.controllers.review_controller import ReviewController
from app.models.user import User
from app.schemas.review_schema import ReviewCreateRequest

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", summary="Post a review with rating, comment, and optional images")
async def create_review(payload: ReviewCreateRequest, current_user: User = Depends(get_current_user)):
    return await ReviewController.create_review(current_user, payload)


@router.get("/{target_type}/{target_id}", summary="List reviews for a landmark, hotel, or tourist place")
async def list_for_target(target_type: str, target_id: str, sort_by: str = "recent"):
    return await ReviewController.list_for_target(target_type, target_id, sort_by)


@router.post("/{review_id}/like", summary="Like or unlike a review (toggle)")
async def like_review(review_id: str, current_user: User = Depends(get_current_user)):
    return await ReviewController.like_review(review_id, current_user)


@router.post("/{review_id}/report", summary="Report a review as inappropriate")
async def report_review(review_id: str, current_user: User = Depends(get_current_user)):
    return await ReviewController.report_review(review_id, current_user)


@router.delete("/{review_id}", summary="Delete your own review (or any review, if admin)")
async def delete_review(review_id: str, current_user: User = Depends(get_current_user)):
    return await ReviewController.delete_review(review_id, current_user)
