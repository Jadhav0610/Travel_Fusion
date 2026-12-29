"""
Loads the champion landmark-classifier checkpoint and runs inference on a single image
(Phase 21). Used both by the offline evaluation script and by the FastAPI prediction endpoint
(backend/app/services/prediction_service.py shells out to this via a subprocess-free in-process
import, since the backend and this AI package share the same Python environment).
"""

import io
import json
import time
from pathlib import Path

import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms

AI_ROOT = Path(__file__).resolve().parents[1]
CHAMPION_DIR = AI_ROOT / "saved_models" / "champion"

IMAGE_SIZE = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
CONFIDENCE_THRESHOLD = 0.45

_transform = transforms.Compose([
    transforms.Resize(256),
    transforms.CenterCrop(IMAGE_SIZE),
    transforms.ToTensor(),
    transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
])


class LandmarkPredictor:
    """Singleton-style wrapper: instantiate once at app startup, reuse across requests."""

    def __init__(self, champion_dir: Path = CHAMPION_DIR):
        manifest_path = champion_dir / "manifest.json"
        if not manifest_path.exists():
            raise FileNotFoundError(
                f"No champion model at {champion_dir}. Run ai/training/select_champion.py first."
            )
        with open(manifest_path, encoding="utf-8") as f:
            self.manifest = json.load(f)

        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = torch.jit.load(str(champion_dir / "model.torchscript.pt"), map_location=self.device)
        self.model.eval()
        self.class_map: dict[str, int] = self.manifest["class_map"]
        self.idx_to_label = {v: k for k, v in self.class_map.items()}
        self.model_version = self.manifest["arch"] + "-" + self.manifest.get("trained_at", "unknown")

    def validate_image(self, image_bytes: bytes) -> Image.Image:
        try:
            image = Image.open(io.BytesIO(image_bytes))
            image.verify()
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            return image
        except Exception as exc:
            raise ValueError(f"Invalid or corrupted image: {exc}") from exc

    def predict(self, image_bytes: bytes, top_k: int = 5) -> dict:
        start = time.perf_counter()
        image = self.validate_image(image_bytes)
        tensor = _transform(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self.model(tensor)
            probs = F.softmax(logits, dim=1).squeeze(0)

        top_probs, top_indices = torch.topk(probs, min(top_k, probs.shape[0]))
        top_k_predictions = [
            {"class_label": self.idx_to_label[idx.item()], "confidence": round(prob.item(), 4)}
            for prob, idx in zip(top_probs, top_indices)
        ]
        inference_time_ms = (time.perf_counter() - start) * 1000

        best = top_k_predictions[0]
        confident = best["confidence"] >= CONFIDENCE_THRESHOLD

        return {
            "confident": confident,
            "predicted_class_label": best["class_label"] if confident else None,
            "confidence": best["confidence"],
            "top_k_predictions": top_k_predictions,
            "inference_time_ms": round(inference_time_ms, 2),
            "model_version": self.model_version,
            "message": None if confident else "Unable to identify confidently.",
        }


_predictor_instance: LandmarkPredictor | None = None


def get_predictor() -> LandmarkPredictor:
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = LandmarkPredictor()
    return _predictor_instance
