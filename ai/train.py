"""Train the image classifier and save checkpoints and training history."""
import argparse
import json
from pathlib import Path

import torch

import config
from ai.data import build_loaders
from ai.model import DefectCNN, build_training_parts


def pick_device():
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")   # GPU if you have one, else CPU


def train(data_dir=None, out_dir=None, epochs=None, lr=None, batch_size=None, img_size=None, resume=False, verbose=True):
    out_dir = Path(out_dir or config.ARTIFACTS); out_dir.mkdir(parents=True, exist_ok=True)
    epochs = epochs or config.EPOCHS
    lr = lr or config.LEARNING_RATE
    torch.manual_seed(config.SEED)
    device = pick_device()

    d = build_loaders(data_dir, img_size, batch_size)
    model = DefectCNN(num_classes=len(d["class_names"])).to(device)
    loss_fn, optimizer, scheduler = build_training_parts(model, lr)

    history = {"train_loss": [], "val_loss": [], "val_acc": []}   # Store metrics after each epoch so training progress can be reviewed.
    start_epoch, best_val = 0, float("inf")
    last = out_dir / "last.pt"
    if resume and last.exists():                                  # continue an interrupted training
        ck = torch.load(last, map_location=device, weights_only=False)
        model.load_state_dict(ck["model_state_dict"]); optimizer.load_state_dict(ck["optimizer_state_dict"])
        history, start_epoch = ck["history"], ck["epoch"] + 1
        best_val = min(history["val_loss"]) if history["val_loss"] else best_val
        if verbose: print(f"Resumed from epoch {start_epoch}")

    for epoch in range(start_epoch, epochs):
        # ---------- training ----------
        model.train()                                             # enables dropout + batch-norm updates
        run_loss, n = 0.0, 0
        for x, y in d["train_loader"]:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()                                 # clear old gradients
            loss = loss_fn(model(x), y)                           # forward pass + compute the loss
            loss.backward()                                       # compute the gradients
            optimizer.step()                                      # update the parameters
            run_loss += loss.item() * len(y); n += len(y)
        train_loss = run_loss / n

        # ---------- validation (no learning here) ----------
        model.eval()                                              # disables dropout, freezes batch-norm stats
        v_loss, correct, m = 0.0, 0, 0
        with torch.no_grad():                                     # no gradients needed -> faster, less memory
            for x, y in d["val_loader"]:
                x, y = x.to(device), y.to(device)
                out = model(x)
                v_loss += loss_fn(out, y).item() * len(y)
                correct += (out.argmax(1) == y).sum().item(); m += len(y)
        val_loss, val_acc = v_loss / m, correct / m
        scheduler.step(val_loss)

        history["train_loss"].append(train_loss); history["val_loss"].append(val_loss); history["val_acc"].append(val_acc)
        if verbose:
            print(f"epoch {epoch+1:>3}/{epochs}  train_loss {train_loss:.4f}  val_loss {val_loss:.4f}  val_acc {val_acc:.3f}")

        # ---------- checkpoint ----------
        ck = {"epoch": epoch, "model_state_dict": model.state_dict(), "optimizer_state_dict": optimizer.state_dict(),
              "history": history, "class_names": d["class_names"], "img_size": d["img_size"],
              "mean": d["mean"], "std": d["std"]}
        torch.save(ck, last)                                      # always: allows resume
        if val_loss < best_val:                                   # only when better: this is the model we deploy
            best_val = val_loss; torch.save(ck, out_dir / "best.pt")

    (out_dir / "history.json").write_text(json.dumps(history, indent=2))
    return history


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int); ap.add_argument("--lr", type=float)
    ap.add_argument("--batch-size", type=int); ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    train(epochs=a.epochs, lr=a.lr, batch_size=a.batch_size, resume=a.resume)
