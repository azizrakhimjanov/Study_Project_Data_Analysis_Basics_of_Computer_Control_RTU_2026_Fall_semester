"""Define the convolutional classifier and its training components."""
import torch
from torch import nn

import config


class ResidualBlock(nn.Module):
    """Apply two convolution layers and add the original input as a shortcut."""

    def __init__(self, ch):
        super().__init__()
        self.f = nn.Sequential(
            nn.Conv2d(ch, ch, 3, padding=1, bias=False), nn.BatchNorm2d(ch), nn.ReLU(),
            nn.Conv2d(ch, ch, 3, padding=1, bias=False), nn.BatchNorm2d(ch),
        )

    def forward(self, x):
        return torch.relu(x + self.f(x))


class DefectCNN(nn.Module):
    def __init__(self, num_classes, dropout=config.DROPOUT, widths=(16, 32, 64)):
        super().__init__()
        layers, in_ch = [], 3                                   # 3 = RGB channels
        for w in widths:                                        # each block: conv -> batchnorm -> ReLU -> pool
            layers += [nn.Conv2d(in_ch, w, 3, padding=1, bias=False),   # features[0] is the FIRST conv (we plot its filters)
                       nn.BatchNorm2d(w), nn.ReLU(), nn.MaxPool2d(2)]    # MaxPool2d(2) halves height and width
            in_ch = w
        layers += [ResidualBlock(in_ch), nn.AdaptiveAvgPool2d(1), nn.Flatten()]  # -> one vector per image, any image size
        self.features = nn.Sequential(*layers)                  # "featurizer"
        self.classifier = nn.Sequential(nn.Dropout(dropout), nn.Linear(in_ch, num_classes))  # "classification block"

    def forward(self, x):
        return self.classifier(self.features(x))               # output = raw scores (logits), one per class


def build_training_parts(model, lr=config.LEARNING_RATE):
    """Loss + optimizer + scheduler in one place."""
    loss_fn = nn.CrossEntropyLoss()                             # standard loss for multi-class classification
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=config.WEIGHT_DECAY)
    # Reduce the learning rate when validation loss stops improving.
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="min", factor=0.5, patience=2)
    return loss_fn, optimizer, scheduler


def lr_range_test(model, loader, device, start=1e-6, end=1.0, steps=60):
    """Test exponentially increasing learning rates and record the resulting losses."""
    import copy
    model = copy.deepcopy(model).to(device)                     # work on a copy: the real model is untouched
    loss_fn = nn.CrossEntropyLoss()
    opt = torch.optim.SGD(model.parameters(), lr=start, momentum=0.9)
    gamma = (end / start) ** (1 / steps)
    lrs, losses, it = [], [], iter(loader)
    for _ in range(steps):
        try:
            x, y = next(it)
        except StopIteration:
            it = iter(loader); x, y = next(it)
        opt.zero_grad()
        loss = loss_fn(model(x.to(device)), y.to(device))
        loss.backward(); opt.step()
        lrs.append(opt.param_groups[0]["lr"]); losses.append(loss.item())
        for g in opt.param_groups:
            g["lr"] *= gamma
    return lrs, losses
