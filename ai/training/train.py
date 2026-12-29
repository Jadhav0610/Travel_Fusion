"""
Transfer-learning training pipeline for the landmark CNN (Phase 19/20).

Usage:
    python ai/training/train.py --arch efficientnet_b0 --epochs 25 --freeze-epochs 5
    python ai/training/train.py --arch mobilenet_v2 --epochs 25 --freeze-epochs 5

Strategy: freeze the ImageNet-pretrained backbone and train only the new classifier head for
`--freeze-epochs` epochs (the ~2,500-image training set is far too small to fine-tune a full
CNN from a random init), then unfreeze everything and fine-tune end-to-end at a lower LR for
the remaining epochs. WeightedRandomSampler offsets the 23-to-310-images-per-class imbalance
found during data prep.
"""

import argparse
import json
import time
from pathlib import Path

import torch
import torch.nn as nn
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader, WeightedRandomSampler
from torch.utils.tensorboard import SummaryWriter

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dataset import LandmarkManifestDataset, eval_transforms, load_class_map, train_transforms  # noqa: E402
from models import build_model, set_backbone_trainable  # noqa: E402

AI_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = AI_ROOT / "data_prep" / "output"
SAVED_MODELS_DIR = AI_ROOT / "saved_models"
RUNS_DIR = AI_ROOT / "training" / "runs"


def evaluate(model, loader, device, criterion) -> tuple[float, float]:
    model.eval()
    total_loss, correct, total = 0.0, 0, 0
    with torch.no_grad():
        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)
            outputs = model(images)
            loss = criterion(outputs, labels)
            total_loss += loss.item() * images.size(0)
            preds = outputs.argmax(dim=1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)
    return total_loss / total, correct / total


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arch", choices=["efficientnet_b0", "mobilenet_v2"], required=True)
    parser.add_argument("--epochs", type=int, default=25)
    parser.add_argument("--freeze-epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--finetune-lr", type=float, default=1e-4)
    parser.add_argument("--patience", type=int, default=6)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--num-workers", type=int, default=0)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = device.type == "cuda"
    print(f"Device: {device} | mixed precision: {use_amp}")
    if device.type == "cuda":
        print(f"GPU: {torch.cuda.get_device_name(0)}")

    class_map = load_class_map(DATA_DIR / "class_map.json")
    num_classes = len(class_map)
    print(f"Classes: {num_classes}")

    train_ds = LandmarkManifestDataset(DATA_DIR / "train.csv", class_map, train_transforms)
    val_ds = LandmarkManifestDataset(DATA_DIR / "val.csv", class_map, eval_transforms)
    test_ds = LandmarkManifestDataset(DATA_DIR / "test.csv", class_map, eval_transforms)

    sampler = WeightedRandomSampler(train_ds.sample_weights(), num_samples=len(train_ds), replacement=True)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, sampler=sampler, num_workers=args.num_workers)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)
    test_loader = DataLoader(test_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    model = build_model(args.arch, num_classes).to(device)

    model_dir = SAVED_MODELS_DIR / args.arch
    model_dir.mkdir(parents=True, exist_ok=True)
    best_path = model_dir / "best.pt"
    last_path = model_dir / "last.pt"

    start_epoch = 0
    best_val_acc = 0.0
    epochs_without_improvement = 0

    if args.resume and last_path.exists():
        checkpoint = torch.load(last_path, map_location=device)
        model.load_state_dict(checkpoint["model_state"])
        start_epoch = checkpoint["epoch"] + 1
        best_val_acc = checkpoint.get("best_val_acc", 0.0)
        print(f"Resumed from epoch {start_epoch}, best_val_acc so far: {best_val_acc:.4f}")

    criterion = nn.CrossEntropyLoss()
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)
    writer = SummaryWriter(log_dir=str(RUNS_DIR / args.arch))

    optimizer = None
    scheduler = None
    current_phase = None

    for epoch in range(start_epoch, args.epochs):
        phase = "freeze" if epoch < args.freeze_epochs else "finetune"
        if phase != current_phase:
            current_phase = phase
            if phase == "freeze":
                set_backbone_trainable(model, args.arch, trainable=False)
                optimizer = AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr)
            else:
                set_backbone_trainable(model, args.arch, trainable=True)
                optimizer = AdamW(model.parameters(), lr=args.finetune_lr)
            scheduler = ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=2)
            print(f"-- Phase switch: {phase} (epoch {epoch}) --")

        model.train()
        epoch_start = time.time()
        running_loss, correct, total = 0.0, 0, 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            with torch.amp.autocast("cuda", enabled=use_amp):
                outputs = model(images)
                loss = criterion(outputs, labels)
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()

            running_loss += loss.item() * images.size(0)
            correct += (outputs.argmax(dim=1) == labels).sum().item()
            total += labels.size(0)

        train_loss = running_loss / total
        train_acc = correct / total
        val_loss, val_acc = evaluate(model, val_loader, device, criterion)
        scheduler.step(val_acc)
        elapsed = time.time() - epoch_start

        current_lr = optimizer.param_groups[0]["lr"]
        print(f"[{args.arch}] epoch {epoch+1}/{args.epochs} ({phase}) "
              f"train_loss={train_loss:.4f} train_acc={train_acc:.4f} "
              f"val_loss={val_loss:.4f} val_acc={val_acc:.4f} lr={current_lr:.2e} "
              f"({elapsed:.1f}s)")

        writer.add_scalar("Loss/train", train_loss, epoch)
        writer.add_scalar("Loss/val", val_loss, epoch)
        writer.add_scalar("Accuracy/train", train_acc, epoch)
        writer.add_scalar("Accuracy/val", val_acc, epoch)
        writer.add_scalar("LR", current_lr, epoch)

        torch.save({
            "epoch": epoch, "model_state": model.state_dict(),
            "best_val_acc": best_val_acc, "arch": args.arch, "class_map": class_map,
        }, last_path)

        if val_acc > best_val_acc:
            best_val_acc = val_acc
            epochs_without_improvement = 0
            torch.save({
                "epoch": epoch, "model_state": model.state_dict(),
                "val_acc": val_acc, "arch": args.arch, "class_map": class_map,
            }, best_path)
            print(f"  -> new best (val_acc={val_acc:.4f}), saved to {best_path}")
        else:
            epochs_without_improvement += 1
            if epochs_without_improvement >= args.patience:
                print(f"Early stopping at epoch {epoch+1} (no improvement for {args.patience} epochs)")
                break

    writer.close()

    # Final evaluation on the held-out test set using the best checkpoint
    best_checkpoint = torch.load(best_path, map_location=device)
    model.load_state_dict(best_checkpoint["model_state"])
    test_loss, test_acc = evaluate(model, test_loader, device, criterion)
    print(f"\nFinal test evaluation: loss={test_loss:.4f} acc={test_acc:.4f}")

    summary = {
        "arch": args.arch, "num_classes": num_classes, "best_val_acc": best_val_acc,
        "test_acc": test_acc, "test_loss": test_loss, "best_epoch": best_checkpoint["epoch"],
        "device": str(device),
    }
    with open(model_dir / "train_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"Wrote {model_dir / 'train_summary.json'}")


if __name__ == "__main__":
    main()
