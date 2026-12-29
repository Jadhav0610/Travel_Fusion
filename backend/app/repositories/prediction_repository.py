from beanie import PydanticObjectId

from app.models.prediction import Prediction


class PredictionRepository:
    @staticmethod
    async def create(prediction: Prediction) -> Prediction:
        return await prediction.insert()

    @staticmethod
    async def list_for_user(user_id: str, page: int, page_size: int) -> tuple[list[Prediction], int]:
        query = Prediction.find(Prediction.user_id == user_id)
        total = await query.count()
        items = await query.sort("-created_at").skip((page - 1) * page_size).limit(page_size).to_list()
        return items, total

    @staticmethod
    async def get_by_id(prediction_id: str) -> Prediction | None:
        return await Prediction.get(PydanticObjectId(prediction_id))
