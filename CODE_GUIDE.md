# Code guide – what every file does and why
Every source file also has comments line by line. Read the files in the order below – it is the same order as the grading sheet.

## 0. Safety: what gets downloaded to your computer
| What | From where | Size | When | Why |
|---|---|---|---|---|
| Python 3.10–3.12 | python.org (official) | ~30 MB | once, only if missing | runs everything |
| Python libraries in `requirements.txt` | PyPI (official package index) | PyTorch is the big one: ~200 MB (Windows/macOS) to ~2.5 GB (Linux default includes CUDA) | `setup_*` script | AI, plots, OPC UA |
| VS Code extensions *Python, Pylance, Jupyter* | Microsoft marketplace | small | optional | editing/debugging |
| The dataset | Kaggle, **manually in your browser** (needs a free account) | 50 MB–1 GB | step T3 | training data |

* Everything is installed into the project's own `.venv` folder – deleting the folder removes it all. Nothing touches system Python.
* Nothing in this project downloads anything on its own: no dataset downloader, no Kaggle API token, no pretrained weights (`weights=None`).
* Only open the dataset links from your own slides. Do not run `.exe`/`.bat` files that come with a dataset.
* Linux and little disk space? Install the CPU-only PyTorch first (official index): `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`, then the rest.

## 1. Infrastructure files
* `requirements.txt` – list of libraries; one line each with a comment.
* `setup_windows.ps1` / `setup_mac_linux.sh` – create `.venv`, `pip install -r requirements.txt`, check that `torch` and `tkinter` import.
* `.vscode/launch.json` – the 6 entries in VS Code's Run & Debug dropdown (F5). `settings.json` turns on pytest.  `extensions.json` – recommendations.
* `config.py` – every number you may want to change (image size, epochs, learning rate, folders, which class names mean "good", OPC address).

## 2. Image classification pipeline
**`ai/data.py` – Data preparation.**
`ImageFolder` reads `data/raw/<class>/*.jpg`; the folder name becomes the label.
`train_test_split(..., stratify=labels)` = *Index splitter* (80/20, same class ratio in both).
`compute_mean_std` = *Standardization* (mean/std measured on training images only → no leakage).
`train_transform` = *Resize + augmentation* (flip, rotation, brightness/contrast) → `ToTensor` → `Normalize`;
`eval_transform` = same without randomness – also used in production.
`WeightedRandomSampler` = *Handle imbalanced classes* (rare class drawn more often).
`TransformedSubset` lets train and validation have different transforms.

**`ai/model.py` – Model configuration.**
`DefectCNN` = featurizer (3 × [Conv → BatchNorm → ReLU → MaxPool] + `ResidualBlock` + global average pool) + classifier (`Dropout` + `Linear`).
`build_training_parts` = loss (`CrossEntropyLoss`), optimizer (`Adam`, `weight_decay` = regularization), scheduler (`ReduceLROnPlateau` = adaptive learning rate).
`lr_range_test` = *Finding LR*: LR grows exponentially, you read the loss-vs-LR curve (plot `lrs` vs `losses`, choose a value just before the minimum).
Run it from a Python console: `from ai.data import build_loaders; from ai.model import *; d=build_loaders(); m=DefectCNN(len(d['class_names'])); lrs,ls=lr_range_test(m,d['train_loader'],'cpu')`.

**`ai/train.py` – Training.** Per mini-batch: `zero_grad` → forward + loss → `backward` (gradients) → `step` (update). After each epoch: validation with `model.eval()` and `torch.no_grad()`. Saves two checkpoints: `last.pt` (resume with `--resume`) and `best.pt` (lowest validation loss – this one is deployed). A checkpoint contains `model_state_dict`, `optimizer_state_dict`, loss history, epoch, class names, image size, mean/std (everything needed to use the model later without the dataset).

**`ai/evaluate.py` – Evaluation.** Validation predictions → confusion matrix (TN/FP/FN/TP), precision/recall/F1, accuracy, TPR/FPR, ROC curve + AUC, loss curves, first-layer filters, feature maps. Saves PNGs in `artifacts/figures/` and numbers in `artifacts/metrics.json`.

**`ai/predict.py` – Integration.** `Classifier().predict(image)` → `(label, confidence)`. The SCADA uses only this.

## 3. PLC simulation and SCADA (90 + 20 points)
**`plc/plc_sim.py`** – a virtual PLC. `tick(dt)` is one *scan cycle*: seal-in start/stop logic, spawn/move parts, camera trigger → AI → reject cylinder, counters. Tags have the same names as a TIA Portal tag table. A background thread calls `tick` 20×/s. No GUI code → testable.
**`scada/app.py`** – Tkinter window with tabs: Main · Process: conveyor (Canvas animation) · Process: AI inspection (image + result + confidence) · Statistics (matplotlib) · PLC simulation (live tag table, forced inputs) · Log. It only reads `sim.snapshot()` every 200 ms.

## 4. OPC UA (optional, 50 points)
**`opc_comm/server.py`** – mock PLC server (so you can practise at home). **`opc_comm/client.py`** – `OpcBridge.write/read`. For the real S7-1500: enable OPC UA server in TIA Portal, put the PLC IP in `config.OPC_ENDPOINT`, copy exact node ids (e.g. with UaExpert) into `node_id()`.

## 5. Tests and tools
`tests/test_smoke.py` – trains on a tiny fake dataset, evaluates, predicts, checks PLC logic and an OPC round-trip. `tools/make_dummy_dataset.py` – the fake data. `tools/check_dataset.py` – counts real images.
