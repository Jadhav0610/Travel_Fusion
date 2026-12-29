"""
Phase 20: full evaluation of both trained architectures on the held-out test set
(accuracy, macro precision/recall/F1, top-5 accuracy, confusion matrix, inference speed,
model size), automatic champion selection, and TorchScript export of the winner.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support
from torch.utils.data import DataLoader

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataset import LandmarkManifestDataset, eval_transforms, load_class_map  # noqa: E402
from models import build_model  # noqa: E402

AI_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = AI_ROOT / "data_prep" / "output"
SAVED_MODELS_DIR = AI_ROOT / "saved_models"
EVAL_DIR = AI_ROOT / "evaluation"
REPORTS_DIR = EVAL_DIR / "reports"
ARCHS = ["efficientnet_b0", "mobilenet_v2"]


def evaluate_full(model, loader, device, num_classes) -> dict:
    model.eval()
    all_preds, all_labels, all_top5_hits = [], [], []
    infer_times = []
    with torch.no_grad():
        for images, labels in loader:
            images = images.to(device)
            start = time.perf_counter()
            outputs = model(images)
            if device.type == "cuda":
                torch.cuda.synchronize()
            elapsed = time.perf_counter() - start
            infer_times.append(elapsed / images.size(0))

            probs = outputs.softmax(dim=1)
            preds = probs.argmax(dim=1).cpu()
            top5 = probs.topk(min(5, num_classes), dim=1).indices.cpu()

            all_preds.extend(preds.tolist())
            all_labels.extend(labels.tolist())
            for i, label in enumerate(labels.tolist()):
                all_top5_hits.append(label in top5[i].tolist())

    accuracy = float(np.mean(np.array(all_preds) == np.array(all_labels)))
    top5_accuracy = float(np.mean(all_top5_hits))
    precision, recall, f1, _ = precision_recall_fscore_support(
        all_labels, all_preds, average="macro", zero_division=0
    )
    cm = confusion_matrix(all_labels, all_preds)
    avg_inference_ms = float(np.mean(infer_times)) * 1000

    return {
        "accuracy": accuracy, "top5_accuracy": top5_accuracy,
        "precision_macro": float(precision), "recall_macro": float(recall), "f1_macro": float(f1),
        "avg_inference_ms_per_image": round(avg_inference_ms, 3),
        "confusion_matrix": cm.tolist(), "labels": all_labels, "preds": all_preds,
    }


def plot_confusion_matrix(cm: np.ndarray, class_names: list[str], out_path: Path, title: str):
    fig, ax = plt.subplots(figsize=(12, 10))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(class_names)))
    ax.set_yticks(range(len(class_names)))
    ax.set_xticklabels(class_names, rotation=90, fontsize=6)
    ax.set_yticklabels(class_names, fontsize=6)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title(title)
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    class_map = load_class_map(DATA_DIR / "class_map.json")
    num_classes = len(class_map)
    idx_to_label = {v: k for k, v in class_map.items()}
    class_names = [idx_to_label[i] for i in range(num_classes)]

    test_ds = LandmarkManifestDataset(DATA_DIR / "test.csv", class_map, eval_transforms)
    test_loader = DataLoader(test_ds, batch_size=32, shuffle=False)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    results = {}

    for arch in ARCHS:
        best_path = SAVED_MODELS_DIR / arch / "best.pt"
        if not best_path.exists():
            print(f"Skipping {arch}: no checkpoint at {best_path}")
            continue

        checkpoint = torch.load(best_path, map_location=device)
        model = build_model(arch, num_classes).to(device)
        model.load_state_dict(checkpoint["model_state"])

        metrics = evaluate_full(model, test_loader, device, num_classes)
        model_size_mb = best_path.stat().st_size / (1024 * 1024)
        metrics["model_size_mb"] = round(model_size_mb, 2)
        metrics["best_epoch"] = checkpoint["epoch"]

        cm = np.array(metrics.pop("confusion_matrix"))
        metrics.pop("labels")
        metrics.pop("preds")
        plot_confusion_matrix(cm, class_names, REPORTS_DIR / f"{arch}_confusion_matrix.png",
                               f"{arch} — confusion matrix (test set)")

        results[arch] = metrics
        print(f"\n{arch}: acc={metrics['accuracy']:.4f} top5={metrics['top5_accuracy']:.4f} "
              f"f1_macro={metrics['f1_macro']:.4f} size={metrics['model_size_mb']}MB "
              f"speed={metrics['avg_inference_ms_per_image']}ms/img")

    if not results:
        print("No trained models found — nothing to compare.")
        return

    champion_arch = max(results, key=lambda a: results[a]["accuracy"])
    print(f"\nChampion: {champion_arch} (accuracy={results[champion_arch]['accuracy']:.4f})")

    with open(EVAL_DIR / "model_comparison.json", "w", encoding="utf-8") as f:
        json.dump({"results": results, "champion": champion_arch,
                    "evaluated_at": datetime.now(timezone.utc).isoformat()}, f, indent=2)

    # Export champion as TorchScript for the inference service
    champion_checkpoint = torch.load(SAVED_MODELS_DIR / champion_arch / "best.pt", map_location=device)
    champion_model = build_model(champion_arch, num_classes).to(device)
    champion_model.load_state_dict(champion_checkpoint["model_state"])
    champion_model.eval()

    example_input = torch.randn(1, 3, 224, 224, device=device)
    traced = torch.jit.trace(champion_model, example_input)
    champion_dir = SAVED_MODELS_DIR / "champion"
    champion_dir.mkdir(parents=True, exist_ok=True)
    traced.save(str(champion_dir / "model.torchscript.pt"))

    manifest = {
        "arch": champion_arch, "class_map": class_map, "num_classes": num_classes,
        "metrics": results[champion_arch], "trained_at": datetime.now(timezone.utc).strftime("%Y%m%d"),
        "all_results": results,
    }
    with open(champion_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    print(f"Exported champion ({champion_arch}) to {champion_dir}")


if __name__ == "__main__":
    main()
