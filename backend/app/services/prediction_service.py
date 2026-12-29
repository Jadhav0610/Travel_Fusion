import sys
import time
from pathlib import Path

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.landmark import Landmark
from app.models.prediction import Prediction
from app.repositories.prediction_repository import PredictionRepository
from app.services.landmark_service import LandmarkService
from app.utils.file_storage import save_upload_image

# ai/ lives alongside backend/ at the repo root, not inside the backend package — add its
# inference module to sys.path rather than restructuring it as a backend-internal package,
# since ai/ is also invoked standalone for training (see ai/training/train.py).
_AI_INFERENCE_DIR = Path(__file__).resolve().parents[3] / "ai" / "inference"
if str(_AI_INFERENCE_DIR) not in sys.path:
    sys.path.insert(0, str(_AI_INFERENCE_DIR))


class PredictionService:
    @staticmethod
    def _get_predictor():
        from predictor import get_predictor  # imported lazily so the app still boots without a trained model

        try:
            return get_predictor()
        except FileNotFoundError as exc:
            raise BadRequestException(
                "Landmark recognition model isn't trained/exported yet. "
                "Run ai/training/evaluate_and_select.py after training."
            ) from exc

    @staticmethod
    async def recognize(user_id: str, image_bytes: bytes, content_type: str) -> dict:
        predictor = PredictionService._get_predictor()

        try:
            result = predictor.predict(image_bytes)
        except ValueError as exc:
            raise BadRequestException(str(exc)) from exc

        image_url = save_upload_image(image_bytes, content_type, subdir="predictions")

        prediction = Prediction(
            user_id=user_id,
            image_url=image_url,
            predicted_class_label=result["predicted_class_label"] or "unrecognized",
            predicted_landmark_name="",
            confidence=result["confidence"],
            top_k_predictions=result["top_k_predictions"],
            inference_time_ms=result["inference_time_ms"],
            model_version=result["model_version"],
        )

        landmark: Landmark | None = None
        if result["confident"]:
            try:
                landmark = await LandmarkService.get_by_class_label(result["predicted_class_label"])
                prediction.predicted_landmark_name = landmark.name
                prediction.landmark_id = str(landmark.id)
            except NotFoundException:
                # Model predicted a class with no matching knowledge-base entry — shouldn't
                # happen given the 33 trained classes exactly match the seeded landmarks, but
                # fail soft rather than 500 if the DB was reseeded with a different set.
                pass

        await PredictionRepository.create(prediction)

        return {
            "prediction": prediction.model_dump(mode="json"),
            "landmark": landmark.model_dump(mode="json") if landmark else None,
            "confident": result["confident"],
            "message": result["message"],
        }

    @staticmethod
    async def history(user_id: str, page: int, page_size: int) -> tuple[list[Prediction], int]:
        return await PredictionRepository.list_for_user(user_id, page, page_size)
