from fastapi import UploadFile

from app.core.exceptions import BadRequestException
from app.schemas.prediction_schema import PredictionSummary
from app.services.prediction_service import PredictionService
from app.utils.response import paginated_response, success_response


class PredictionController:
    @staticmethod
    async def recognize(user_id: str, file: UploadFile) -> dict:
        if file.content_type is None:
            raise BadRequestException("Missing file content type")
        image_bytes = await file.read()
        if not image_bytes:
            raise BadRequestException("Empty file")

        result = await PredictionService.recognize(user_id, image_bytes, file.content_type)
        return success_response(result, message=result["message"] or "Landmark recognized")

    @staticmethod
    async def history(user_id: str, page: int, page_size: int) -> dict:
        items, total = await PredictionService.history(user_id, page, page_size)
        return paginated_response([PredictionSummary.from_document(i).model_dump() for i in items], total, page, page_size)
