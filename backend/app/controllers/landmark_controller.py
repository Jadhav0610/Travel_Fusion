from app.schemas.landmark_schema import LandmarkSummary
from app.services.landmark_service import LandmarkService
from app.utils.response import paginated_response, success_response


class LandmarkController:
    @staticmethod
    async def get_by_id(landmark_id: str) -> dict:
        landmark = await LandmarkService.get_landmark(landmark_id)
        return success_response(landmark.model_dump(mode="json"))

    @staticmethod
    async def get_by_class_label(class_label: str) -> dict:
        landmark = await LandmarkService.get_by_class_label(class_label)
        return success_response(landmark.model_dump(mode="json"))

    @staticmethod
    async def list_landmarks(state: str | None, page: int, page_size: int) -> dict:
        items, total = await LandmarkService.list_landmarks(state, page, page_size)
        return paginated_response(
            [LandmarkSummary.from_document(i).model_dump() for i in items], total, page, page_size
        )

    @staticmethod
    async def search(term: str) -> dict:
        results = await LandmarkService.search_landmarks(term)
        return success_response([LandmarkSummary.from_document(r).model_dump() for r in results])
