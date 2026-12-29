import csv
import json
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import Dataset
from torchvision import transforms

IMAGE_SIZE = 224
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

train_transforms = transforms.Compose([
    transforms.RandomResizedCrop(IMAGE_SIZE, scale=(0.7, 1.0)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(15),
    transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2),
    transforms.ToTensor(),
    transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
])

eval_transforms = transforms.Compose([
    transforms.Resize(256),
    transforms.CenterCrop(IMAGE_SIZE),
    transforms.ToTensor(),
    transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
])


def load_class_map(class_map_path: Path) -> dict[str, int]:
    with open(class_map_path, encoding="utf-8") as f:
        return json.load(f)


class LandmarkManifestDataset(Dataset):
    def __init__(self, manifest_csv: Path, class_map: dict[str, int], transform=None):
        self.transform = transform
        self.class_map = class_map
        self.samples: list[tuple[str, int]] = []
        with open(manifest_csv, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                self.samples.append((row["image_path"], class_map[row["label"]]))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        path, label = self.samples[idx]
        image = Image.open(path).convert("RGB")
        if self.transform:
            image = self.transform(image)
        return image, label

    def class_counts(self) -> list[int]:
        counts = [0] * len(self.class_map)
        for _, label in self.samples:
            counts[label] += 1
        return counts

    def sample_weights(self) -> torch.Tensor:
        counts = self.class_counts()
        class_weights = [1.0 / c if c > 0 else 0.0 for c in counts]
        return torch.tensor([class_weights[label] for _, label in self.samples], dtype=torch.double)
