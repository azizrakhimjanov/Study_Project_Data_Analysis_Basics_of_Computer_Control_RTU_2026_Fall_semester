"""Evaluate a saved image classifier and export metrics and diagnostic plots.

Run with: python -m ai.evaluate
The results are saved in artifacts/figures/ and artifacts/metrics.json.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                       # draw to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.metrics import (auc, classification_report, confusion_matrix, roc_auc_score, roc_curve)
from sklearn.preprocessing import label_binarize

import config
from ai.data import build_loaders
from ai.model import DefectCNN


def collect(model, loader, device):
    """Collect the true labels and predicted class probabilities for a dataset."""
    model.eval(); ys, ps = [], []
    with torch.no_grad():
        for x, y in loader:
            ps.append(torch.softmax(model(x.to(device)), 1).cpu().numpy()); ys.append(y.numpy())
    return np.concatenate(ys), np.concatenate(ps)


def plot_losses(history, path):
    plt.figure(figsize=(6, 4))
    plt.plot(history["train_loss"], label="training loss"); plt.plot(history["val_loss"], label="validation loss")
    plt.xlabel("epoch"); plt.ylabel("loss"); plt.title("Training vs validation loss"); plt.legend(); plt.grid(alpha=.3)
    plt.tight_layout(); plt.savefig(path, dpi=120); plt.close()


def plot_confusion(cm, names, path):
    plt.figure(figsize=(4.5, 4)); plt.imshow(cm, cmap="Blues")
    plt.xticks(range(len(names)), names, rotation=45); plt.yticks(range(len(names)), names)
    for i in range(len(names)):
        for j in range(len(names)):
            plt.text(j, i, cm[i, j], ha="center", va="center", color="black")   # numbers inside cells
    plt.xlabel("predicted"); plt.ylabel("true"); plt.title("Confusion matrix (validation set)")
    plt.tight_layout(); plt.savefig(path, dpi=120); plt.close()


def plot_roc(y, probs, names, path):
    """Plot one-vs-rest ROC curves for the model's classes."""
    Y = label_binarize(y, classes=range(len(names)))
    if Y.shape[1] == 1:                                   # binary case: label_binarize returns one column only
        Y = np.hstack([1 - Y, Y])
    plt.figure(figsize=(5, 4.5))
    for k, n in enumerate(names):
        fpr, tpr, _ = roc_curve(Y[:, k], probs[:, k])
        plt.plot(fpr, tpr, label=f"{n} (AUC {auc(fpr, tpr):.3f})")
    plt.plot([0, 1], [0, 1], "k--", label="random guess"); plt.xlabel("FPR"); plt.ylabel("TPR")
    plt.title("ROC curve"); plt.legend(); plt.grid(alpha=.3); plt.tight_layout(); plt.savefig(path, dpi=120); plt.close()


def plot_filters(model, path):
    """Save a visualization of the filters in the first convolution layer."""
    w = model.features[0].weight.detach().cpu()           # [out_channels, 3, 3, 3]
    w = (w - w.min()) / (w.max() - w.min() + 1e-8)        # scale to 0..1 so it can be displayed
    n = w.shape[0]; plt.figure(figsize=(6, 3))
    for i in range(n):
        plt.subplot(2, (n + 1) // 2, i + 1); plt.imshow(w[i].permute(1, 2, 0)); plt.axis("off")
    plt.suptitle("First-layer filters"); plt.tight_layout(); plt.savefig(path, dpi=120); plt.close()


def plot_feature_maps(model, x, path):
    """Save the feature maps produced by the first convolution block."""
    with torch.no_grad():
        fm = model.features[:3](x.unsqueeze(0))[0].cpu()  # [channels, H, W]
    n = fm.shape[0]; plt.figure(figsize=(6, 3))
    for i in range(n):
        plt.subplot(2, (n + 1) // 2, i + 1); plt.imshow(fm[i], cmap="viridis"); plt.axis("off")
    plt.suptitle("Feature maps after the first block"); plt.tight_layout(); plt.savefig(path, dpi=120); plt.close()


def evaluate(data_dir=None, out_dir=None, checkpoint=None):
    out_dir = Path(out_dir or config.ARTIFACTS); fig = out_dir / "figures"; fig.mkdir(parents=True, exist_ok=True)
    ck = torch.load(checkpoint or out_dir / "best.pt", map_location="cpu", weights_only=False)
    names = ck["class_names"]
    d = build_loaders(data_dir, ck["img_size"])           # same seed -> the SAME validation split as in training
    model = DefectCNN(len(names)); model.load_state_dict(ck["model_state_dict"])

    y, probs = collect(model, d["val_loader"], "cpu")
    pred = probs.argmax(1)                                # default threshold: most probable class wins
    cm = confusion_matrix(y, pred, labels=range(len(names)))
    rep = classification_report(y, pred, target_names=names, output_dict=True, zero_division=0)  # precision/recall/F1
    auc_val = roc_auc_score(y, probs[:, 1]) if len(names) == 2 else roc_auc_score(y, probs, multi_class="ovr")

    metrics = {"accuracy": float((pred == y).mean()), "auc": float(auc_val), "class_names": names,
               "confusion_matrix": cm.tolist(), "report": rep, "n_val": int(len(y))}
    if len(names) == 2:                                   # TN/FP/FN/TP only make sense for 2 classes (class 1 = positive)
        tn, fp, fn, tp = cm.ravel()
        metrics.update(TN=int(tn), FP=int(fp), FN=int(fn), TP=int(tp),
                       TPR=float(tp / max(tp + fn, 1)), FPR=float(fp / max(fp + tn, 1)))
    (out_dir / "metrics.json").write_text(json.dumps(metrics, indent=2))

    plot_losses(ck["history"], fig / "loss_curves.png"); plot_confusion(cm, names, fig / "confusion_matrix.png")
    plot_roc(y, probs, names, fig / "roc_curve.png"); plot_filters(model, fig / "filters.png")
    x, _ = next(iter(d["val_loader"])); plot_feature_maps(model, x[0], fig / "feature_maps.png")
    print(json.dumps({k: metrics[k] for k in ("accuracy", "auc")}), "| figures in", fig)
    return metrics


if __name__ == "__main__":
    evaluate()
