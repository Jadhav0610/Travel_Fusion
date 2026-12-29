from fastapi import APIRouter, Query

from app.controllers.landmark_controller import LandmarkController

router = APIRouter(prefix="/landmarks", tags=["Landmarks"])


@router.get("", summary="List landmarks, optionally filtered by state")
async def list_landmarks(state: str | None = None, page: int = 1, page_size: int = 20):
    return await LandmarkController.list_landmarks(state, page, page_size)


@router.get("/search", summary="Full-text search landmarks by name")
async def search_landmarks(q: str = Query(min_length=1)):
    return await LandmarkController.search(q)


@router.get("/by-class/{class_label}", summary="Get full landmark info by CNN class label (used post-prediction)")
async def get_by_class_label(class_label: str):
    return await LandmarkController.get_by_class_label(class_label)


@router.get("/{landmark_id}", summary="Get full landmark info by ID")
async def get_landmark(landmark_id: str):
    return await LandmarkController.get_by_id(landmark_id)
