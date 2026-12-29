from fastapi import APIRouter, Depends, File, UploadFile

from app.authentication.dependencies import get_current_user
from app.controllers.prediction_controller import PredictionController
from app.models.user import User

router = APIRouter(prefix="/predictions", tags=["Landmark Recognition"])


@router.post("/recognize", summary="Upload a photo, run CNN inference, and auto-retrieve full landmark info")
async def recognize_landmark(file: UploadFile = File(...), current_user: User = Depends(get_current_user)):
    return await PredictionController.recognize(str(current_user.id), file)


@router.get("/history", summary="A user's past landmark recognition attempts")
async def prediction_history(page: int = 1, page_size: int = 20, current_user: User = Depends(get_current_user)):
    return await PredictionController.history(str(current_user.id), page, page_size)
