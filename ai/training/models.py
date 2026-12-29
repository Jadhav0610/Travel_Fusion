import torch.nn as nn
from torchvision import models


def build_model(arch: str, num_classes: int) -> nn.Module:
    if arch == "efficientnet_b0":
        model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.IMAGENET1K_V1)
        in_features = model.classifier[1].in_features
        model.classifier[1] = nn.Linear(in_features, num_classes)
        return model
    if arch == "mobilenet_v2":
        model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.IMAGENET1K_V1)
        in_features = model.classifier[1].in_features
        model.classifier[1] = nn.Linear(in_features, num_classes)
        return model
    raise ValueError(f"Unknown arch: {arch}")


def set_backbone_trainable(model: nn.Module, arch: str, trainable: bool):
    """Freeze/unfreeze every parameter except the final classifier head (used for the
    freeze-then-fine-tune transfer-learning schedule)."""
    head = model.classifier
    for param in model.parameters():
        param.requires_grad = trainable
    for param in head.parameters():
        param.requires_grad = True
