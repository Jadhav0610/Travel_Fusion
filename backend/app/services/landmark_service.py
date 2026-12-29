from app.core.exceptions import NotFoundException
from app.models.landmark import Landmark
from app.repositories.landmark_repository import LandmarkRepository


class LandmarkService:
    @staticmethod
    async def get_landmark(landmark_id: str) -> Landmark:
        landmark = await LandmarkRepository.get_by_id(landmark_id)
        if landmark is None:
            raise NotFoundException("Landmark not found")
        return landmark

    @staticmethod
    async def get_by_class_label(class_label: str) -> Landmark:
        """Called right after a CNN prediction to hydrate the full information page (Phase 6)."""
        landmark = await LandmarkRepository.get_by_class_label(class_label)
        if landmark is None:
            raise NotFoundException(f"No landmark information found for predicted class '{class_label}'")
        await LandmarkRepository.increment_popularity(str(landmark.id))
        return landmark

    @staticmethod
    async def list_landmarks(state: str | None, page: int, page_size: int) -> tuple[list[Landmark], int]:
        return await LandmarkRepository.list_all(state, page, page_size)

    @staticmethod
    async def search_landmarks(term: str) -> list[Landmark]:
        return await LandmarkRepository.search(term)
