"""Central configuration for data, model training, production logic, and OPC UA."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent          # folder that contains this file = project root
DATA_DIR = ROOT / "data" / "raw"                # dataset: data/raw/<class_name>/<image files>
ARTIFACTS = ROOT / "artifacts"                  # everything produced: model, plots, metrics

# ---- data preparation ----
IMG_SIZE = 128        # every image is resized to IMG_SIZE x IMG_SIZE ("Image Resizer")
VAL_SPLIT = 0.2       # 20 % of images are kept for validation ("Index splitter")
SEED = 42             # fixed random seed -> the same split every run (reproducible)

# ---- training ----
BATCH_SIZE = 32
EPOCHS = 15
LEARNING_RATE = 1e-3
DROPOUT = 0.3
WEIGHT_DECAY = 1e-4   # L2 regularization

# ---- production-line logic ----
# Class folder names (lower-case) that mean "the part is OK". Everything else = defect -> reject.
GOOD_LABELS = {"good", "ok", "normal", "non_defective", "no_defect", "nodefect"}

# ---- OPC UA ----
OPC_ENDPOINT = "opc.tcp://127.0.0.1:4840/plc/"      # mock server. Real S7-1500: "opc.tcp://<PLC IP>:4840"
OPC_NAMESPACE_URI = "urn:production:line"
