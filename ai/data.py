"""Load, split, transform, and batch the image dataset for model training."""
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import transforms as T
from torchvision.datasets import ImageFolder

import config


class TransformedSubset(Dataset):
    """Dataset subset that applies a separate transform to each image."""

    def __init__(self, samples, transform):
        self.samples = samples          # list of (image_path, class_index)
        self.transform = transform

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, i):
        path, label = self.samples[i]
        img = Image.open(path).convert("RGB")      # force 3 channels (some files are grey)
        return self.transform(img), label          # transform -> a float tensor [3, H, W]


def compute_mean_std(samples, img_size):
    """Calculate RGB channel statistics using only the training images."""
    basic = T.Compose([T.Resize((img_size, img_size)), T.ToTensor()])   # ToTensor: pixels 0..255 -> 0..1
    n, s, s2 = 0, torch.zeros(3), torch.zeros(3)
    for path, _ in samples:
        x = basic(Image.open(path).convert("RGB"))
        s += x.sum(dim=(1, 2)); s2 += (x ** 2).sum(dim=(1, 2)); n += x.shape[1] * x.shape[2]
    mean = s / n
    std = (s2 / n - mean ** 2).sqrt()
    return mean.tolist(), std.tolist()


def eval_transform(img_size, mean, std):
    """Prepare images consistently for validation and production inference."""
    return T.Compose([T.Resize((img_size, img_size)), T.ToTensor(), T.Normalize(mean, std)])


def train_transform(img_size, mean, std):
    """Apply random image augmentation during training."""
    return T.Compose([
        T.Resize((img_size, img_size)),
        T.RandomHorizontalFlip(),
        T.RandomRotation(10),
        T.ColorJitter(brightness=0.2, contrast=0.2),
        T.ToTensor(),
        T.Normalize(mean, std),
    ])


def build_loaders(data_dir=None, img_size=None, batch_size=None, val_split=None, seed=None):
    """Create training and validation loaders and return their metadata."""
    data_dir = Path(data_dir or config.DATA_DIR)
    img_size = img_size or config.IMG_SIZE
    batch_size = batch_size or config.BATCH_SIZE
    val_split = val_split or config.VAL_SPLIT
    seed = seed if seed is not None else config.SEED

    base = ImageFolder(str(data_dir))                       # scans folders, no transform yet
    if len(base) == 0:
        raise FileNotFoundError(f"No images found in {data_dir}. Expected data/raw/<class>/<image>.")
    labels = [lab for _, lab in base.samples]

    # Split image indices while preserving each class proportion in both subsets.
    idx_train, idx_val = train_test_split(range(len(base)), test_size=val_split, stratify=labels, random_state=seed)
    train_samples = [base.samples[i] for i in idx_train]
    val_samples = [base.samples[i] for i in idx_val]

    mean, std = compute_mean_std(train_samples, img_size)

    # Give images from smaller classes higher sampling weights to reduce class imbalance.
    counts = np.bincount([l for _, l in train_samples], minlength=len(base.classes))
    weights = [1.0 / counts[l] for _, l in train_samples]
    sampler = WeightedRandomSampler(weights, num_samples=len(train_samples), replacement=True)

    train_ds = TransformedSubset(train_samples, train_transform(img_size, mean, std))
    val_ds = TransformedSubset(val_samples, eval_transform(img_size, mean, std))
    return {
        "train_loader": DataLoader(train_ds, batch_size=batch_size, sampler=sampler, num_workers=0),
        "val_loader": DataLoader(val_ds, batch_size=batch_size, shuffle=False, num_workers=0),
        "class_names": base.classes, "mean": mean, "std": std, "img_size": img_size,
        "class_counts": {c: int(n) for c, n in zip(base.classes, counts)},
        "n_train": len(train_ds), "n_val": len(val_ds),
    }


if __name__ == "__main__":
    d = build_loaders()
    print({k: v for k, v in d.items() if "loader" not in k})
    x, y = next(iter(d["train_loader"]))
    print("one batch:", x.shape, y[:8].tolist())
